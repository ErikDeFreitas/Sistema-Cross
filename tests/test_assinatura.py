from datetime import datetime

import pytest

from app import carregamentos as C
from app.erros import ErroNegocio
from tests.conftest import png_assinatura

T = datetime(2026, 11, 27, 14, 35)


@pytest.fixture
def fechado(conn, ids, nota):
    cid = C.abrir(conn, "EMBALA SUL", "João", "ABC1D23", ids["expedicao"], T)
    C.bipar(conn, cid, nota(1), ids["expedicao"], T)
    C.bipar(conn, cid, nota(2), ids["expedicao"], T)
    C.fechar(conn, cid, T)
    return cid


def test_assinar_tablet(conn, armazem, fechado):
    C.assinar_tablet(conn, armazem, fechado, png_assinatura(), T)
    c = C.obter(conn, fechado)
    assert c["status"] == "ASSINADO" and c["assinatura_tipo"] == "TABLET" and c["assinado_em"] == "2026-11-27T14:35:00"
    assert armazem.abrir(c["recibo_path"]).startswith(b"%PDF") and armazem.abrir(c["assinatura_path"]).startswith(b"\x89PNG")


def test_assinar_duas_vezes(conn, armazem, fechado):
    C.assinar_tablet(conn, armazem, fechado, png_assinatura(), T)
    antes = C.obter(conn, fechado)["recibo_path"]
    with pytest.raises(ErroNegocio, match="Este carregamento não está aguardando assinatura."):
        C.assinar_tablet(conn, armazem, fechado, png_assinatura(), T)
    assert C.obter(conn, fechado)["recibo_path"] == antes


def test_assinatura_vazia(conn, armazem, fechado):
    for ruim in (b"", png_assinatura(4, 4), b"\x89PNG\r\n\x1a\n" + b"x" * 2000):
        with pytest.raises(ErroNegocio, match="Assinatura vazia ou inválida."):
            C.assinar_tablet(conn, armazem, fechado, ruim, T)
    assert C.obter(conn, fechado)["status"] == "AGUARDANDO_ASSINATURA"


def test_assinatura_quadro_em_branco(conn, armazem, fechado):
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGBA", (800, 260), (255, 255, 255, 0)).save(buf, "PNG")
    branco = buf.getvalue() + b""
    buf2 = io.BytesIO()
    Image.new("RGB", (800, 260), "white").save(buf2, "PNG", compress_level=0)
    for png in (branco, buf2.getvalue()):
        with pytest.raises(ErroNegocio, match="Assinatura vazia ou inválida."):
            C.assinar_tablet(conn, armazem, fechado, png, T)


def test_assinar_aberto_falha(conn, armazem, ids):
    cid = C.abrir(conn, "F", "M", "P1", ids["expedicao"], T)
    with pytest.raises(ErroNegocio, match="não está aguardando assinatura"):
        C.assinar_tablet(conn, armazem, cid, png_assinatura(), T)


def test_assinar_papel_exige_anexo(conn, armazem, ids, fechado):
    msg = "Anexe a foto ou o scan do recibo assinado"
    with pytest.raises(ErroNegocio, match=msg):
        C.assinar_papel(conn, armazem, fechado, "foto.jpg", b"", ids["expedicao"], T)
    with pytest.raises(ErroNegocio, match=msg):
        C.assinar_papel(conn, armazem, fechado, "foto.txt", b"abc", ids["expedicao"], T)
    C.assinar_papel(conn, armazem, fechado, "FOTO.JPG", b"\xff\xd8jpeg", ids["expedicao"], T)
    c = C.obter(conn, fechado)
    assert c["status"] == "ASSINADO" and c["assinatura_tipo"] == "PAPEL" and c["assinado_registrado_por"] == ids["expedicao"]
    assert armazem.abrir(c["anexo_path"]) == b"\xff\xd8jpeg"


def test_estorno_depois_assinado(conn, armazem, ids, fechado):
    C.assinar_tablet(conn, armazem, fechado, png_assinatura(), T)
    c = C.obter(conn, fechado)
    recibo = armazem.abrir(c["recibo_path"])
    nid = c["notas"][0]["id"]
    C.estornar(conn, fechado, nid, "Nota devolvida", ids["admin"], T)
    assert conn.execute("SELECT status FROM notas WHERE id=?", (nid,)).fetchone()[0] == "EM_CROSS"
    c2 = C.obter(conn, fechado)
    assert len(c2["estornos"]) == 1 and c2["estornos"][0]["motivo"] == "Nota devolvida"
    assert armazem.abrir(c2["recibo_path"]) == recibo
    with pytest.raises(ErroNegocio, match="Nota não está neste carregamento."):
        C.estornar(conn, fechado, nid, "de novo", ids["admin"], T)


def test_estorno_sem_motivo(conn, armazem, ids, fechado):
    C.assinar_tablet(conn, armazem, fechado, png_assinatura(), T)
    with pytest.raises(ErroNegocio, match="Informe o motivo."):
        C.estornar(conn, fechado, C.obter(conn, fechado)["notas"][0]["id"], "", ids["admin"], T)


def test_estorno_antes_de_assinar(conn, ids, fechado):
    with pytest.raises(ErroNegocio, match="Antes da assinatura, reabra o carregamento para corrigir."):
        C.estornar(conn, fechado, 1, "x", ids["admin"], T)


def test_recibo_para_imprimir(conn, fechado):
    import io

    from pypdf import PdfReader

    pdf = C.recibo_para_imprimir(conn, fechado)
    assert "Assinatura do motorista:" in PdfReader(io.BytesIO(pdf)).pages[0].extract_text()


def test_excluir_nota_ja_estornada(conn, armazem, ids, fechado):
    from app.notas import excluir_nota, listar_exclusoes

    C.assinar_tablet(conn, armazem, fechado, png_assinatura(), T)
    nid = C.obter(conn, fechado)["notas"][0]["id"]
    C.estornar(conn, fechado, nid, "Nota devolvida", ids["admin"], T)
    excluir_nota(conn, nid, "Cliente cancelou", ids["admin"], T)
    assert conn.execute("SELECT COUNT(*) FROM estornos WHERE nota_id=?", (nid,)).fetchone()[0] == 0
    [r] = listar_exclusoes(conn)
    assert "Nota devolvida" in r["estornos"] and r["motivo"] == "Cliente cancelou"
    assert C.obter(conn, fechado)["status"] == "ASSINADO"
