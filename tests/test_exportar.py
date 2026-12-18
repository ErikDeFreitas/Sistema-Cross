"""Exportar Excel "Planilha 3" (dados fictícios)."""
from datetime import date, datetime
from io import BytesIO

import openpyxl
import pytest

from app import carregamentos as C
from app import exportar as X
from app.erros import ErroNegocio
from app.notas import cadastrar_xmls, carga_inicial
from tests.conftest import fazer_xml_nfe, montar_chave

HOJE = date(2026, 8, 10)
CABECALHO = ["DATA ENTRADA", "DATA EXPEDIÇÃO", "DIAS ABERTO", "NF", "DESCRIÇÃO", "VALOR NF", "CNPJ", "FORNECEDOR",
             "QTDE", "STATUS", "CHAVE"]


def entrar(conn, armazem, ids, numero, quando=datetime(2026, 8, 1, 9), **kw):
    chave, xml = fazer_xml_nfe(numero=numero, **kw)
    cadastrar_xmls(conn, armazem, [(f"{numero}.xml", xml)], ids["lancar"], quando)
    return chave


def carregar(conn, ids, chaves, quando=datetime(2026, 8, 5, 15)):
    cid = C.abrir(conn, "EMBALA SUL", "João", "ABC1D23", ids["expedicao"], quando)
    for ch in chaves:
        C.bipar(conn, cid, ch, ids["expedicao"], quando)
    return cid


def assinar(conn, armazem, ids, cid, quando=datetime(2026, 8, 5, 16)):
    C.fechar(conn, cid, quando)
    C.assinar_papel(conn, armazem, cid, "recibo.pdf", b"%PDF-1.4 teste", ids["expedicao"], quando)


def nfs(linhas):
    return [l["nf"] for l in linhas]


def test_nota_em_cross_entra_pela_data_de_entrada(conn, armazem, ids):
    entrar(conn, armazem, ids, 1, datetime(2026, 8, 1, 9))
    entrar(conn, armazem, ids, 2, datetime(2026, 8, 3, 9))
    assert nfs(X.linhas(conn, date(2026, 8, 1), date(2026, 8, 2), "CROSS", HOJE)) == [1]
    assert nfs(X.linhas(conn, date(2026, 8, 1), date(2026, 8, 3), "CROSS", HOJE)) == [1, 2]
    assert X.linhas(conn, date(2026, 8, 1), date(2026, 8, 3), "EXPEDIDAS", HOJE) == []


def test_bipada_em_carregamento_nao_assinado_sai_como_em_cross(conn, armazem, ids):
    ch = entrar(conn, armazem, ids, 1)
    cid = carregar(conn, ids, [ch])
    for passo in ("ABERTO", "AGUARDANDO_ASSINATURA"):
        if passo == "AGUARDANDO_ASSINATURA":
            C.fechar(conn, cid, datetime(2026, 8, 5, 16))
        assert C.obter(conn, cid)["status"] == passo
        [l] = X.linhas(conn, date(2026, 8, 1), date(2026, 8, 31), "CROSS", HOJE)
        assert l["status"] == "EM CROSS 🚨" and l["expedicao"] is None
        assert X.linhas(conn, date(2026, 8, 1), date(2026, 8, 31), "EXPEDIDAS", HOJE) == []


def test_cancelado_volta_a_ser_em_cross(conn, armazem, ids):
    ch = entrar(conn, armazem, ids, 1)
    cid = carregar(conn, ids, [ch])
    C.cancelar(conn, cid, "desistiu", ids["expedicao"], datetime(2026, 8, 5, 16))
    [l] = X.linhas(conn, date(2026, 8, 1), date(2026, 8, 31), "AMBAS", HOJE)
    assert l["status"] == "EM CROSS 🚨"


def test_expedida_usa_data_da_assinatura_e_dias(conn, armazem, ids):
    ch = entrar(conn, armazem, ids, 1, datetime(2026, 8, 1, 23))
    assinar(conn, armazem, ids, carregar(conn, ids, [ch]), datetime(2026, 8, 5, 6))
    [l] = X.linhas(conn, date(2026, 8, 5), date(2026, 8, 5), "EXPEDIDAS", HOJE)
    assert (l["entrada"], l["expedicao"], l["dias"], l["status"]) == (
        date(2026, 8, 1), date(2026, 8, 5), 4, "EXPEDIDA ✅")
    assert X.linhas(conn, date(2026, 8, 1), date(2026, 8, 4), "EXPEDIDAS", HOJE) == []
    assert X.linhas(conn, date(2026, 8, 1), date(2026, 8, 31), "CROSS", HOJE) == []


def test_em_cross_dias_ate_hoje(conn, armazem, ids):
    entrar(conn, armazem, ids, 1, datetime(2026, 8, 1, 23, 30))
    [l] = X.linhas(conn, date(2026, 8, 1), date(2026, 8, 1), "CROSS", HOJE)
    assert l["dias"] == 9


def test_ambas_sem_repetir(conn, armazem, ids):
    ch = entrar(conn, armazem, ids, 1, itens=(("A", "a", 1.0, "UN"), ("B", "b", 2.0, "UN")))
    entrar(conn, armazem, ids, 2, datetime(2026, 8, 2, 9))
    assinar(conn, armazem, ids, carregar(conn, ids, [ch]))
    assert nfs(X.linhas(conn, date(2026, 8, 1), date(2026, 8, 31), "AMBAS", HOJE)) == [1, 1, 2]


def test_uma_linha_por_item_e_nota_sem_itens(conn, armazem, ids):
    entrar(conn, armazem, ids, 1, itens=(("KLT-1", "caixa", 3.0, "UN"), ("KLT-2", "tampa", 5.0, "UN")), valor=99.5)
    carga_inicial(conn, montar_chave(7), ids["admin"], datetime(2026, 8, 1, 10))
    linhas = X.linhas(conn, date(2026, 8, 1), date(2026, 8, 1), "CROSS", HOJE)
    assert [(l["nf"], l["descricao"], l["qtde"], l["valor"]) for l in linhas] == [
        (1, "KLT-1", 3.0, 99.5), (1, "KLT-2", 5.0, 99.5), (7, None, None, None)]


def test_periodo_invertido_ou_situacao_invalida_recusa(conn):
    with pytest.raises(ErroNegocio, match="A data inicial não pode ser depois da final."):
        X.linhas(conn, date(2026, 8, 2), date(2026, 8, 1), "CROSS", HOJE)
    with pytest.raises(ErroNegocio, match="Situação inválida."):
        X.linhas(conn, date(2026, 8, 1), date(2026, 8, 2), "TUDO", HOJE)


def test_xlsx_guarda_chave_e_cnpj_como_texto(conn, armazem, ids):
    ch = entrar(conn, armazem, ids, 1, nome_emit="VOLKSWAGEN", nome_dest="EMBALAGENS ÇÃO ✓", dest_cpf="01234567890")
    wb = openpyxl.load_workbook(BytesIO(X.gerar_xlsx(X.linhas(conn, date(2026, 8, 1), date(2026, 8, 1), "CROSS", HOJE))))
    assert wb.sheetnames == ["Planilha 3"]
    ws = wb["Planilha 3"]
    assert [c.value for c in ws[1]] == CABECALHO
    linha = {CABECALHO[i]: c.value for i, c in enumerate(ws[2])}
    assert linha["CHAVE"] == ch and isinstance(linha["CHAVE"], str) and len(ch) == 44
    assert linha["CNPJ"] == "01234567890"
    assert isinstance(linha["DATA ENTRADA"], datetime) and linha["DATA EXPEDIÇÃO"] is None
    assert linha["FORNECEDOR"] == "EMBALAGENS ÇÃO ✓" and linha["STATUS"] == "EM CROSS 🚨"
    assert ws.freeze_panes == "A2" and ws.auto_filter.ref == "A1:K2"


def test_nome_arquivo():
    assert X.nome_arquivo(date(2026, 8, 1), date(2026, 8, 31)) == "Embalagens Man - 01-08-2026 a 31-08-2026.xlsx"


def test_tela_exportar(web):
    entrar(web.conn, web.app.state.armazem, web.ids, 1, datetime.now())
    hoje = date.today().isoformat()
    adm = web.login("ADMIN")
    assert "Baixar Excel" in adm.get("/admin/exportar").text
    r = adm.get(f"/admin/exportar/arquivo?de={hoje}&ate={hoje}&situacao=AMBAS")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert "Embalagens%20Man" in r.headers["content-disposition"]
    r = adm.get("/admin/exportar/arquivo?de=2020-01-01&ate=2020-01-31&situacao=AMBAS")
    assert "Nenhuma nota encontrada no período." in r.text
    r = adm.get("/admin/exportar/arquivo?de=2020-01-31&ate=2020-01-01&situacao=AMBAS")
    assert "A data inicial não pode ser depois da final." in r.text
    assert web.login("EXPEDICAO").get("/admin/exportar").status_code == 403


def test_lancar_tambem_exporta(web):
    entrar(web.conn, web.app.state.armazem, web.ids, 1, datetime.now())
    hoje = date.today().isoformat()
    lan = web.login("LANCAR")
    tela = lan.get("/lancar/exportar").text
    assert "Baixar Excel" in tela and 'action="/lancar/exportar/arquivo"' in tela and "/admin/" not in tela
    r = lan.get(f"/lancar/exportar/arquivo?de={hoje}&ate={hoje}&situacao=AMBAS")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert "Nenhuma nota encontrada no período." in lan.get(
        "/lancar/exportar/arquivo?de=2020-01-01&ate=2020-01-31&situacao=AMBAS").text
    assert lan.get("/admin/exportar").status_code == 403
    assert web.login("EXPEDICAO").get("/lancar/exportar").status_code == 403
    assert "Exportar Excel" in lan.get("/lancar").text


def test_entrada_mais_antiga_em_cross(conn, armazem, ids):
    assert X.entrada_mais_antiga_em_cross(conn) is None
    ch = entrar(conn, armazem, ids, 1, datetime(2026, 7, 20, 9))
    entrar(conn, armazem, ids, 2, datetime(2026, 7, 25, 9))
    assert X.entrada_mais_antiga_em_cross(conn) == date(2026, 7, 20)
    assinar(conn, armazem, ids, carregar(conn, ids, [ch]))
    assert X.entrada_mais_antiga_em_cross(conn) == date(2026, 7, 25)


def test_tela_prefiltro_tudo_em_cross(web):
    lan = web.login("LANCAR")
    assert "Nenhuma embalagem em Cross no momento." in lan.get("/lancar/exportar?prefiltro=cross").text
    entrar(web.conn, web.app.state.armazem, web.ids, 1, datetime(2026, 7, 20, 9))
    hoje = date.today()
    for cliente, url in ((lan, "/lancar/exportar"), (web.login("ADMIN"), "/admin/exportar")):
        tela = cliente.get(url).text
        assert f'href="{url}?prefiltro=cross"' in tela
        tela = cliente.get(f"{url}?prefiltro=cross").text
        assert 'name="de" value="2026-07-20"' in tela and f'name="ate" value="{hoje.isoformat()}"' in tela
        assert '<option value="CROSS" selected>' in tela and "desde 20/07/2026" in tela
