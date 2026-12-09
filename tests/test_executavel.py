"""Ponto de entrada do SistemaCross.exe."""
from pathlib import Path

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


def test_sem_argumento_cria_ini_e_banco_e_sobe_o_servidor(pasta, monkeypatch):
    chamadas = []
    monkeypatch.setattr(E.uvicorn, "run", lambda app, **kw: chamadas.append(kw))
    assert E.main([]) == 0
    assert (pasta / ARQUIVO_INI).exists()
    assert (pasta / "dados" / "cross.sqlite3").exists()
    assert chamadas[0]["host"] == "0.0.0.0" and chamadas[0]["port"] == 8000


def test_servir_usa_a_porta_do_ini(pasta, monkeypatch):
    _ini(pasta)
    chamadas = []
    monkeypatch.setattr(E.uvicorn, "run", lambda app, **kw: chamadas.append(kw))
    assert E.main(["servir"]) == 0
    assert chamadas[0]["port"] == 8123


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


def test_servir_processo_liga_o_atualizador(pasta, monkeypatch):
    exe = _como_exe(monkeypatch, pasta)
    apps = []
    monkeypatch.setattr(E.uvicorn, "run", lambda app, **kw: apps.append(app))
    assert E.main(["servir-processo"]) == 0
    assert apps[0].state.atualizador.exe == exe


def test_fora_do_exe_nao_tem_atualizador(pasta, monkeypatch):
    apps = []
    monkeypatch.setattr(E.uvicorn, "run", lambda app, **kw: apps.append(app))
    E.main(["servir"])
    assert apps[0].state.atualizador is None
