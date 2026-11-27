"""Configuração: variáveis de ambiente (desenvolvimento) ou arquivo cross.ini (executável)."""
import configparser
import os
import re
import secrets
from dataclasses import dataclass
from pathlib import Path

ARQUIVO_INI = "cross.ini"

INI_PADRAO = """[sistema]
; Pasta LOCAL com o banco e os arquivos. Não pode ser pasta do OneDrive.
; Caminho relativo é contado a partir da pasta deste arquivo.
pasta_dados = dados

; Pasta que recebe as cópias de backup (de preferência outro disco ou pasta
; coberta pelo backup da empresa). Deixe vazio para não fazer backup.
pasta_backup =

; Porta de acesso. Nos computadores e no tablet: http://<ip-desta-maquina>:<porta>
porta = 8000

; Chave que protege o login. É gerada sozinha; não compartilhe.
; Se for trocada, todos precisam entrar de novo.
chave_secreta = {chave}
"""

_LINHA_CHAVE = re.compile(r"^chave_secreta\s*=.*$", re.M)


def _no_onedrive(caminho: Path) -> bool:
    """True se o caminho estiver numa pasta sincronizada pelo OneDrive."""
    if any(parte.lower().startswith("onedrive") for parte in caminho.parts):
        return True
    for var in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer"):
        raiz = os.environ.get(var)
        if raiz and caminho.resolve().is_relative_to(Path(raiz).resolve()):
            return True
    return False


def _nova_chave() -> str:
    return secrets.token_urlsafe(48)


@dataclass
class Config:
    data_dir: Path
    backup_dir: Path | None
    secret_key: str
    porta: int = 8000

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

    @classmethod
    def do_arquivo(cls, pasta: Path) -> "Config":
        """Lê <pasta>/cross.ini; cria o arquivo com valores padrão e gera a chave quando faltam."""
        pasta = Path(pasta)
        ini = pasta / ARQUIVO_INI
        if not ini.exists():
            ini.write_text(INI_PADRAO.format(chave=_nova_chave()), encoding="utf-8")
        texto = ini.read_text(encoding="utf-8-sig")
        cp = configparser.ConfigParser(interpolation=None)
        try:
            cp.read_string(texto)
            s = cp["sistema"]
        except (configparser.Error, KeyError):
            raise SystemExit(f"{ini}: arquivo inválido; precisa ter a seção [sistema].")

        def caminho(valor: str) -> Path:
            c = Path(valor)
            return c if c.is_absolute() else pasta / c

        data_dir = caminho(s.get("pasta_dados", "").strip() or "dados")
        if _no_onedrive(data_dir):
            raise SystemExit(f"{ini}: pasta_dados não pode ficar no OneDrive; use pasta_backup para o backup.")
        backup = s.get("pasta_backup", "").strip()
        try:
            porta = int(s.get("porta", "8000").strip())
            if not 1 <= porta <= 65535:
                raise ValueError
        except ValueError:
            raise SystemExit(f"{ini}: porta inválida (use um número de 1 a 65535, por exemplo 8000).")

        chave = s.get("chave_secreta", "").strip()
        if not chave:
            chave = _nova_chave()
            nova = f"chave_secreta = {chave}"
            if _LINHA_CHAVE.search(texto):
                texto = _LINHA_CHAVE.sub(nova, texto, count=1)
            else:
                texto = texto.rstrip("\n") + "\n" + nova + "\n"
            ini.write_text(texto, encoding="utf-8")
        return cls(data_dir, caminho(backup) if backup else None, chave, porta)
