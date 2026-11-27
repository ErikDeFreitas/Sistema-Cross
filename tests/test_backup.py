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


def test_backup_retencao(tmp_path):
    db, arq, c = preparar(tmp_path)
    base = datetime(2026, 11, 1, 12, 0)
    for i in range(32):
        fazer_backup(db, arq, tmp_path / "od", base + timedelta(hours=i), reter=30)
    nomes = sorted(p.name for p in (tmp_path / "od" / "banco").iterdir())
    assert len(nomes) == 30 and nomes[0] == "cross-20261101-140000.sqlite3"
    c.close()


def test_backup_copia_arquivos_novos(tmp_path):
    db, arq, c = preparar(tmp_path)
    fazer_backup(db, arq, tmp_path / "od", datetime(2026, 11, 27, 12, 0))
    antigo = tmp_path / "od/arquivos/xml/2026/11/a.xml"
    os.utime(antigo, (1_000_000, 1_000_000))
    (arq / "xml/2026/11/b.xml").write_bytes(b"b")
    fazer_backup(db, arq, tmp_path / "od", datetime(2026, 11, 27, 19, 0))
    assert (tmp_path / "od/arquivos/xml/2026/11/b.xml").read_bytes() == b"b"
    assert antigo.stat().st_mtime == 1_000_000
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
