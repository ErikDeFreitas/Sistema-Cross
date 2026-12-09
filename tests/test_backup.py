import os
import sqlite3
from datetime import datetime, timedelta

import pytest

from app.backup import fazer_backup
from app.db import conectar, criar_schema


def preparar(tmp_path):
    db = tmp_path / "dados" / "cross.sqlite3"
    db.parent.mkdir()
    c = conectar(db)
    criar_schema(c)
    c.execute("INSERT INTO usuarios (login,nome,senha_hash,perfil) VALUES ('a','A','x','ADMIN')")
    c.commit()
    arq = tmp_path / "dados" / "arquivos"
    (arq / "xml/2026/11").mkdir(parents=True)
    (arq / "xml/2026/11/a.xml").write_bytes(b"a")
    return db, arq, c


def test_backup_copia_banco_consistente(tmp_path):
    db, arq, c = preparar(tmp_path)
    copia = fazer_backup(db, arq, tmp_path / "onedrive", datetime(2026, 11, 27, 12, 0))
    assert copia.name == "cross-20261127-120000.sqlite3"
    assert sqlite3.connect(copia).execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 1
    c.close()


def test_backup_mantem_so_7_dias_de_copias_do_banco(tmp_path):
    db, arq, c = preparar(tmp_path)
    for dia in range(20, 31):
        fazer_backup(db, arq, tmp_path / "od", datetime(2026, 11, dia, 2, 0))
    for dia in range(1, 10):
        fazer_backup(db, arq, tmp_path / "od", datetime(2026, 12, dia, 2, 0))
    nomes = sorted(p.name for p in (tmp_path / "od" / "banco").iterdir())
    # Em 09/12 sai a cópia de 01/12; ficam de 02/12 a 09/12.
    assert nomes[0] == "cross-20261202-020000.sqlite3"
    assert nomes[-1] == "cross-20261209-020000.sqlite3"
    assert len(nomes) == 8
    c.close()


def _idade(arquivo, agora, dias):
    t = (agora - timedelta(days=dias)).timestamp()
    os.utime(arquivo, (t, t))


def test_backup_copia_arquivos_novos(tmp_path):
    db, arq, c = preparar(tmp_path)
    agora = datetime(2026, 12, 9, 2, 0)
    _idade(arq / "xml/2026/11/a.xml", agora, 1)
    fazer_backup(db, arq, tmp_path / "od", agora)
    copia_a = tmp_path / "od/arquivos/xml/2026/11/a.xml"
    marca = copia_a.stat().st_mtime
    (arq / "xml/2026/11/b.xml").write_bytes(b"b")
    _idade(arq / "xml/2026/11/b.xml", agora, 0)
    fazer_backup(db, arq, tmp_path / "od", agora + timedelta(hours=1))
    assert (tmp_path / "od/arquivos/xml/2026/11/b.xml").read_bytes() == b"b"
    assert copia_a.stat().st_mtime == marca
    c.close()


def test_backup_mantem_so_7_dias_de_arquivos(tmp_path):
    db, arq, c = preparar(tmp_path)
    agora = datetime(2026, 12, 9, 2, 0)
    (arq / "xml/2026/12").mkdir(parents=True)
    velho, novo = arq / "xml/2026/11/a.xml", arq / "xml/2026/12/n.xml"
    novo.write_bytes(b"n")
    _idade(velho, agora, 3)
    _idade(novo, agora, 3)
    fazer_backup(db, arq, tmp_path / "od", agora - timedelta(days=5))
    assert (tmp_path / "od/arquivos/xml/2026/11/a.xml").exists()

    _idade(velho, agora, 9)  # 30/11: passou de uma semana
    _idade(tmp_path / "od/arquivos/xml/2026/11/a.xml", agora, 9)
    fazer_backup(db, arq, tmp_path / "od", agora)
    assert not (tmp_path / "od/arquivos/xml/2026/11").exists()
    assert (tmp_path / "od/arquivos/xml/2026/12/n.xml").read_bytes() == b"n"
    assert velho.exists()  # no sistema o arquivo continua
    c.close()


def test_config_recusa_onedrive(monkeypatch, tmp_path):
    from app.config import Config

    monkeypatch.setenv("CROSS_SECRET_KEY", "x")
    monkeypatch.setenv("CROSS_DATA_DIR", str(tmp_path / "OneDrive - TCM" / "dados"))
    with pytest.raises(SystemExit, match="não pode ficar no OneDrive"):
        Config.do_ambiente()
    monkeypatch.setenv("CROSS_DATA_DIR", str(tmp_path / "dados"))
    monkeypatch.delenv("CROSS_SECRET_KEY")
    with pytest.raises(SystemExit, match="CROSS_SECRET_KEY"):
        Config.do_ambiente()
    monkeypatch.setenv("CROSS_SECRET_KEY", "x")
    cfg = Config.do_ambiente()
    assert cfg.db_path == tmp_path / "dados" / "cross.sqlite3" and cfg.backup_dir is None
