from datetime import datetime

from app.notas import cadastrar_xmls
from tests.conftest import fazer_xml_nfe, montar_chave

T = datetime(2026, 11, 27, 10, 0)


def cadastrar(web, numero=1, **kw):
    chave, xml = fazer_xml_nfe(numero=numero, **kw)
    cadastrar_xmls(web.conn, web.app.state.armazem, [(f"{numero}.xml", xml)], web.ids["lancar"], T)
    return chave


def abrir(c, forn="EMBALA SUL"):
    r = c.post("/expedicao/carregamentos", data={"fornecedor": forn, "motorista": "João", "placa": "abc-1d23"},
               follow_redirects=False)
    assert r.status_code == 303
    return int(r.headers["location"].rsplit("/", 1)[1])


def test_abrir_e_ver_pagina(web):
    c = web.login("EXPEDICAO")
    cid = abrir(c)
    r = c.get(f"/expedicao/carregamentos/{cid}")
    assert "ABC1D23" in r.text and "EMBALA SUL" in r.text and 'id="bip"' in r.text


def test_abrir_com_erro_mantem_campos(web):
    r = web.login("EXPEDICAO").post("/expedicao/carregamentos", data={"fornecedor": "FORN X", "motorista": "", "placa": "P"})
    assert "Preencha fornecedor, motorista e placa." in r.text and 'value="FORN X"' in r.text


def test_bipar_json_ok(web):
    chave = cadastrar(web, 5, nome_emit="")
    c = web.login("EXPEDICAO")
    cid = abrir(c)
    r = c.post(f"/expedicao/carregamentos/{cid}/bipar", json={"chave": chave}).json()
    assert r["ok"] is True and r["mensagem"] == "NF 5 adicionada." and r["total"] == 1
    assert r["nota"]["numero"] == 5 and r["nota"]["emitente"] == "11.222.333/0001-81" and r["nota"]["horario"]


def test_bipar_json_erro(web):
    c = web.login("EXPEDICAO")
    cid = abrir(c)
    r = c.post(f"/expedicao/carregamentos/{cid}/bipar", json={"chave": montar_chave(99)}).json()
    assert r == {"ok": False, "mensagem": "Nota não cadastrada no Cross."}
    r = c.post(f"/expedicao/carregamentos/{cid}/bipar", json={}).json()
    assert r["ok"] is False


def test_fechar_reabrir_cancelar_fluxo(web):
    chave = cadastrar(web)
    c = web.login("EXPEDICAO")
    cid = abrir(c)
    assert "Bipe pelo menos uma nota antes de fechar." in c.post(f"/expedicao/carregamentos/{cid}/fechar").text
    c.post(f"/expedicao/carregamentos/{cid}/bipar", json={"chave": chave})
    nid = web.conn.execute("SELECT id FROM notas").fetchone()[0]
    c.post(f"/expedicao/carregamentos/{cid}/notas/{nid}/remover")
    assert web.conn.execute("SELECT status FROM notas").fetchone()[0] == "EM_CROSS"
    c.post(f"/expedicao/carregamentos/{cid}/bipar", json={"chave": chave})
    r = c.post(f"/expedicao/carregamentos/{cid}/fechar")
    assert "Aguardando assinatura" in r.text and "Reabrir" in r.text and 'id="bip"' not in r.text
    assert "Aberto" in c.post(f"/expedicao/carregamentos/{cid}/reabrir").text
    r = c.post(f"/expedicao/carregamentos/{cid}/cancelar", data={"motivo": "Desistiu"})
    assert "Cancelado" in r.text
    assert web.conn.execute("SELECT status FROM notas").fetchone()[0] == "EM_CROSS"


def test_assinar_papel_pela_web(web):
    chave = cadastrar(web)
    c = web.login("EXPEDICAO")
    cid = abrir(c)
    c.post(f"/expedicao/carregamentos/{cid}/bipar", json={"chave": chave})
    c.post(f"/expedicao/carregamentos/{cid}/fechar")
    r = c.post(f"/expedicao/carregamentos/{cid}/assinar-papel", files={"anexo": ("x.txt", b"a")})
    assert "Anexe a foto ou o scan" in r.text
    r = c.post(f"/expedicao/carregamentos/{cid}/assinar-papel", files={"anexo": ("foto.jpg", b"\xff\xd8x")})
    assert "Assinado em papel" in r.text


def test_lista_e_datalist_fornecedores(web):
    c = web.login("EXPEDICAO")
    abrir(c, "ALFA EMB")
    r = c.get("/expedicao")
    assert '<option value="ALFA EMB">' in r.text and "ABC1D23" in r.text


def test_carregamento_inexistente(web):
    assert web.login("EXPEDICAO").get("/expedicao/carregamentos/999").status_code == 404


def test_anexo_grande_recusado(web):
    chave = cadastrar(web)
    c = web.login("EXPEDICAO")
    cid = abrir(c)
    c.post(f"/expedicao/carregamentos/{cid}/bipar", json={"chave": chave})
    c.post(f"/expedicao/carregamentos/{cid}/fechar")
    r = c.post(f"/expedicao/carregamentos/{cid}/assinar-papel",
               files={"anexo": ("scan.pdf", b"%PDF" + b"x" * (20 * 1024 * 1024))})
    assert "Arquivo maior que 20 MB." in r.text and "Aguardando assinatura" in r.text
