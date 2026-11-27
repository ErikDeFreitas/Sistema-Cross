"""Achados da revisão final: corridas entre checagem de status e gravação."""
from datetime import datetime, date

import pytest

from app import carregamentos as C
from app.erros import ErroNegocio
from tests.conftest import png_assinatura

T = datetime(2026, 11, 27, 14, 0)


def interleave(monkeypatch, durante):
    """Faz _carregamento devolver a linha lida ANTES de `durante()` commitar (simula outra requisição)."""
    original = C._carregamento
    feito = {"x": False}

    def falso(conn, cid):
        linha = original(conn, cid)
        if not feito["x"]:
            feito["x"] = True
            durante()
        return linha

    monkeypatch.setattr(C, "_carregamento", falso)


def aberto_com(conn, ids, nota, *numeros):
    cid = C.abrir(conn, "F", "M", "ABC1234", ids["expedicao"], T)
    for n in numeros:
        C.bipar(conn, cid, nota(n), ids["expedicao"], T)
    return cid


def test_bipar_enquanto_cancela_nao_prende_nota(conn, ids, nota, monkeypatch):
    cid = aberto_com(conn, ids, nota, 1)
    chave2 = nota(2)
    interleave(monkeypatch, lambda: C.cancelar(conn, cid, "x", ids["expedicao"], T))
    with pytest.raises(ErroNegocio, match="Carregamento não está aberto."):
        C.bipar(conn, cid, chave2, ids["expedicao"], T)
    st = conn.execute("SELECT status, carregamento_id FROM notas WHERE chave=?", (chave2,)).fetchone()
    assert tuple(st) == ("EM_CROSS", None)


def test_reabrir_enquanto_assina_nao_desfaz_assinatura(conn, armazem, ids, nota, monkeypatch):
    cid = aberto_com(conn, ids, nota, 1)
    C.fechar(conn, cid, T)
    interleave(monkeypatch, lambda: C.assinar_papel(conn, armazem, cid, "a.jpg", b"\xff\xd8x", ids["expedicao"], T))
    with pytest.raises(ErroNegocio):
        C.reabrir(conn, cid)
    assert C.obter(conn, cid)["status"] == "ASSINADO"


def test_cancelar_enquanto_assina(conn, armazem, ids, nota, monkeypatch):
    cid = aberto_com(conn, ids, nota, 1)
    C.fechar(conn, cid, T)
    interleave(monkeypatch, lambda: C.assinar_papel(conn, armazem, cid, "a.jpg", b"\xff\xd8x", ids["expedicao"], T))
    with pytest.raises(ErroNegocio):
        C.cancelar(conn, cid, "x", ids["expedicao"], T)
    c = C.obter(conn, cid)
    assert c["status"] == "ASSINADO" and len(c["notas"]) == 1


def test_remover_enquanto_fecha(conn, ids, nota, monkeypatch):
    cid = aberto_com(conn, ids, nota, 1, 2)
    nid = C.obter(conn, cid)["notas"][0]["id"]
    interleave(monkeypatch, lambda: C.fechar(conn, cid, T))
    with pytest.raises(ErroNegocio):
        C.remover_nota(conn, cid, nid)
    assert len(C.obter(conn, cid)["notas"]) == 2


def test_fechar_enquanto_remove_ultima(conn, ids, nota, monkeypatch):
    cid = aberto_com(conn, ids, nota, 1)
    nid = C.obter(conn, cid)["notas"][0]["id"]
    interleave(monkeypatch, lambda: C.remover_nota(conn, cid, nid))
    with pytest.raises(ErroNegocio, match="Bipe pelo menos uma nota"):
        C.fechar(conn, cid, T)
    assert C.obter(conn, cid)["status"] == "ABERTO"


def test_assinar_lista_que_mudou(conn, armazem, ids, nota):
    cid = aberto_com(conn, ids, nota, 1)
    C.fechar(conn, cid, T)
    versao_vista = C.obter(conn, cid)["versao"]
    C.reabrir(conn, cid)
    C.bipar(conn, cid, nota(2), ids["expedicao"], T)
    C.fechar(conn, cid, T)
    with pytest.raises(ErroNegocio, match="A lista de notas mudou"):
        C.assinar_tablet(conn, armazem, cid, png_assinatura(), T, versao=versao_vista)
    C.assinar_tablet(conn, armazem, cid, png_assinatura(), T, versao=C.obter(conn, cid)["versao"])
    assert C.obter(conn, cid)["status"] == "ASSINADO"


def test_anexo_papel_conteudo_invalido(conn, armazem, ids, nota):
    cid = aberto_com(conn, ids, nota, 1)
    C.fechar(conn, cid, T)
    with pytest.raises(ErroNegocio, match="Anexe a foto ou o scan"):
        C.assinar_papel(conn, armazem, cid, "foto.jpg", b"texto qualquer", ids["expedicao"], T)


def test_listar_por_data(conn, ids):
    C.abrir(conn, "A", "M", "P1", ids["expedicao"], datetime(2026, 11, 20, 9))
    C.abrir(conn, "B", "M", "P2", ids["expedicao"], datetime(2026, 11, 27, 9))
    assert [c["fornecedor"] for c in C.listar(conn, data=date(2026, 11, 27))] == ["B"]
