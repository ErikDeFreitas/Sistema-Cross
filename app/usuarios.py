"""Usuários, senhas e perfis."""
import hashlib
import hmac
import os
import sqlite3

from app.erros import ErroNegocio

PERFIS = ("LANCAR", "EXPEDICAO", "TABLET", "ADMIN")
ROTULO_PERFIL = {"LANCAR": "Lançar", "EXPEDICAO": "Expedição", "TABLET": "Tablet", "ADMIN": "Admin"}
_N, _R, _P = 2**14, 8, 1


def hash_senha(senha: str) -> str:
    salt = os.urandom(16)
    h = hashlib.scrypt(senha.encode(), salt=salt, n=_N, r=_R, p=_P)
    return f"scrypt${salt.hex()}${h.hex()}"


def conferir_senha(senha: str, hash_: str) -> bool:
    try:
        tipo, salt_hex, h_hex = hash_.split("$")
    except ValueError:
        return False
    if tipo != "scrypt":
        return False
    h = hashlib.scrypt(senha.encode(), salt=bytes.fromhex(salt_hex), n=_N, r=_R, p=_P)
    return hmac.compare_digest(h.hex(), h_hex)


def criar_usuario(conn: sqlite3.Connection, login: str, nome: str, senha: str, perfil: str) -> int:
    login, nome = (login or "").strip(), (nome or "").strip()
    if perfil not in PERFIS:
        raise ErroNegocio("Perfil inválido.")
    if not login or not nome or not senha:
        raise ErroNegocio("Preencha login, nome e senha.")
    if conn.execute("SELECT 1 FROM usuarios WHERE login=?", (login,)).fetchone():
        raise ErroNegocio("Login já existe.")
    with conn:
        cur = conn.execute(
            "INSERT INTO usuarios (login, nome, senha_hash, perfil) VALUES (?,?,?,?)",
            (login, nome, hash_senha(senha), perfil),
        )
    return cur.lastrowid


def autenticar(conn: sqlite3.Connection, login: str, senha: str) -> sqlite3.Row | None:
    u = conn.execute("SELECT * FROM usuarios WHERE login=? AND ativo=1", ((login or "").strip(),)).fetchone()
    if u is None or not conferir_senha(senha or "", u["senha_hash"]):
        return None
    return u


def obter_usuario(conn: sqlite3.Connection, usuario_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM usuarios WHERE id=? AND ativo=1", (usuario_id,)).fetchone()


def listar_usuarios(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute("SELECT id, login, nome, perfil, ativo FROM usuarios ORDER BY nome").fetchall()


def definir_ativo(conn: sqlite3.Connection, usuario_id: int, ativo: bool) -> None:
    with conn:
        conn.execute("UPDATE usuarios SET ativo=? WHERE id=?", (1 if ativo else 0, usuario_id))


def alterar_senha(conn: sqlite3.Connection, usuario_id: int, nova: str) -> None:
    if not nova:
        raise ErroNegocio("Informe a nova senha.")
    with conn:
        conn.execute("UPDATE usuarios SET senha_hash=? WHERE id=?", (hash_senha(nova), usuario_id))
