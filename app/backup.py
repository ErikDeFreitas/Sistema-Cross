"""Backup consistente do banco e dos arquivos para a pasta de backup.

A pasta de backup guarda só os últimos DIAS_RETIDOS dias: em 09/12 sai o que é de 01/12.
No sistema (pasta de dados) nada é apagado.
"""
import shutil
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

DIAS_RETIDOS = 7


def _limite(agora: datetime, dias: int) -> datetime:
    """Começo do dia mais antigo que fica no backup."""
    return datetime.combine(agora.date() - timedelta(days=dias), datetime.min.time())


def _data_da_copia(copia: Path) -> datetime | None:
    try:
        return datetime.strptime(copia.stem[len("cross-"):], "%Y%m%d-%H%M%S")
    except ValueError:
        return None


def fazer_backup(db_path: Path, arquivos_dir: Path, destino: Path, agora: datetime,
                 dias: int = DIAS_RETIDOS) -> Path:
    limite = _limite(agora, dias)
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

    for velha in pasta_banco.glob("cross-*.sqlite3"):
        data = _data_da_copia(velha)
        if data is not None and data < limite:
            velha.unlink()

    arquivos_dir = Path(arquivos_dir)
    destino_arq = Path(destino) / "arquivos"
    corte = limite.timestamp()
    if arquivos_dir.exists():
        for arq in arquivos_dir.rglob("*"):
            if not arq.is_file() or arq.stat().st_mtime < corte:
                continue
            alvo_arq = destino_arq / arq.relative_to(arquivos_dir)
            if alvo_arq.exists() and alvo_arq.stat().st_size == arq.stat().st_size:
                continue
            alvo_arq.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(arq, alvo_arq)
    _limpar_arquivos_antigos(destino_arq, corte)
    return copia


def _limpar_arquivos_antigos(pasta: Path, corte: float) -> None:
    """Apaga do backup os arquivos de antes do corte e as pastas que ficarem vazias."""
    if not pasta.exists():
        return
    for arq in pasta.rglob("*"):
        if arq.is_file() and arq.stat().st_mtime < corte:
            arq.unlink()
    for sub in sorted((p for p in pasta.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        try:
            sub.rmdir()
        except OSError:
            pass
