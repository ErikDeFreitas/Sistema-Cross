"""Configuração a partir de variáveis de ambiente."""
import os
from dataclasses import dataclass
from pathlib import Path


def _no_onedrive(caminho: Path) -> bool:
    """True se o caminho estiver numa pasta sincronizada pelo OneDrive."""
    if any(parte.lower().startswith("onedrive") for parte in caminho.parts):
        return True
    for var in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer"):
        raiz = os.environ.get(var)
        if raiz and caminho.resolve().is_relative_to(Path(raiz).resolve()):
            return True
    return False


@dataclass
class Config:
    data_dir: Path
    backup_dir: Path | None
    secret_key: str

    @property
    def db_path(self) -> Path:
        return Path(self.data_dir) / "cross.sqlite3"

    @property
    def arquivos_dir(self) -> Path:
        return Path(self.data_dir) / "arquivos"

    @classmethod
    def do_ambiente(cls) -> "Config":
        data = os.environ.get("CROSS_DATA_DIR", "").strip()
        if not data:
            raise SystemExit("Defina CROSS_DATA_DIR (pasta local onde ficam o banco e os arquivos).")
        if _no_onedrive(Path(data)):
            raise SystemExit("CROSS_DATA_DIR não pode ficar no OneDrive; use CROSS_BACKUP_DIR para o backup.")
        secret = os.environ.get("CROSS_SECRET_KEY", "").strip()
        if not secret:
            raise SystemExit("Defina CROSS_SECRET_KEY (texto longo e aleatório usado para proteger o login).")
        backup = os.environ.get("CROSS_BACKUP_DIR", "").strip()
        return cls(Path(data), Path(backup) if backup else None, secret)
