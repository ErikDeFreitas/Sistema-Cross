import pytest

from app.erros import XMLInvalido
from app.nfe_xml import ItemNota, parse_nfe
from tests.conftest import BILLION_LAUGHS, fazer_xml_nfe


def test_le_nfe_com_protocolo():
    chave, xml = fazer_xml_nfe()
    n = parse_nfe(xml)
    assert n.chave == chave and n.numero == 12345 and n.serie == 1
    assert n.emit_cnpj == "11222333000181" and n.emit_nome == "ACME EMBALAGENS LTDA"
    assert n.dest_doc == "99888777000166" and n.dest_nome == "TCM LOGISTICA"
    assert n.valor_total == 150.0
    assert n.autorizacao.startswith("2026-11-20T10:15:30")
    assert n.emissao.startswith("2026-11-19T08:00:00")
    assert n.itens == [ItemNota("EMB-01", "CAIXA PAPELAO", 10.0, "UN")]


def test_le_nfe_sem_protocolo_usa_id():
    chave, xml = fazer_xml_nfe(com_protocolo=False)
    n = parse_nfe(xml)
    assert n.chave == chave and n.autorizacao is None


def test_varios_itens():
    itens = (("A", "a", 1.0, "UN"), ("B", "b", 2.5, "KG"), ("C", "c", 3.0, "CX"))
    _, xml = fazer_xml_nfe(itens=itens)
    assert [i.codigo for i in parse_nfe(xml).itens] == ["A", "B", "C"]
    assert parse_nfe(xml).itens[1].quantidade == 2.5


def test_iso_8859_1_e_bom():
    _, xml = fazer_xml_nfe(encoding="ISO-8859-1", nome_emit="AÇÃO EMBALAGENS")
    assert parse_nfe(xml).emit_nome == "AÇÃO EMBALAGENS"
    _, xml2 = fazer_xml_nfe(bom=True, nome_emit="AÇÃO EMBALAGENS")
    assert parse_nfe(xml2).emit_nome == "AÇÃO EMBALAGENS"


def test_nao_e_nfe():
    with pytest.raises(XMLInvalido, match="Arquivo não é uma NF-e válida."):
        parse_nfe(b"%PDF-1.4 lixo")


def test_xml_de_outro_tipo():
    with pytest.raises(XMLInvalido):
        parse_nfe(b"<a/>")


def test_billion_laughs():
    with pytest.raises(XMLInvalido):
        parse_nfe(BILLION_LAUGHS)


def test_cnpj_com_zero_a_esquerda():
    _, xml = fazer_xml_nfe(cnpj_emit="01222333000181")
    assert parse_nfe(xml).emit_cnpj == "01222333000181"


def test_dest_cpf():
    _, xml = fazer_xml_nfe(dest_cpf="12345678909")
    assert parse_nfe(xml).dest_doc == "12345678909"


def test_espaco_antes_do_cabecalho():
    _, xml = fazer_xml_nfe()
    assert parse_nfe(b"\r\n  " + xml).numero == 12345
    _, xml_bom = fazer_xml_nfe(bom=True)
    assert parse_nfe(b"\xef\xbb\xbf\n " + xml_bom[3:]).numero == 12345
