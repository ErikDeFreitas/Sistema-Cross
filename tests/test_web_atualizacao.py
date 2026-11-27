"""Tela de atualização do Admin e verificação de saúde."""
import hashlib

import httpx

from app import atualizacao as A
from app.versao import VERSAO

BASE = f"https://github.com/{A.REPO}/releases/download/v9.0.0/"
EXE = b"MZ" + b"\x01" * 50


def _cliente_factory(tag="v9.0.0"):
    def responder(req):
        if req.url.host == "api.github.com":
            return httpx.Response(200, json={"tag_name": tag, "body": "Melhorias <b>grandes</b>", "assets": [
                {"name": A.NOME_EXE, "browser_download_url": BASE + A.NOME_EXE},
                {"name": A.NOME_SHA, "browser_download_url": BASE + A.NOME_SHA}]})
        if req.url.path.endswith(A.NOME_SHA):
            return httpx.Response(200, text=hashlib.sha256(EXE).hexdigest())
        return httpx.Response(200, content=EXE)

    return lambda: httpx.Client(transport=httpx.MockTransport(responder))


def _ligar(web, tmp_path, tag="v9.0.0"):
    saidas = []
    exe = tmp_path / A.NOME_EXE
    exe.write_bytes(b"MZ velho")
    web.app.state.atualizador = A.Atualizador(exe=exe, cliente=_cliente_factory(tag), sair=lambda: saidas.append(1))
    return exe, saidas


def test_saude_informa_a_versao(web):
    r = web.anon().get("/saude")
    assert r.status_code == 200 and r.json() == {"versao": VERSAO}


def test_so_admin_ve_a_tela(web):
    assert web.login("EXPEDICAO").get("/admin/atualizacao").status_code == 403


def test_tela_mostra_versao_atual_sem_executavel(web):
    r = web.login("ADMIN").get("/admin/atualizacao")
    assert r.status_code == 200 and VERSAO in r.text
    assert "só funciona no SistemaCross.exe" in r.text


def test_tela_mostra_versao_nova_com_notas_escapadas(web, tmp_path):
    _ligar(web, tmp_path)
    r = web.login("ADMIN").get("/admin/atualizacao")
    assert "9.0.0" in r.text and "Atualizar agora" in r.text
    assert "&lt;b&gt;grandes" in r.text


def test_tela_sem_versao_nova(web, tmp_path):
    _ligar(web, tmp_path, tag="v" + VERSAO)
    r = web.login("ADMIN").get("/admin/atualizacao")
    assert "versão mais recente" in r.text and "Atualizar agora" not in r.text


def test_atualizar_copia_banco_baixa_e_pede_reinicio(web, tmp_path):
    exe, saidas = _ligar(web, tmp_path)
    r = web.login("ADMIN").post("/admin/atualizacao")
    assert r.status_code == 200 and "Atualizando" in r.text
    assert (exe.with_name(A.NOME_NOVO)).read_bytes() == EXE
    assert list((web.cfg.data_dir / "antes-da-atualizacao").glob("cross-*.sqlite3"))
    assert saidas == [1]


def test_atualizar_sem_executavel_nao_faz_nada(web):
    r = web.login("ADMIN").post("/admin/atualizacao", follow_redirects=True)
    assert "só funciona no SistemaCross.exe" in r.text


def test_atualizar_quando_ja_esta_na_ultima(web, tmp_path):
    exe, saidas = _ligar(web, tmp_path, tag="v" + VERSAO)
    r = web.login("ADMIN").post("/admin/atualizacao", follow_redirects=True)
    assert saidas == [] and not exe.with_name(A.NOME_NOVO).exists()
    assert "versão mais recente" in r.text
