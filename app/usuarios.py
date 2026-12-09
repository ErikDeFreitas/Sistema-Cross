"""Usuários, senhas e perfis."""
import hashlib
import hmac
import os
import sqlite3

from app.erros import ErroNegocio

PERFIS = ("LANCAR", "EXPEDICAO", "TABLET", "ADMIN")
ROTULO_PERFIL = {"LANCAR": "Lançar", "EXPEDICAO": "Expedição", "TABLET": "Tablet", "ADMIN": "Admin"}
_N, _R, _P = 2**14, 8, 1
SENHA_MINIMA = 6
SO_PRINCIPAL = "Só o Admin principal pode gerenciar Admins."


def _troca_pendente(perfil: str, provisoria: bool) -> int:
    """Senha definida pelo Admin é provisória; o Tablet (login compartilhado) fica de fora."""
    return 1 if provisoria and perfil != "TABLET" else 0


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


def pode_gerenciar(por: sqlite3.Row, alvo: sqlite3.Row) -> bool:
    """Se `por` pode desativar/reativar ou redefinir a senha de `alvo` pela lista de usuários."""
    if alvo["principal"]:
        return False
    return alvo["perfil"] != "ADMIN" or bool(por["principal"])


def _conferir_gestao(conn, usuario_id: int, por: sqlite3.Row | None, desativar: bool = False) -> sqlite3.Row:
    alvo = conn.execute("SELECT * FROM usuarios WHERE id=?", (usuario_id,)).fetchone()
    if alvo is None:
        raise ErroNegocio("Usuário não encontrado.")
    if por is None:  # linha de comando, na máquina do sistema
        return alvo
    if alvo["principal"]:
        raise ErroNegocio("O Admin principal não pode ser desativado." if desativar else
                          "A senha do Admin principal só é trocada por ele, em Trocar minha senha.")
    if alvo["perfil"] == "ADMIN" and not por["principal"]:
        raise ErroNegocio(SO_PRINCIPAL)
    return alvo


def criar_usuario(conn: sqlite3.Connection, login: str, nome: str, senha: str, perfil: str,
                  provisoria: bool = False, por: sqlite3.Row | None = None) -> int:
    """`por` é quem cria pela tela; None = linha de comando."""
    login, nome = (login or "").strip(), (nome or "").strip()
    if perfil not in PERFIS:
        raise ErroNegocio("Perfil inválido.")
    if perfil == "ADMIN" and por is not None and not por["principal"]:
        raise ErroNegocio(SO_PRINCIPAL)
    if not login or not nome or not senha:
        raise ErroNegocio("Preencha login, nome e senha.")
    if conn.execute("SELECT 1 FROM usuarios WHERE login=?", (login,)).fetchone():
        raise ErroNegocio("Login já existe.")
    principal = perfil == "ADMIN" and conn.execute("SELECT 1 FROM usuarios WHERE principal=1").fetchone() is None
    with conn:
        cur = conn.execute(
            "INSERT INTO usuarios (login, nome, senha_hash, perfil, trocar_senha, principal) VALUES (?,?,?,?,?,?)",
            (login, nome, hash_senha(senha), perfil, _troca_pendente(perfil, provisoria), int(principal)),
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
    return conn.execute(
        "SELECT id, login, nome, perfil, ativo, trocar_senha, principal FROM usuarios ORDER BY nome").fetchall()


def definir_ativo(conn: sqlite3.Connection, usuario_id: int, ativo: bool, por: sqlite3.Row | None = None) -> None:
    _conferir_gestao(conn, usuario_id, por, desativar=not ativo)
    if por is not None and not ativo and por["id"] == usuario_id:
        raise ErroNegocio("Você não pode desativar o próprio usuário.")
    with conn:
        conn.execute("UPDATE usuarios SET ativo=? WHERE id=?", (1 if ativo else 0, usuario_id))


def alterar_senha(conn: sqlite3.Connection, usuario_id: int, nova: str, provisoria: bool = False,
                  por: sqlite3.Row | None = None) -> None:
    u = _conferir_gestao(conn, usuario_id, por)
    if not nova:
        raise ErroNegocio("Informe a nova senha.")
    with conn:
        conn.execute("UPDATE usuarios SET senha_hash=?, trocar_senha=? WHERE id=?",
                     (hash_senha(nova), _troca_pendente(u["perfil"], provisoria), usuario_id))


def trocar_propria_senha(conn: sqlite3.Connection, usuario_id: int, atual: str, nova: str, repetir: str) -> None:
    """O próprio usuário troca a senha; limpa a troca pendente."""
    u = conn.execute("SELECT senha_hash FROM usuarios WHERE id=?", (usuario_id,)).fetchone()
    if u is None or not conferir_senha(atual or "", u["senha_hash"]):
        raise ErroNegocio("Senha atual incorreta.")
    nova = nova or ""
    if len(nova) < SENHA_MINIMA:
        raise ErroNegocio(f"A senha nova precisa ter pelo menos {SENHA_MINIMA} caracteres.")
    if nova != (repetir or ""):
        raise ErroNegocio("As senhas novas não conferem.")
    if nova == atual:
        raise ErroNegocio("A senha nova precisa ser diferente da atual.")
    with conn:
        conn.execute("UPDATE usuarios SET senha_hash=?, trocar_senha=0 WHERE id=?", (hash_senha(nova), usuario_id))
