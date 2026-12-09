"""Admin principal (supremo): intocável e único que gerencia outros Admins."""
import sqlite3

import pytest

from app import usuarios as U
from app.db import conectar, criar_schema
from app.erros import ErroNegocio
from tests.conftest import SENHA_TESTE

SO_PRINCIPAL = "Só o Admin principal pode gerenciar Admins."


def _row(conn, uid):
    return conn.execute("SELECT * FROM usuarios WHERE id=?", (uid,)).fetchone()


@pytest.fixture
def admins(conn):
    principal = U.criar_usuario(conn, "admin", "Administrador", SENHA_TESTE, "ADMIN")
    outro = U.criar_usuario(conn, "adm2", "Segundo", SENHA_TESTE, "ADMIN", por=_row(conn, principal))
    return _row(conn, principal), _row(conn, outro)


def test_primeiro_admin_vira_principal(conn):
    a = U.criar_usuario(conn, "a", "A", SENHA_TESTE, "ADMIN")
    b = U.criar_usuario(conn, "b", "B", SENHA_TESTE, "ADMIN")
    assert (_row(conn, a)["principal"], _row(conn, b)["principal"]) == (1, 0)


def test_migracao_marca_admin_mais_antigo_mesmo_desativado(tmp_path):
    db = tmp_path / "velho.sqlite3"
    c = sqlite3.connect(db)
    c.executescript("""
        CREATE TABLE usuarios (id INTEGER PRIMARY KEY, login TEXT UNIQUE NOT NULL, nome TEXT NOT NULL,
          senha_hash TEXT NOT NULL, perfil TEXT NOT NULL, ativo INTEGER NOT NULL DEFAULT 1);
        INSERT INTO usuarios (login, nome, senha_hash, perfil, ativo) VALUES ('lancar','L','x','LANCAR',1);
        INSERT INTO usuarios (login, nome, senha_hash, perfil, ativo) VALUES ('admin','Adm','x','ADMIN',0);
        INSERT INTO usuarios (login, nome, senha_hash, perfil, ativo) VALUES ('adm2','Adm2','x','ADMIN',1);
    """)
    c.commit()
    c.close()
    conn = conectar(db)
    criar_schema(conn)
    criar_schema(conn)  # idempotente
    linhas = {r["login"]: (r["principal"], r["ativo"]) for r in conn.execute("SELECT * FROM usuarios")}
    assert linhas == {"lancar": (0, 1), "admin": (1, 1), "adm2": (0, 1)}
    conn.close()


def test_ninguem_desativa_o_principal(conn, admins):
    principal, outro = admins
    for por in (outro, principal):
        with pytest.raises(ErroNegocio, match="O Admin principal não pode ser desativado."):
            U.definir_ativo(conn, principal["id"], False, por=por)
    assert _row(conn, principal["id"])["ativo"] == 1


def test_senha_do_principal_nao_muda_pela_lista(conn, admins):
    principal, outro = admins
    for por in (outro, principal):
        with pytest.raises(ErroNegocio, match="A senha do Admin principal só é trocada por ele, em Trocar minha senha."):
            U.alterar_senha(conn, principal["id"], "x" * 8, por=por)
    assert U.autenticar(conn, "admin", SENHA_TESTE) is not None


def test_admin_comum_nao_gerencia_admins(conn, admins):
    principal, outro = admins
    terceiro = U.criar_usuario(conn, "adm3", "Terceiro", SENHA_TESTE, "ADMIN", por=principal)
    with pytest.raises(ErroNegocio, match=SO_PRINCIPAL):
        U.criar_usuario(conn, "adm4", "Quarto", SENHA_TESTE, "ADMIN", por=outro)
    with pytest.raises(ErroNegocio, match=SO_PRINCIPAL):
        U.definir_ativo(conn, terceiro, False, por=outro)
    with pytest.raises(ErroNegocio, match=SO_PRINCIPAL):
        U.alterar_senha(conn, terceiro, "y" * 8, por=outro)
    lanc = U.criar_usuario(conn, "lanc", "Lanc", SENHA_TESTE, "LANCAR", por=outro)
    U.definir_ativo(conn, lanc, False, por=outro)
    U.alterar_senha(conn, lanc, "z" * 8, por=outro)
    assert _row(conn, lanc)["ativo"] == 0


def test_principal_gerencia_admins(conn, admins):
    principal, outro = admins
    U.alterar_senha(conn, outro["id"], "nova-senha", por=principal)
    U.definir_ativo(conn, outro["id"], False, por=principal)
    assert _row(conn, outro["id"])["ativo"] == 0
    assert U.pode_gerenciar(principal, outro) and not U.pode_gerenciar(outro, principal)


def test_tela_esconde_e_recusa(web):
    admin = web.login("ADMIN")
    admin.post("/admin/usuarios", data={"login": "adm2", "nome": "Segundo", "senha": SENHA_TESTE, "perfil": "ADMIN"})
    web.conn.execute("UPDATE usuarios SET trocar_senha=0 WHERE login='adm2'")
    web.conn.commit()
    c = web.anon()
    c.post("/login", data={"login": "adm2", "senha": SENHA_TESTE})
    r = c.get("/admin/usuarios")
    assert '<option value="ADMIN"' not in r.text and "Principal" in r.text
    r = c.post(f"/admin/usuarios/{web.ids['admin']}/ativo", data={"ativo": "0"})
    assert "O Admin principal não pode ser desativado." in r.text
    assert web.conn.execute("SELECT ativo FROM usuarios WHERE id=?", (web.ids["admin"],)).fetchone()[0] == 1
    r = c.post("/admin/usuarios", data={"login": "adm3", "nome": "T", "senha": SENHA_TESTE, "perfil": "ADMIN"})
    assert SO_PRINCIPAL in r.text
    assert '<option value="ADMIN"' in admin.get("/admin/usuarios").text


def test_cli_redefinir_senha(tmp_path, monkeypatch):
    from app import cli
    from app.config import Config

    cfg = Config(tmp_path / "dados", None, "x")
    conn = cli._conn(cfg)
    U.criar_usuario(conn, "admin", "Adm", SENHA_TESTE, "ADMIN")
    monkeypatch.setattr("getpass.getpass", lambda prompt="": "senha-nova-1")
    assert cli.main(["redefinir-senha", "--login", "admin"], cfg) == 0
    assert U.autenticar(conn, "admin", "senha-nova-1") is not None
    assert cli.main(["redefinir-senha", "--login", "ninguem"], cfg) == 1
    conn.close()
