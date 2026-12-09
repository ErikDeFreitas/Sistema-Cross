"""Fornecedores na Expedição e no Admin (nomes fictícios)."""
from app import fornecedores as F


def _form(nome, **extra):
    return {"fornecedor": nome, "motorista": "João", "placa": "ABC1D23", **extra}


def test_expedicao_pesquisa_fornecedor(web):
    r = web.login("EXPEDICAO").get("/expedicao/fornecedores?q=sul")
    assert r.status_code == 200 and [f["nome"] for f in r.json()] == ["EMBALA SUL"]
    assert web.login("LANCAR").get("/expedicao/fornecedores?q=sul").status_code == 403


def test_expedicao_lista_so_ativos(web):
    F.definir_ativo(web.conn, F.por_chave(web.conn, "BETA")["id"], False)
    r = web.login("EXPEDICAO").get("/expedicao")
    assert '<option value="ALFA">' in r.text and '<option value="BETA">' not in r.text


def test_expedicao_cadastra_novo_com_aviso_de_parecido(web):
    F.cadastrar(web.conn, "EMBALAGENS PAULISTA", None)
    c = web.login("EXPEDICAO")
    r = c.post("/expedicao/fornecedores", data=_form("EMBALAGEM PAULISTA"))
    assert "Você quis dizer" in r.text and "EMBALAGENS PAULISTA" in r.text and "É um fornecedor novo" in r.text
    assert F.por_chave(web.conn, "EMBALAGEM PAULISTA") is None
    r = c.post("/expedicao/fornecedores", data=_form("EMBALAGEM PAULISTA", confirmar="1"))
    novo = F.por_chave(web.conn, "EMBALAGEM PAULISTA")
    assert novo is not None and novo["criado_por"] == web.ids["expedicao"]
    assert "Fornecedor EMBALAGEM PAULISTA cadastrado." in r.text and 'value="EMBALAGEM PAULISTA"' in r.text
    assert 'value="João"' in r.text  # o resto do formulário continua preenchido


def test_expedicao_reativa_desativado(web):
    F.definir_ativo(web.conn, F.por_chave(web.conn, "BETA")["id"], False)
    r = web.login("EXPEDICAO").post("/expedicao/fornecedores", data=_form("beta"))
    assert "Fornecedor estava desativado e foi reativado." in r.text
    assert F.por_chave(web.conn, "BETA")["ativo"] == 1


def test_expedicao_nome_igual_usa_existente(web):
    antes = web.conn.execute("SELECT COUNT(*) FROM fornecedores").fetchone()[0]
    r = web.login("EXPEDICAO").post("/expedicao/fornecedores", data=_form("embala-sul", confirmar="1"))
    assert web.conn.execute("SELECT COUNT(*) FROM fornecedores").fetchone()[0] == antes
    assert 'value="EMBALA SUL"' in r.text


def test_admin_fornecedores(web):
    adm = web.login("ADMIN")
    r = adm.post("/admin/fornecedores", data={"nome": "GAMA LTDA"})
    assert "Fornecedor GAMA LTDA cadastrado." in r.text
    r = adm.post("/admin/fornecedores", data={"varios": "DELTA\nalfa\n"})
    assert "DELTA" in r.text and "Já existe: ALFA" in r.text
    gid = F.por_chave(web.conn, "GAMA LTDA")["id"]
    adm.post(f"/admin/fornecedores/{gid}/nome", data={"nome": "Gama Embalagens"})
    assert web.conn.execute("SELECT nome FROM fornecedores WHERE id=?", (gid,)).fetchone()[0] == "Gama Embalagens"
    r = adm.post(f"/admin/fornecedores/{gid}/nome", data={"nome": "beta"})
    assert "Já existe: BETA" in r.text
    adm.post(f"/admin/fornecedores/{gid}/ativo", data={"ativo": "0"})
    assert F.por_chave(web.conn, "gama embalagens")["ativo"] == 0
    r = adm.get("/admin/fornecedores?q=gama")
    assert "Gama Embalagens" in r.text and "ALFA" not in r.text
    assert web.login("EXPEDICAO").get("/admin/fornecedores").status_code == 403
