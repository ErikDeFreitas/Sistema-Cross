import base64
from datetime import datetime

from app import carregamentos as C
from app.notas import cadastrar_xmls
from tests.conftest import fazer_xml_nfe, png_assinatura

T = datetime(2026, 11, 27, 10, 0)


def carregamento(web, numero, fechar=True, placa="ABC1D23"):
    chave, xml = fazer_xml_nfe(numero=numero)
    cadastrar_xmls(web.conn, web.app.state.armazem, [(f"{numero}.xml", xml)], web.ids["lancar"], T)
    cid = C.abrir(web.conn, "EMBALA SUL", "João", placa, web.ids["expedicao"], T)
    C.bipar(web.conn, cid, chave, web.ids["expedicao"], T)
    if fechar:
        C.fechar(web.conn, cid, T)
    return cid


def data_url(png: bytes) -> str:
    return "data:image/png;base64," + base64.b64encode(png).decode()


def test_fila_so_aguardando(web):
    carregamento(web, 1, fechar=False, placa="AAA1111")
    cid = carregamento(web, 2, placa="BBB2222")
    assinado = carregamento(web, 3, placa="CCC3333")
    C.assinar_tablet(web.conn, web.app.state.armazem, assinado, png_assinatura(), T)
    r = web.login("TABLET").get("/tablet")
    assert "BBB2222" in r.text and "AAA1111" not in r.text and "CCC3333" not in r.text
    assert f'href="/tablet/{cid}"' in r.text and 'http-equiv="refresh"' in r.text
    assert 'href="/expedicao"' not in r.text


def test_fila_vazia_mensagem(web):
    assert "Nenhum carregamento aguardando assinatura." in web.login("TABLET").get("/tablet").text


def test_pagina_assinatura(web):
    cid = carregamento(web, 7)
    r = web.login("TABLET").get(f"/tablet/{cid}")
    assert "<canvas" in r.text and "Confirmar assinatura" in r.text and ">7<" in r.text


def test_assinar_via_json(web):
    cid = carregamento(web, 1)
    r = web.login("TABLET").post(f"/tablet/{cid}/assinar", json={"imagem": data_url(png_assinatura()), "versao": C.obter(web.conn, cid)["versao"]}).json()
    assert r == {"ok": True}
    assert C.obter(web.conn, cid)["status"] == "ASSINADO"
    r2 = web.login("TABLET").post(f"/tablet/{cid}/assinar", json={"imagem": data_url(png_assinatura()), "versao": C.obter(web.conn, cid)["versao"]}).json()
    assert r2["ok"] is False and "não está aguardando assinatura" in r2["mensagem"]


def test_assinar_dataurl_invalida(web):
    cid = carregamento(web, 1)
    c = web.login("TABLET")
    for ruim in ("", "data:image/png;base64,@@@", "texto", None):
        r = c.post(f"/tablet/{cid}/assinar", json={"imagem": ruim}).json()
        assert r == {"ok": False, "mensagem": "Assinatura vazia ou inválida."}, ruim


def test_pagina_assinatura_de_assinado_redireciona(web):
    cid = carregamento(web, 1)
    C.assinar_tablet(web.conn, web.app.state.armazem, cid, png_assinatura(), T)
    r = web.login("TABLET").get(f"/tablet/{cid}", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/tablet"
    assert web.login("TABLET").get("/tablet/999", follow_redirects=False).status_code == 303


def test_assinar_exige_versao_vista(web):
    cid = carregamento(web, 1)
    c = web.login("TABLET")
    pagina = c.get(f"/tablet/{cid}").text
    versao = C.obter(web.conn, cid)["versao"]
    assert f'data-versao="{versao}"' in pagina
    r = c.post(f"/tablet/{cid}/assinar", json={"imagem": data_url(png_assinatura()), "versao": versao + 1}).json()
    assert r["ok"] is False and "A lista de notas mudou" in r["mensagem"]
