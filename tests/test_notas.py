from datetime import date, datetime

import pytest

from app.erros import ErroNegocio
from app.notas import (buscar_notas, cadastrar_xmls, carga_inicial, excluir_nota, listar_em_cross, listar_exclusoes,
                       obter_nota)
from tests.conftest import BILLION_LAUGHS, fazer_xml_nfe, montar_chave

T = datetime(2026, 11, 27, 9, 0)


def test_cadastra_xml(conn, armazem, ids):
    chave, xml = fazer_xml_nfe()
    r = cadastrar_xmls(conn, armazem, [("n1.xml", xml)], ids["lancar"], T)
    assert [x.situacao for x in r] == ["cadastrada"] and r[0].mensagem == "NF 12345 cadastrada."
    n = conn.execute("SELECT * FROM notas WHERE chave=?", (chave,)).fetchone()
    assert n["status"] == "EM_CROSS" and n["origem"] == "XML" and n["entrada_por"] == ids["lancar"]
    assert conn.execute("SELECT COUNT(*) FROM itens").fetchone()[0] == 1
    assert armazem.abrir(n["xml_path"]) == xml


def test_duplicado_ignorado(conn, armazem, ids):
    _, xml = fazer_xml_nfe()
    cadastrar_xmls(conn, armazem, [("a.xml", xml)], ids["lancar"], T)
    r = cadastrar_xmls(conn, armazem, [("a.xml", xml)], ids["lancar"], T)
    assert r[0].situacao == "duplicada" and r[0].mensagem == "NF 12345 já cadastrada."
    assert conn.execute("SELECT COUNT(*) FROM notas").fetchone()[0] == 1


def test_lote_misto_continua(conn, armazem, ids):
    _, x1 = fazer_xml_nfe(numero=1)
    _, x2 = fazer_xml_nfe(numero=2)
    r = cadastrar_xmls(conn, armazem, [("1.xml", x1), ("p.xml", b"%PDF"), ("b.xml", BILLION_LAUGHS), ("2.xml", x2)],
                       ids["lancar"], T)
    assert [x.situacao for x in r] == ["cadastrada", "erro", "erro", "cadastrada"]
    assert r[1].mensagem == "Arquivo não é uma NF-e válida."


def test_carga_inicial(conn, ids):
    texto = f"{montar_chave(1)}\n\n {montar_chave(2)} \n123\n"
    r = carga_inicial(conn, texto, ids["admin"], T)
    assert [x.situacao for x in r] == ["cadastrada", "cadastrada", "erro"]
    assert r[0].mensagem == "NF 1 cadastrada (sem XML)."
    assert r[1].arquivo == montar_chave(2)
    n = conn.execute("SELECT * FROM notas WHERE numero=1").fetchone()
    assert n["emit_nome"] == "" and n["origem"] == "CARGA_INICIAL" and n["emit_cnpj"] == "11222333000181"
    r2 = carga_inicial(conn, montar_chave(1), ids["admin"], T)
    assert r2[0].situacao == "duplicada"


def test_carga_inicial_depois_xml_completa(conn, armazem, ids):
    chave, xml = fazer_xml_nfe()
    carga_inicial(conn, chave, ids["admin"], T)
    r = cadastrar_xmls(conn, armazem, [("a.xml", xml)], ids["lancar"], T)
    assert r[0].situacao == "completada"
    assert r[0].mensagem == "NF 12345: dados completados (nota da carga inicial)."
    n = conn.execute("SELECT * FROM notas WHERE chave=?", (chave,)).fetchone()
    assert n["emit_nome"] == "ACME EMBALAGENS LTDA" and n["origem"] == "XML" and n["xml_path"]
    assert conn.execute("SELECT COUNT(*) FROM itens WHERE nota_id=?", (n["id"],)).fetchone()[0] == 1


def test_completa_sem_mudar_status(conn, armazem, ids):
    chave, xml = fazer_xml_nfe()
    carga_inicial(conn, chave, ids["admin"], T)
    conn.execute("INSERT INTO carregamentos (id, fornecedor, motorista, placa, status, aberto_em, aberto_por)"
                 " VALUES (7,'F','M','P','ABERTO','2026-11-27T09:00:00',?)", (ids["expedicao"],))
    conn.execute("UPDATE notas SET status='EXPEDIDO', carregamento_id=7 WHERE chave=?", (chave,))
    conn.commit()
    cadastrar_xmls(conn, armazem, [("a.xml", xml)], ids["lancar"], T)
    n = conn.execute("SELECT * FROM notas WHERE chave=?", (chave,)).fetchone()
    assert n["status"] == "EXPEDIDO" and n["carregamento_id"] == 7 and n["entrada_por"] == ids["admin"]


def test_listar_em_cross_dias_e_ordem(conn, armazem, ids):
    _, x1 = fazer_xml_nfe(numero=1)
    _, x2 = fazer_xml_nfe(numero=2)
    cadastrar_xmls(conn, armazem, [("2.xml", x2)], ids["lancar"], datetime(2026, 11, 25, 8))
    cadastrar_xmls(conn, armazem, [("1.xml", x1)], ids["lancar"], datetime(2026, 11, 20, 8))
    lista = listar_em_cross(conn, date(2026, 11, 27))
    assert [n["numero"] for n in lista] == [1, 2] and [n["dias_parada"] for n in lista] == [7, 2]


def test_busca_por_numero_chave_emitente(conn, armazem, ids):
    c1, x1 = fazer_xml_nfe(numero=1, nome_emit="ALFA")
    _, x2 = fazer_xml_nfe(numero=2, nome_emit="BETA")
    cadastrar_xmls(conn, armazem, [("1.xml", x1), ("2.xml", x2)], ids["lancar"], T)
    assert [n["numero"] for n in listar_em_cross(conn, date(2026, 11, 27), "2")] == [2]
    assert [n["numero"] for n in listar_em_cross(conn, date(2026, 11, 27), "alf")] == [1]
    assert [n["numero"] for n in buscar_notas(conn, c1[:20] + " " + c1[20:])] == [1]


def test_busca_pela_chave_bipada(conn, armazem, ids):
    """O leitor manda só os 44 dígitos; não pode virar número de NF (estoura o INTEGER do SQLite)."""
    c1, x1 = fazer_xml_nfe(numero=1, nome_emit="ALFA")
    _, x2 = fazer_xml_nfe(numero=2, nome_emit="BETA")
    cadastrar_xmls(conn, armazem, [("1.xml", x1), ("2.xml", x2)], ids["lancar"], T)
    assert [n["numero"] for n in listar_em_cross(conn, date(2026, 11, 27), c1)] == [1]
    assert [n["numero"] for n in buscar_notas(conn, c1)] == [1]
    assert buscar_notas(conn, "9" * 30) == []


def test_obter_nota_com_itens(conn, armazem, ids):
    _, xml = fazer_xml_nfe(itens=(("A", "a", 1.0, "UN"), ("B", "b", 2.0, "UN")))
    cadastrar_xmls(conn, armazem, [("a.xml", xml)], ids["lancar"], T)
    nid = conn.execute("SELECT id FROM notas").fetchone()[0]
    n = obter_nota(conn, nid)
    assert [i["codigo"] for i in n["itens"]] == ["A", "B"] and n["carregamento"] is None and n["estornos"] == []
    assert obter_nota(conn, 999) is None


def _uma_nota(conn, armazem, ids, numero=1):
    chave, xml = fazer_xml_nfe(numero=numero, nome_emit="ALFA", itens=(("A", "a", 1.0, "UN"),))
    cadastrar_xmls(conn, armazem, [(f"{numero}.xml", xml)], ids["lancar"], T)
    nid = conn.execute("SELECT id FROM notas WHERE chave=?", (chave,)).fetchone()[0]
    return nid, chave, xml


def test_excluir_nota_em_cross(conn, armazem, ids):
    nid, chave, xml = _uma_nota(conn, armazem, ids)
    excluida = excluir_nota(conn, nid, "  Lançada errada ", ids["admin"], T)
    assert excluida["numero"] == 1
    assert conn.execute("SELECT COUNT(*) FROM notas").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM itens").fetchone()[0] == 0
    [r] = listar_exclusoes(conn)
    assert (r["chave"], r["numero"], r["emit_nome"], r["motivo"], r["por_nome"]) == (
        chave, 1, "ALFA", "Lançada errada", "Admin")
    # A mesma chave pode ser lançada de novo.
    cadastrar_xmls(conn, armazem, [("1.xml", xml)], ids["lancar"], T)
    assert conn.execute("SELECT status FROM notas WHERE chave=?", (chave,)).fetchone()[0] == "EM_CROSS"


def test_excluir_exige_motivo(conn, armazem, ids):
    nid, _, _ = _uma_nota(conn, armazem, ids)
    with pytest.raises(ErroNegocio, match="Informe o motivo."):
        excluir_nota(conn, nid, "  ", ids["admin"], T)
    assert obter_nota(conn, nid) is not None and listar_exclusoes(conn) == []


def test_excluir_so_em_cross(conn, armazem, ids):
    nid, _, _ = _uma_nota(conn, armazem, ids)
    conn.execute("UPDATE notas SET status='EXPEDIDO' WHERE id=?", (nid,))
    conn.commit()
    with pytest.raises(ErroNegocio, match="Só dá para excluir nota Em Cross. Se ela foi expedida, estorne antes."):
        excluir_nota(conn, nid, "x", ids["admin"], T)
    assert obter_nota(conn, nid) is not None


def test_excluir_inexistente(conn, ids):
    with pytest.raises(ErroNegocio, match="Nota não encontrada."):
        excluir_nota(conn, 999, "x", ids["admin"], T)
