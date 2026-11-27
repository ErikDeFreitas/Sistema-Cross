"""Dados de DEMONSTRAÇÃO para testar o sistema localmente (não use em produção).

Cria, na pasta indicada por CROSS_DATA_DIR, um usuário de cada perfil e uma pasta
`xml-exemplo/` com XMLs de NF-e fictícios para enviar pela tela "Lançar".

Usuários criados (senha de todos: dev12345):
    lancar, expedicao, tablet, admin

Uso:
    $env:CROSS_DATA_DIR = "C:\\caminho\\dados-dev"; $env:CROSS_SECRET_KEY = "dev"
    .venv\\Scripts\\python scripts\\seed_dev.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Config  # noqa: E402
from app.db import conectar, criar_schema  # noqa: E402
from app.erros import ErroNegocio  # noqa: E402
from app.usuarios import criar_usuario  # noqa: E402
from tests.conftest import fazer_xml_nfe  # noqa: E402

SENHA_DEV = "dev12345"


def main() -> None:
    cfg = Config.do_ambiente()
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    conn = conectar(cfg.db_path)
    criar_schema(conn)
    for perfil in ("LANCAR", "EXPEDICAO", "TABLET", "ADMIN"):
        try:
            criar_usuario(conn, perfil.lower(), f"Demo {perfil.title()}", SENHA_DEV, perfil)
        except ErroNegocio:
            pass
    pasta = cfg.data_dir / "xml-exemplo"
    pasta.mkdir(exist_ok=True)
    exemplos = [
        (1001, "EMBALAGENS ALFA LTDA", (("CX-40", "CAIXA PAPELAO 40X40", 120.0, "UN"),)),
        (1002, "PLASTICOS BETA SA", (("FILME-01", "FILME STRETCH", 15.0, "RL"), ("PALETE-PBR", "PALETE PBR", 4.0, "UN"))),
        (1003, "EMBALAGENS ALFA LTDA", (("CX-60", "CAIXA PAPELAO 60X40", 80.0, "UN"),)),
    ]
    for numero, nome, itens in exemplos:
        _, xml = fazer_xml_nfe(numero=numero, nome_emit=nome, itens=itens)
        (pasta / f"NF-{numero}.xml").write_bytes(xml)
    print(f"Pronto. Usuários: lancar, expedicao, tablet, admin (senha {SENHA_DEV}). XMLs em {pasta}")


if __name__ == "__main__":
    main()
