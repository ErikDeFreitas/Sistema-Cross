"""Cadastro de fornecedores (nomes fictícios)."""
import sqlite3

import pytest

from app import fornecedores as F
from app.db import conectar, criar_schema
from app.erros import ErroNegocio
from app.usuarios import criar_usuario


@pytest.fixture
def ids(conn):
    """Só um Admin, sem os fornecedores de teste do conftest (estes testes contam o cadastro)."""
    return {"admin": criar_usuario(conn, "admin", "Admin", "senha-teste", "ADMIN")}


def test_chave_nome():
    assert F.chave_nome("M M Beija-Flor") == F.chave_nome("mm beijaflor") == "MMBEIJAFLOR"
    assert F.chave_nome("Açúcar & Cia.") == "ACUCARCIA"


def test_cadastrar_recusa_variacao(conn, ids):
    fid = F.cadastrar(conn, "  M M   BEIJA FLOR ", ids["admin"])
    assert conn.execute("SELECT nome FROM fornecedores WHERE id=?", (fid,)).fetchone()[0] == "M M BEIJA FLOR"
    with pytest.raises(ErroNegocio, match="Já existe: M M BEIJA FLOR"):
        F.cadastrar(conn, "mm Beija-flor", ids["admin"])
    with pytest.raises(ErroNegocio, match="Informe o nome do fornecedor."):
        F.cadastrar(conn, "  ", ids["admin"])


def test_cadastrar_varios(conn, ids):
    r = F.cadastrar_varios(conn, "ALFA\n\nBETA\nalfa", ids["admin"])
    assert [(x["nome"], x["ok"]) for x in r] == [("ALFA", True), ("BETA", True), ("alfa", False)]
    assert "Já existe: ALFA" in r[2]["mensagem"]


def test_buscar_ignora_espaco_e_acento(conn, ids):
    fid = F.cadastrar(conn, "Embalagens São Jorge", ids["admin"])
    F.cadastrar(conn, "OUTRO", ids["admin"])
    assert [f["id"] for f in F.buscar(conn, "saojorge")] == [fid]
    assert [f["id"] for f in F.buscar(conn, "SÃO J")] == [fid]
    assert len(F.buscar(conn, "")) == 2
    F.definir_ativo(conn, fid, False)
    assert F.buscar(conn, "jorge") == []
    assert [f["id"] for f in F.buscar(conn, "jorge", so_ativos=False)] == [fid]


def test_parecidos(conn, ids):
    F.cadastrar(conn, "EMBALAGENS PAULISTA", ids["admin"])
    assert [f["nome"] for f in F.parecidos(conn, "EMBALAGEM PAULISTA")] == ["EMBALAGENS PAULISTA"]
    assert F.parecidos(conn, "XYZ") == []


def test_renomear_e_desativar(conn, ids):
    a = F.cadastrar(conn, "ALFA", ids["admin"])
    F.cadastrar(conn, "BETA", ids["admin"])
    F.renomear(conn, a, "Alfa Embalagens")
    F.renomear(conn, a, "ALFA EMBALAGENS")  # mesma chave dele mesmo: ok
    with pytest.raises(ErroNegocio, match="Já existe: BETA"):
        F.renomear(conn, a, "beta")
    F.definir_ativo(conn, a, False)
    [linha] = [x for x in F.listar(conn) if x["id"] == a]
    assert (linha["nome"], linha["ativo"], linha["criado_por_nome"]) == ("ALFA EMBALAGENS", 0, "Admin")
    assert [x["nome"] for x in F.listar(conn, "beta")] == ["BETA"]
    assert F.por_chave(conn, "alfa-embalagens")["id"] == a


def test_migracao_junta_grafias(tmp_path):
    db = tmp_path / "velho.sqlite3"
    c = sqlite3.connect(db)
    c.executescript("""
        CREATE TABLE usuarios (id INTEGER PRIMARY KEY, login TEXT UNIQUE NOT NULL, nome TEXT NOT NULL,
          senha_hash TEXT NOT NULL, perfil TEXT NOT NULL, ativo INTEGER NOT NULL DEFAULT 1);
        INSERT INTO usuarios (login, nome, senha_hash, perfil) VALUES ('admin','Adm','x','ADMIN');
        CREATE TABLE carregamentos (id INTEGER PRIMARY KEY, fornecedor TEXT NOT NULL, motorista TEXT NOT NULL,
          placa TEXT NOT NULL, status TEXT NOT NULL, aberto_em TEXT NOT NULL, aberto_por INTEGER NOT NULL);
        INSERT INTO carregamentos (fornecedor, motorista, placa, status, aberto_em, aberto_por)
          VALUES ('MM Beijaflor','J','AAA','ABERTO','2026-11-01T08:00:00',1),
                 ('M M Beija Flor','J','AAA','ABERTO','2026-11-02T08:00:00',1),
                 ('ALFA','J','AAA','ABERTO','2026-11-03T08:00:00',1);
    """)
    c.commit()
    c.close()
    conn = conectar(db)
    criar_schema(conn)
    criar_schema(conn)
    nomes = [r["nome"] for r in conn.execute("SELECT nome FROM fornecedores ORDER BY nome")]
    assert nomes == ["ALFA", "M M Beija Flor"]
    car = conn.execute("SELECT fornecedor, fornecedor_id FROM carregamentos ORDER BY id").fetchall()
    assert car[0]["fornecedor_id"] == car[1]["fornecedor_id"] != car[2]["fornecedor_id"]
    assert [r["fornecedor"] for r in car] == ["MM Beijaflor", "M M Beija Flor", "ALFA"]
    conn.close()
