"""Backup consistente do banco e dos arquivos para a pasta do OneDrive."""
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path


def fazer_backup(db_path: Path, arquivos_dir: Path, destino: Path, agora: datetime, reter: int = 30) -> Path:
    pasta_banco = Path(destino) / "banco"
    pasta_banco.mkdir(parents=True, exist_ok=True)
    copia = pasta_banco / f"cross-{agora:%Y%m%d-%H%M%S}.sqlite3"
    temp = copia.with_suffix(".tmp")
    origem = sqlite3.connect(str(db_path))
    alvo = sqlite3.connect(str(temp))
    try:
        origem.backup(alvo)
    finally:
        alvo.close()
        origem.close()
    temp.replace(copia)

    copias = sorted(pasta_banco.glob("cross-*.sqlite3"))
    for velha in copias[: max(0, len(copias) - reter)]:
        velha.unlink()

    arquivos_dir = Path(arquivos_dir)
    if arquivos_dir.exists():
        destino_arq = Path(destino) / "arquivos"
        for arq in arquivos_dir.rglob("*"):
            if not arq.is_file():
                continue
            alvo_arq = destino_arq / arq.relative_to(arquivos_dir)
            if alvo_arq.exists() and alvo_arq.stat().st_size == arq.stat().st_size:
                continue
            alvo_arq.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(arq, alvo_arq)
    return copia
