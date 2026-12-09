from datetime import datetime

import pytest

from app import carregamentos as C
from app.erros import ErroNegocio

T = datetime(2026, 11, 26, 14, 10)


def abrir(conn, ids, forn="EMBALA SUL"):
    return C.abrir(conn, forn, "João", "ABC1D23", ids["expedicao"], T)


def status_nota(conn, chave):
    return conn.execute("SELECT status, carregamento_id FROM notas WHERE chave=?", (chave,)).fetchone()


def test_abrir_normaliza_placa(conn, ids):
    cid = C.abrir(conn, " Fornecedor X ", " João ", " abc-1d23 ", ids["expedicao"], T)
    c = C.obter(conn, cid)
    # O nome gravado é o do cadastro ("FORNECEDOR X"), não o texto digitado.
    assert c["placa"] == "ABC1D23" and c["fornecedor"] == "FORNECEDOR X" and c["status"] == "ABERTO"


def test_abrir_campo_vazio(conn, ids):
    with pytest.raises(ErroNegocio, match="Preencha fornecedor, motorista e placa."):
        C.abrir(conn, "F", "  ", "ABC1234", ids["expedicao"], T)


def test_bipar_ok_vira_expedido(conn, ids, nota):
    chave = nota()
    cid = abrir(conn, ids)
    r = C.bipar(conn, cid, chave, ids["expedicao"], T)
    assert r["numero"] == 12345 and r["bipada_em"] == "2026-11-26T14:10:00"
    assert tuple(status_nota(conn, chave)) == ("EXPEDIDO", cid)


def test_bipar_chave_com_lixo_do_leitor(conn, ids, nota):
    chave = nota()
    cid = abrir(conn, ids)
    C.bipar(conn, cid, f" {chave}\r\n", ids["expedicao"], T)
    assert status_nota(conn, chave)["status"] == "EXPEDIDO"


def test_bipar_inexistente(conn, ids):
    from tests.conftest import montar_chave

    cid = abrir(conn, ids)
    with pytest.raises(ErroNegocio, match="Nota não cadastrada no Cross."):
        C.bipar(conn, cid, montar_chave(9), ids["expedicao"], T)


def test_bipar_chave_invalida(conn, ids):
    cid = abrir(conn, ids)
    with pytest.raises(ErroNegocio, match="44 dígitos"):
        C.bipar(conn, cid, "123", ids["expedicao"], T)


def test_bipar_duas_vezes_mesmo(conn, ids, nota):
    chave = nota()
    cid = abrir(conn, ids)
    C.bipar(conn, cid, chave, ids["expedicao"], T)
    with pytest.raises(ErroNegocio, match="NF 12345 já está neste carregamento."):
        C.bipar(conn, cid, chave, ids["expedicao"], T)


def test_bipar_em_outro_carregamento(conn, ids, nota):
    chave = nota()
    c1, c2 = abrir(conn, ids), abrir(conn, ids)
    C.bipar(conn, c1, chave, ids["expedicao"], T)
    with pytest.raises(ErroNegocio) as e:
        C.bipar(conn, c2, chave, ids["expedicao"], T)
    assert str(e.value) == "NF 12345 já expedida no carregamento 0001 em 26/11 14:10."


def test_bipar_carregamento_fechado(conn, ids, nota):
    c1, c2 = nota(1), nota(2)
    cid = abrir(conn, ids)
    C.bipar(conn, cid, c1, ids["expedicao"], T)
    C.fechar(conn, cid, T)
    with pytest.raises(ErroNegocio, match="Carregamento não está aberto."):
        C.bipar(conn, cid, c2, ids["expedicao"], T)


def test_remover_volta_em_cross(conn, ids, nota):
    chave = nota()
    cid = abrir(conn, ids)
    r = C.bipar(conn, cid, chave, ids["expedicao"], T)
    C.remover_nota(conn, cid, r["id"])
    n = conn.execute("SELECT status, carregamento_id, bipada_em FROM notas WHERE chave=?", (chave,)).fetchone()
    assert tuple(n) == ("EM_CROSS", None, None)
    with pytest.raises(ErroNegocio, match="Nota não está neste carregamento."):
        C.remover_nota(conn, cid, r["id"])


def test_fechar_vazio(conn, ids):
    cid = abrir(conn, ids)
    with pytest.raises(ErroNegocio, match="Bipe pelo menos uma nota antes de fechar."):
        C.fechar(conn, cid, T)


def test_fechar_reabrir_fechar(conn, ids, nota):
    chave = nota()
    cid = abrir(conn, ids)
    C.bipar(conn, cid, chave, ids["expedicao"], T)
    C.fechar(conn, cid, T)
    assert C.obter(conn, cid)["status"] == "AGUARDANDO_ASSINATURA"
    C.reabrir(conn, cid)
    c = C.obter(conn, cid)
    assert c["status"] == "ABERTO" and c["fechado_em"] is None
    C.fechar(conn, cid, T)
    with pytest.raises(ErroNegocio, match="Só é possível reabrir"):
        C.reabrir(conn, cid) or C.reabrir(conn, cid)


def test_cancelar_devolve_notas(conn, ids, nota):
    c1, c2 = nota(1), nota(2)
    cid = abrir(conn, ids)
    C.bipar(conn, cid, c1, ids["expedicao"], T)
    C.bipar(conn, cid, c2, ids["expedicao"], T)
    C.fechar(conn, cid, T)
    C.cancelar(conn, cid, "Caminhão quebrou", ids["expedicao"], T)
    c = C.obter(conn, cid)
    assert c["status"] == "CANCELADO" and c["cancelado_motivo"] == "Caminhão quebrou" and c["notas"] == []
    assert status_nota(conn, c1)["status"] == "EM_CROSS" and status_nota(conn, c2)["status"] == "EM_CROSS"
    with pytest.raises(ErroNegocio, match="Este carregamento não pode ser cancelado."):
        C.cancelar(conn, cid, "de novo", ids["expedicao"], T)


def test_cancelar_sem_motivo(conn, ids):
    cid = abrir(conn, ids)
    with pytest.raises(ErroNegocio, match="Informe o motivo."):
        C.cancelar(conn, cid, "  ", ids["expedicao"], T)


def test_listar(conn, ids, nota):
    abrir(conn, ids, "BETA")
    abrir(conn, ids, "ALFA")
    abrir(conn, ids, "BETA")
    assert len(C.listar(conn, "ABERTO")) == 3 and len(C.listar(conn, busca="alf")) == 1
    assert C.listar(conn)[0]["total_notas"] == 0


def test_abrir_exige_fornecedor_cadastrado(conn, ids):
    with pytest.raises(ErroNegocio, match="Fornecedor não cadastrado. Escolha um da lista ou cadastre um novo."):
        C.abrir(conn, "NAO EXISTE", "João", "ABC1D23", ids["expedicao"], T)
    cid = C.abrir(conn, "embala  sul", "João", "ABC1D23", ids["expedicao"], T)
    c = C.obter(conn, cid)
    fid = conn.execute("SELECT id FROM fornecedores WHERE nome='EMBALA SUL'").fetchone()[0]
    assert (c["fornecedor"], c["fornecedor_id"]) == ("EMBALA SUL", fid)


def test_abrir_recusa_fornecedor_desativado(conn, ids):
    from app import fornecedores as F

    F.definir_ativo(conn, F.por_chave(conn, "ALFA")["id"], False)
    with pytest.raises(ErroNegocio, match="Fornecedor não cadastrado"):
        C.abrir(conn, "ALFA", "João", "ABC1D23", ids["expedicao"], T)


def test_listar_acha_grafias_antigas_pelo_cadastro(conn, ids):
    from app import fornecedores as F

    fid = F.cadastrar(conn, "M M BEIJA FLOR", None)
    conn.execute("INSERT INTO carregamentos (fornecedor, fornecedor_id, motorista, placa, status, aberto_em, aberto_por)"
                 " VALUES ('MM Beijaflor', ?, 'J', 'AAA', 'ABERTO', '2026-11-01T08:00:00', ?)", (fid, ids["expedicao"]))
    conn.commit()
    assert [c["fornecedor"] for c in C.listar(conn, busca="beija flor")] == ["MM Beijaflor"]
