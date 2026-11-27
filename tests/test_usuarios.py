from datetime import datetime

import pytest

from app.db import criar_schema
from app.erros import ErroNegocio
from app.usuarios import autenticar, criar_usuario, definir_ativo, alterar_senha

QUANDO = datetime(2026, 11, 27, 10, 0)


def test_criar_e_autenticar(conn):
    criar_usuario(conn, "ana", "Ana", "s3nha", "LANCAR")
    u = autenticar(conn, "ana", "s3nha")
    assert u is not None and u["perfil"] == "LANCAR"


def test_senha_errada(conn):
    criar_usuario(conn, "ana", "Ana", "s3nha", "LANCAR")
    assert autenticar(conn, "ana", "outra") is None
    assert autenticar(conn, "ninguem", "s3nha") is None


def test_inativo_nao_autentica(conn):
    uid = criar_usuario(conn, "ana", "Ana", "s3nha", "LANCAR")
    definir_ativo(conn, uid, False)
    assert autenticar(conn, "ana", "s3nha") is None


def test_alterar_senha(conn):
    uid = criar_usuario(conn, "ana", "Ana", "s3nha", "LANCAR")
    alterar_senha(conn, uid, "nova")
    assert autenticar(conn, "ana", "nova") is not None


def test_login_duplicado(conn):
    criar_usuario(conn, "ana", "Ana", "s3nha", "LANCAR")
    with pytest.raises(ErroNegocio, match="Login já existe."):
        criar_usuario(conn, "ana", "Ana 2", "x", "ADMIN")


def test_perfil_invalido(conn):
    with pytest.raises(ErroNegocio, match="Perfil inválido."):
        criar_usuario(conn, "ana", "Ana", "s3nha", "GERENTE")


def test_hash_nao_guarda_senha(conn):
    uid = criar_usuario(conn, "ana", "Ana", "s3nha", "LANCAR")
    h = conn.execute("SELECT senha_hash FROM usuarios WHERE id=?", (uid,)).fetchone()[0]
    assert "s3nha" not in h and h.startswith("scrypt$")


def test_armazem_nome_repetido(armazem):
    a = armazem.salvar("xml", "a.xml", b"1", QUANDO)
    b = armazem.salvar("xml", "a.xml", b"2", QUANDO)
    assert a != b and armazem.abrir(a) == b"1" and armazem.abrir(b) == b"2"
    assert a.startswith("xml/2026/11/")


def test_armazem_sanitiza(armazem):
    rel = armazem.salvar("anexos", "../x y.xml", b"z", QUANDO)
    assert armazem.caminho_absoluto(rel).resolve().is_relative_to(armazem.base.resolve())


def test_schema_idempotente(conn):
    criar_schema(conn)
    criar_schema(conn)
