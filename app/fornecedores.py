"""Cadastro de fornecedores do carregamento.

Nomes que só diferem por espaço, acento, pontuação ou maiúsculas são o mesmo fornecedor
("M M Beija-Flor" = "MMBEIJAFLOR"): a comparação usa `chave_nome`.
"""
import re
import sqlite3
import unicodedata
from datetime import datetime
from difflib import SequenceMatcher

from app.erros import ErroNegocio
from app.relogio import agora_iso


def chave_nome(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", nome or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Z0-9]", "", sem_acento.upper())


def _limpar(nome: str) -> str:
    return " ".join((nome or "").split())


def por_chave(conn: sqlite3.Connection, nome: str) -> sqlite3.Row | None:
    """Fornecedor com o mesmo nome (pela chave), ativo ou não."""
    chave = chave_nome(nome)
    if not chave:
        return None
    return conn.execute("SELECT * FROM fornecedores WHERE nome_chave=?", (chave,)).fetchone()


def _validar(conn, nome: str, ignorar_id: int | None = None) -> tuple[str, str]:
    nome = _limpar(nome)
    chave = chave_nome(nome)
    if not chave:
        raise ErroNegocio("Informe o nome do fornecedor.")
    existente = por_chave(conn, nome)
    if existente is not None and existente["id"] != ignorar_id:
        raise ErroNegocio(f"Já existe: {existente['nome']}")
    return nome, chave


def cadastrar(conn: sqlite3.Connection, nome: str, usuario_id: int | None,
              agora: datetime | None = None) -> int:
    nome, chave = _validar(conn, nome)
    with conn:
        cur = conn.execute(
            "INSERT INTO fornecedores (nome, nome_chave, ativo, criado_em, criado_por) VALUES (?,?,1,?,?)",
            (nome, chave, agora_iso(agora), usuario_id))
    return cur.lastrowid


def cadastrar_varios(conn: sqlite3.Connection, texto: str, usuario_id: int | None) -> list[dict]:
    resultado = []
    for linha in (texto or "").splitlines():
        nome = _limpar(linha)
        if not nome:
            continue
        try:
            cadastrar(conn, nome, usuario_id)
            resultado.append({"nome": nome, "ok": True, "mensagem": "Cadastrado."})
        except ErroNegocio as e:
            resultado.append({"nome": nome, "ok": False, "mensagem": str(e)})
    return resultado


def buscar(conn: sqlite3.Connection, termo: str, so_ativos: bool = True, limite: int = 20) -> list[sqlite3.Row]:
    sql = "SELECT * FROM fornecedores WHERE nome_chave LIKE ?"
    if so_ativos:
        sql += " AND ativo=1"
    return conn.execute(sql + " ORDER BY nome LIMIT ?", (f"%{chave_nome(termo)}%", limite)).fetchall()


def parecidos(conn: sqlite3.Connection, nome: str, limite: int = 5) -> list[sqlite3.Row]:
    chave = chave_nome(nome)
    if not chave:
        return []
    achados = []
    for f in conn.execute("SELECT * FROM fornecedores WHERE ativo=1 ORDER BY nome"):
        outra = f["nome_chave"]
        if chave in outra or outra in chave or SequenceMatcher(None, chave, outra).ratio() >= 0.8:
            achados.append(f)
    return achados[:limite]


def renomear(conn: sqlite3.Connection, fornecedor_id: int, nome: str) -> None:
    nome, chave = _validar(conn, nome, ignorar_id=fornecedor_id)
    with conn:
        conn.execute("UPDATE fornecedores SET nome=?, nome_chave=? WHERE id=?", (nome, chave, fornecedor_id))


def definir_ativo(conn: sqlite3.Connection, fornecedor_id: int, ativo: bool) -> None:
    with conn:
        conn.execute("UPDATE fornecedores SET ativo=? WHERE id=?", (1 if ativo else 0, fornecedor_id))


def listar(conn: sqlite3.Connection, busca: str = "") -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT f.*, u.nome AS criado_por_nome FROM fornecedores f LEFT JOIN usuarios u ON u.id=f.criado_por"
        " WHERE f.nome_chave LIKE ? ORDER BY f.nome", (f"%{chave_nome(busca)}%",)).fetchall()


def migrar_carregamentos(conn: sqlite3.Connection) -> None:
    """Uma vez, ao criar a coluna fornecedor_id: cada nome já usado vira fornecedor e os carregamentos são ligados."""
    nomes = [r[0] for r in conn.execute("SELECT DISTINCT fornecedor FROM carregamentos ORDER BY fornecedor")]
    ids = {}
    for nome in nomes:
        chave = chave_nome(nome)
        if not chave:
            continue
        if chave not in ids:
            existente = conn.execute("SELECT id FROM fornecedores WHERE nome_chave=?", (chave,)).fetchone()
            ids[chave] = existente[0] if existente else conn.execute(
                "INSERT INTO fornecedores (nome, nome_chave, ativo, criado_em, criado_por) VALUES (?,?,1,?,NULL)",
                (_limpar(nome), chave, agora_iso())).lastrowid
        conn.execute("UPDATE carregamentos SET fornecedor_id=? WHERE fornecedor=?", (ids[chave], nome))
