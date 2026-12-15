"""Atualização pelo GitHub: consulta, download conferido, troca do exe e volta automática."""
import hashlib
import sqlite3
from datetime import datetime

import httpx
import pytest

from app import atualizacao as A
from app.erros import ErroNegocio

BASE = f"https://github.com/{A.REPO}/releases/download/v0.2.0/"
EXE_NOVO = b"MZ" + b"\x00" * 100


def _release_json(tag="v0.2.0", assets=True):
    lista = [{"name": A.NOME_EXE, "browser_download_url": BASE + A.NOME_EXE},
             {"name": A.NOME_SHA, "browser_download_url": BASE + A.NOME_SHA}] if assets else []
    return {"tag_name": tag, "body": "Novidades", "assets": lista}


def _cliente(release=None, exe=EXE_NOVO, sha=None, status=200):
    sha = sha if sha is not None else hashlib.sha256(exe).hexdigest()

    def responder(req):
        if req.url.host == "api.github.com":
            return httpx.Response(status, json=release or _release_json())
        if req.url.path.endswith(A.NOME_SHA):
            return httpx.Response(200, text=f"{sha}  {A.NOME_EXE}\n")
        return httpx.Response(200, content=exe)

    return httpx.Client(transport=httpx.MockTransport(responder))


@pytest.mark.parametrize("cand,atual,esperado", [
    ("v0.2.0", "0.1.0", True), ("0.10.0", "0.9.0", True), ("v0.1.0", "0.1.0", False),
    ("0.1.0", "0.2.0", False), ("lixo", "0.1.0", False)])
def test_e_mais_nova(cand, atual, esperado):
    assert A.e_mais_nova(cand, atual) is esperado


def test_buscar_ultima():
    r = A.buscar_ultima(_cliente())
    assert (r.versao, r.notas, r.url_exe) == ("0.2.0", "Novidades", BASE + A.NOME_EXE)


def test_buscar_ultima_sem_exe_anexado_ou_com_erro_devolve_none():
    assert A.buscar_ultima(_cliente(release=_release_json(assets=False))) is None
    assert A.buscar_ultima(_cliente(status=500)) is None

    def cai(req):
        raise httpx.ConnectError("sem internet")

    assert A.buscar_ultima(httpx.Client(transport=httpx.MockTransport(cai))) is None


def test_buscar_ultima_recusa_link_fora_do_repositorio():
    rel = _release_json()
    rel["assets"][0]["browser_download_url"] = "https://outro-site.com/SistemaCross.exe"
    assert A.buscar_ultima(_cliente(release=rel)) is None


def test_baixar_confere_sha(tmp_path):
    cli = _cliente()
    destino = A.baixar(cli, A.buscar_ultima(cli), tmp_path / A.NOME_NOVO)
    assert destino.read_bytes() == EXE_NOVO


def test_baixar_recusa_sha_diferente_e_nao_deixa_arquivo(tmp_path):
    cli = _cliente(sha="0" * 64)
    with pytest.raises(ErroNegocio, match="conferência"):
        A.baixar(cli, A.buscar_ultima(cli), tmp_path / A.NOME_NOVO)
    assert not (tmp_path / A.NOME_NOVO).exists()


def test_baixar_recusa_arquivo_que_nao_e_programa(tmp_path):
    cli = _cliente(exe=b"<html>erro</html>")
    with pytest.raises(ErroNegocio, match="programa"):
        A.baixar(cli, A.buscar_ultima(cli), tmp_path / A.NOME_NOVO)


def test_copiar_banco(tmp_path):
    db = tmp_path / "cross.sqlite3"
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE t (x)")
    c.execute("INSERT INTO t VALUES (7)")
    c.commit()
    copia = A.copiar_banco(db, tmp_path / "antes", datetime(2026, 11, 27, 18, 30))
    assert copia.name == "cross-20261127-183000.sqlite3"
    assert sqlite3.connect(copia).execute("SELECT x FROM t").fetchone()[0] == 7


def test_trocar_e_desfazer(tmp_path):
    exe, novo = tmp_path / A.NOME_EXE, tmp_path / A.NOME_NOVO
    exe.write_bytes(b"velho")
    novo.write_bytes(b"novo")
    A.trocar(exe)
    assert exe.read_bytes() == b"novo" and (tmp_path / A.NOME_ANTERIOR).read_bytes() == b"velho"
    assert not novo.exists()
    A.desfazer(exe)
    assert exe.read_bytes() == b"velho"


class Proc:
    def __init__(self, nome, codigo):
        self.nome, self.codigo, self.morto = nome, codigo, False

    def wait(self):
        return self.codigo

    def kill(self):
        self.morto = True


def _supervisor(tmp_path, codigos, saude):
    exe = tmp_path / A.NOME_EXE
    exe.write_bytes(b"velho")
    iniciados = []

    def iniciar(caminho):
        p = Proc(caminho.read_bytes().decode(), codigos.pop(0))
        iniciados.append(p)
        return p

    return exe, iniciados, iniciar


def test_supervisor_atualiza_quando_o_novo_responde(tmp_path):
    exe, iniciados, iniciar = _supervisor(tmp_path, [A.CODIGO_ATUALIZAR, 0], None)
    (tmp_path / A.NOME_NOVO).write_bytes(b"novo")
    A.supervisionar(exe, iniciar, saudavel=lambda p: True, pausa=lambda: None, ciclos=1)
    assert [p.nome for p in iniciados] == ["velho", "novo"]
    assert exe.read_bytes() == b"novo"


def test_supervisor_volta_para_o_anterior_se_o_novo_nao_responde(tmp_path):
    exe, iniciados, iniciar = _supervisor(tmp_path, [A.CODIGO_ATUALIZAR, 1, 0], None)
    (tmp_path / A.NOME_NOVO).write_bytes(b"novo")
    registro = []
    A.supervisionar(exe, iniciar, saudavel=lambda p: False, pausa=lambda: None, ciclos=1,
                    registrar=registro.append)
    assert [p.nome for p in iniciados] == ["velho", "novo", "velho"]
    assert iniciados[1].morto
    assert exe.read_bytes() == b"velho"
    assert any("voltou" in r for r in registro)


def test_supervisor_reinicia_se_o_sistema_cair(tmp_path):
    exe, iniciados, iniciar = _supervisor(tmp_path, [1, 0], None)
    A.supervisionar(exe, iniciar, saudavel=lambda p: True, pausa=lambda: None, ciclos=1)
    assert [p.nome for p in iniciados] == ["velho", "velho"]


def test_supervisor_com_porta_ocupada_espera_mais_e_avisa(tmp_path):
    exe, iniciados, iniciar = _supervisor(tmp_path, [A.CODIGO_PORTA_OCUPADA, 0], None)
    registro, longas = [], []
    A.supervisionar(exe, iniciar, saudavel=lambda p: True, pausa=lambda: None, ciclos=1,
                    registrar=registro.append, pausa_longa=lambda: longas.append(1))
    assert longas == [1] and len(iniciados) == 2
    assert any("porta" in r for r in registro)


def test_trocar_com_anterior_em_uso_renomeia_em_vez_de_apagar(tmp_path, monkeypatch):
    exe, novo, anterior = tmp_path / A.NOME_EXE, tmp_path / A.NOME_NOVO, tmp_path / A.NOME_ANTERIOR
    exe.write_bytes(b"v2")
    novo.write_bytes(b"v3")
    anterior.write_bytes(b"v1-rodando")
    original = type(anterior).unlink

    def unlink(self, missing_ok=False):
        if self.name == A.NOME_ANTERIOR:
            raise PermissionError("em uso")
        return original(self, missing_ok=missing_ok)

    monkeypatch.setattr(type(anterior), "unlink", unlink)
    A.trocar(exe)
    assert exe.read_bytes() == b"v3" and anterior.read_bytes() == b"v2"
    assert [p.read_bytes() for p in tmp_path.glob("SistemaCross.antigo-*.exe")] == [b"v1-rodando"]


def test_limpar_antigos_ignora_os_que_estao_em_uso(tmp_path, monkeypatch):
    livre, preso = tmp_path / "SistemaCross.antigo-1.exe", tmp_path / "SistemaCross.antigo-2.exe"
    livre.write_bytes(b"a")
    preso.write_bytes(b"b")
    original = type(livre).unlink

    def unlink(self, missing_ok=False):
        if self.name == preso.name:
            raise PermissionError("em uso")
        return original(self, missing_ok=missing_ok)

    monkeypatch.setattr(type(livre), "unlink", unlink)
    A.limpar_antigos(tmp_path / A.NOME_EXE)
    assert not livre.exists() and preso.exists()


def test_supervisor_nao_cai_se_a_troca_falhar(tmp_path, monkeypatch):
    exe, iniciados, iniciar = _supervisor(tmp_path, [A.CODIGO_ATUALIZAR, 0], None)
    (tmp_path / A.NOME_NOVO).write_bytes(b"novo")

    def falha(caminho):
        raise PermissionError("acesso negado")

    monkeypatch.setattr(A, "trocar", falha)
    registro = []
    A.supervisionar(exe, iniciar, saudavel=lambda p: True, pausa=lambda: None, ciclos=1, registrar=registro.append)
    assert [p.nome for p in iniciados] == ["velho", "velho"]
    assert not (tmp_path / A.NOME_NOVO).exists()
    assert any("não foi possível" in r for r in registro)


def test_supervisor_nao_cai_se_a_volta_falhar(tmp_path, monkeypatch):
    exe, iniciados, iniciar = _supervisor(tmp_path, [A.CODIGO_ATUALIZAR, 1, 0], None)
    (tmp_path / A.NOME_NOVO).write_bytes(b"novo")

    def falha(caminho):
        raise PermissionError("acesso negado")

    monkeypatch.setattr(A, "desfazer", falha)
    registro = []
    A.supervisionar(exe, iniciar, saudavel=lambda p: False, pausa=lambda: None, ciclos=1, registrar=registro.append)
    assert len(iniciados) == 3
    assert any("não foi possível voltar" in r for r in registro)
