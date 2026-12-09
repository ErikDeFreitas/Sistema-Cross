"""Linha de comando: python -m app.cli {init|criar-usuario|redefinir-senha|backup}."""
import argparse
import getpass
import sys
from datetime import datetime

from app.config import Config
from app.db import conectar, criar_schema
from app.erros import ErroNegocio
from app.usuarios import PERFIS, alterar_senha, criar_usuario


def _conn(cfg: Config):
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    cfg.arquivos_dir.mkdir(parents=True, exist_ok=True)
    c = conectar(cfg.db_path)
    criar_schema(c)
    return c


def main(argv=None, cfg: Config | None = None, prog: str = "python -m app.cli") -> int:
    p = argparse.ArgumentParser(prog=prog)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="cria pastas e banco")
    cu = sub.add_parser("criar-usuario", help="cria um usuário")
    cu.add_argument("--login", required=True)
    cu.add_argument("--nome", required=True)
    cu.add_argument("--perfil", required=True, choices=PERFIS)
    rs = sub.add_parser("redefinir-senha", help="define uma senha nova para um usuário (ex.: Admin principal)")
    rs.add_argument("--login", required=True)
    sub.add_parser("backup", help="copia banco e arquivos para a pasta de backup")
    args = p.parse_args(argv)
    cfg = cfg or Config.do_ambiente()

    if args.cmd == "init":
        _conn(cfg).close()
        print(f"Banco pronto em {cfg.db_path}")
    elif args.cmd == "criar-usuario":
        senha = getpass.getpass("Senha: ")
        if senha != getpass.getpass("Repita a senha: "):
            print("As senhas não conferem.", file=sys.stderr)
            return 1
        try:
            criar_usuario(_conn(cfg), args.login, args.nome, senha, args.perfil)
        except ErroNegocio as e:
            print(e, file=sys.stderr)
            return 1
        print(f"Usuário {args.login} criado ({args.perfil}).")
    elif args.cmd == "redefinir-senha":
        conn = _conn(cfg)
        alvo = conn.execute("SELECT id FROM usuarios WHERE login=?", (args.login.strip(),)).fetchone()
        if alvo is None:
            print(f"Usuário {args.login} não existe.", file=sys.stderr)
            return 1
        senha = getpass.getpass("Senha nova: ")
        if senha != getpass.getpass("Repita a senha: "):
            print("As senhas não conferem.", file=sys.stderr)
            return 1
        try:
            alterar_senha(conn, alvo["id"], senha)
        except ErroNegocio as e:
            print(e, file=sys.stderr)
            return 1
        print(f"Senha de {args.login} redefinida.")
    elif args.cmd == "backup":
        if not cfg.backup_dir:
            print("Configure a pasta de backup (pasta_backup no cross.ini ou CROSS_BACKUP_DIR).", file=sys.stderr)
            return 1
        from app.backup import fazer_backup

        copia = fazer_backup(cfg.db_path, cfg.arquivos_dir, cfg.backup_dir, datetime.now())
        print(f"Backup gravado em {copia}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
