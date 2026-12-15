"""Ponto de entrada do SistemaCross.exe."""
import socket
import threading
import time
from pathlib import Path

import httpx
import pytest

from app import executavel as E
from app.config import ARQUIVO_INI, Config
from app.db import conectar


@pytest.fixture
def pasta(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "pasta_do_programa", lambda: tmp_path)
    return tmp_path


def _ini(pasta, backup=""):
    (pasta / ARQUIVO_INI).write_text(
        f"[sistema]\npasta_dados = dados\npasta_backup = {backup}\nporta = 8123\nchave_secreta = abc\n",
        encoding="utf-8")


@pytest.fixture
def servidor_falso(monkeypatch):
    """Não abre porta nem sobe o uvicorn: só registra a porta pedida e o app."""
    reg = {"portas": [], "apps": [], "ao_rodar": None}
    monkeypatch.setattr(E, "abrir_porta", lambda porta: reg["portas"].append(porta) or "sock")

    def rodar(self, sockets=None):
        reg["apps"].append(self.config.app)
        if reg["ao_rodar"]:
            reg["ao_rodar"](self)

    monkeypatch.setattr(E.uvicorn.Server, "run", rodar)
    return reg


def test_sem_argumento_cria_ini_e_banco_e_sobe_o_servidor(pasta, servidor_falso):
    assert E.main([]) == 0
    assert (pasta / ARQUIVO_INI).exists()
    assert (pasta / "dados" / "cross.sqlite3").exists()
    assert servidor_falso["portas"] == [8000]


def test_servir_usa_a_porta_do_ini(pasta, servidor_falso):
    _ini(pasta)
    assert E.main(["servir"]) == 0
    assert servidor_falso["portas"] == [8123]


def _porta_livre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_abrir_porta_impede_segundo_sistema_na_mesma_porta():
    porta = _porta_livre()
    primeiro = E.abrir_porta(porta)
    try:
        with pytest.raises(OSError):
            E.abrir_porta(porta, tentativas=2, espera=0)
        intruso = socket.socket()
        intruso.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        with pytest.raises(OSError):
            intruso.bind(("0.0.0.0", porta))
        intruso.close()
    finally:
        primeiro.close()
    E.abrir_porta(porta, tentativas=1).close()


def test_servir_com_porta_ocupada_nao_sobe(pasta, monkeypatch):
    _ini(pasta)

    def ocupada(porta):
        raise OSError("ocupada")

    monkeypatch.setattr(E, "abrir_porta", ocupada)
    assert E.main(["servir"]) == E.A.CODIGO_PORTA_OCUPADA
    assert "já está em uso" in (pasta / "dados" / "logs" / "servidor.log").read_text(encoding="utf-8")


def test_atualizar_encerra_suave_e_devolve_codigo_de_atualizar(pasta, monkeypatch, servidor_falso):
    exe = _como_exe(monkeypatch, pasta)
    monkeypatch.setattr(E, "ESPERA_RESPOSTA", 0)
    servidor_falso["ao_rodar"] = lambda srv: (srv.config.app.state.atualizador.sair(), time.sleep(0.3))
    assert E.main(["servir-processo"]) == E.A.CODIGO_ATUALIZAR
    assert servidor_falso["apps"][0].state.atualizador.exe == exe


def test_encerramento_suave_termina_acesso_em_andamento(pasta, monkeypatch):
    """Servidor de verdade: um acesso lento que já começou recebe resposta antes de o sistema fechar."""
    import app.web.main as M

    porta = _porta_livre()
    (pasta / ARQUIVO_INI).write_text(
        f"[sistema]\npasta_dados = dados\npasta_backup =\nporta = {porta}\nchave_secreta = abc\n", encoding="utf-8")
    monkeypatch.setattr(E, "ESPERA_RESPOSTA", 0)
    criar = M.create_app

    def com_rota_lenta(*a, **kw):
        app = criar(*a, **kw)
        app.add_api_route("/lento", lambda: time.sleep(2) or {"ok": True})
        return app

    monkeypatch.setattr(M, "create_app", com_rota_lenta)
    atualizador = E.A.Atualizador(exe=pasta / "SistemaCross.exe")
    resultado = {}
    t = threading.Thread(target=lambda: resultado.update(codigo=E.servir(E.Config.do_arquivo(pasta), atualizador)))
    t.start()
    for _ in range(100):
        try:
            httpx.get(f"http://127.0.0.1:{porta}/saude", timeout=1)
            break
        except httpx.HTTPError:
            time.sleep(0.1)
    lento = threading.Thread(target=lambda: resultado.update(
        lento=httpx.get(f"http://127.0.0.1:{porta}/lento", timeout=10).json()))
    lento.start()
    time.sleep(0.5)
    atualizador.sair()
    lento.join(timeout=15)
    t.join(timeout=30)
    assert resultado["lento"] == {"ok": True}
    assert not t.is_alive() and resultado["codigo"] == E.A.CODIGO_ATUALIZAR
    E.abrir_porta(porta, tentativas=3, espera=0.5).close()


def test_so_um_supervisor_por_maquina(tmp_path):
    primeira = E._travar_supervisor(tmp_path)
    assert primeira is not None
    assert E._travar_supervisor(tmp_path) is None
    primeira.close()
    segunda = E._travar_supervisor(tmp_path)
    assert segunda is not None
    segunda.close()


def test_init_cria_banco(pasta):
    assert E.main(["init"]) == 0
    assert (pasta / "dados" / "cross.sqlite3").exists()


def test_criar_usuario(pasta, monkeypatch):
    monkeypatch.setattr("getpass.getpass", lambda prompt="": "senha-forte-1")
    assert E.main(["criar-usuario", "--login", "admin", "--nome", "Admin", "--perfil", "ADMIN"]) == 0
    c = conectar(pasta / "dados" / "cross.sqlite3")
    assert c.execute("SELECT perfil FROM usuarios WHERE login='admin'").fetchone()[0] == "ADMIN"


def test_backup_sem_pasta_configurada_falha(pasta, capsys):
    _ini(pasta)
    assert E.main(["backup"]) == 1
    assert "pasta_backup" in capsys.readouterr().err


def test_backup_usa_pasta_do_ini(pasta):
    _ini(pasta, backup="copias")
    E.main(["init"])
    assert E.main(["backup"]) == 0
    assert list((pasta / "copias" / "banco").glob("cross-*.sqlite3"))


EXE = Path(r"C:\SistemaCross\SistemaCross.exe")


def test_comandos_instalar_com_backup():
    cfg = Config(Path(r"C:\SistemaCross\dados"), Path(r"D:\Backup"), "x", 8123)
    cmds = E.comandos_instalar(EXE, cfg)
    texto = [" ".join(c) for c in cmds]
    servidor = next(c for c in cmds if "ONSTART" in c)
    assert servidor[servidor.index("/RU") + 1] == "SYSTEM"
    assert servidor[servidor.index("/TR") + 1] == f'"{EXE}" servir'
    backups = [c for c in cmds if "DAILY" in c]
    assert [c[c.index("/ST") + 1] for c in backups] == ["02:00"]
    apagadas = [c[c.index("/TN") + 1] for c in cmds if "/Delete" in c]
    assert "Sistema Cross - Backup 12h" in apagadas and "Sistema Cross - Backup 19h" in apagadas
    assert all(c[c.index("/TR") + 1] == f'"{EXE}" backup' for c in backups)
    regra = next(t for t in texto if "advfirewall" in t and " add " in t)
    assert "localport=8123" in regra and "remoteip=localsubnet" in regra
    assert any("/Run" in c for c in cmds)


def test_desinstalar_remove_backup_novo_e_antigos():
    apagadas = [c[c.index("/TN") + 1] for c in E.comandos_desinstalar() if "/Delete" in c]
    for hora in ("02", "12", "19"):
        assert f"Sistema Cross - Backup {hora}h" in apagadas


def test_comandos_instalar_sem_backup_nao_agenda_backup():
    cfg = Config(Path(r"C:\SistemaCross\dados"), None, "x", 8000)
    assert not [c for c in E.comandos_instalar(EXE, cfg) if "DAILY" in c]


def test_instalar_exige_administrador(pasta, monkeypatch, capsys):
    rodou = []
    monkeypatch.setattr(E, "_e_admin", lambda: False)
    monkeypatch.setattr(E.subprocess, "run", lambda *a, **k: rodou.append(a))
    assert E.main(["instalar"]) == 1
    assert rodou == []
    assert "administrador" in capsys.readouterr().err


def test_instalar_executa_os_comandos(pasta, monkeypatch):
    rodou = []

    class R:
        returncode = 0

    monkeypatch.setattr(E, "_e_admin", lambda: True)
    monkeypatch.setattr(E.subprocess, "run", lambda cmd, **k: rodou.append(cmd) or R())
    assert E.main(["instalar"]) == 0
    assert any("ONSTART" in c for c in rodou)


def test_desinstalar_remove_tarefas_e_regra(pasta, monkeypatch):
    rodou = []

    class R:
        returncode = 0

    monkeypatch.setattr(E, "_e_admin", lambda: True)
    monkeypatch.setattr(E.subprocess, "run", lambda cmd, **k: rodou.append(" ".join(cmd)) or R())
    assert E.main(["desinstalar"]) == 0
    assert any("/Delete" in c for c in rodou) and any("delete rule" in c for c in rodou)


def _como_exe(monkeypatch, pasta):
    exe = pasta / "SistemaCross.exe"
    monkeypatch.setattr(E.sys, "frozen", True, raising=False)
    monkeypatch.setattr(E.sys, "executable", str(exe))
    return exe


def test_no_exe_servir_roda_o_supervisor(pasta, monkeypatch):
    exe = _como_exe(monkeypatch, pasta)
    chamadas = []
    monkeypatch.setattr(E.A, "supervisionar", lambda caminho, **kw: chamadas.append((caminho, kw)))
    assert E.main([]) == 0
    assert chamadas[0][0] == exe
    assert (pasta / "dados" / "logs").exists()


def test_servir_processo_liga_o_atualizador(pasta, monkeypatch, servidor_falso):
    exe = _como_exe(monkeypatch, pasta)
    assert E.main(["servir-processo"]) == 0
    atualizador = servidor_falso["apps"][0].state.atualizador
    assert atualizador.exe == exe and atualizador.sair is not E.A._encerrar_para_atualizar


def test_fora_do_exe_nao_tem_atualizador(pasta, servidor_falso):
    E.main(["servir"])
    assert servidor_falso["apps"][0].state.atualizador is None
