import io

from pypdf import PdfReader

from app.recibo import gerar_recibo_pdf
from tests.conftest import montar_chave, png_assinatura


def texto(pdf: bytes) -> str:
    return "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)


def carregamento(**kw):
    c = {"id": 7, "fornecedor": "EMBALA SUL", "motorista": "João Silva", "placa": "ABC1D23",
         "fechado_em": "2026-11-27T14:32:00",
         "notas": [{"numero": 12345, "emit_nome": "ACME EMBALAGENS LTDA", "emit_cnpj": "11222333000181",
                    "chave": montar_chave(12345)},
                   {"numero": 12346, "emit_nome": "", "emit_cnpj": "11222333000181", "chave": montar_chave(12346)}]}
    c.update(kw)
    return c


def test_recibo_contem_cabecalho_e_notas():
    t = texto(gerar_recibo_pdf(carregamento(), None, None))
    for trecho in ("RECIBO DE CARREGAMENTO Nº 0007", "27/11/2026 14:32", "Fornecedor: EMBALA SUL",
                   "Motorista: João Silva", "Placa: ABC1D23", "Total de notas: 2", "12345", "ACME EMBALAGENS LTDA",
                   "NF", "Emitente", "Chave de acesso"):
        assert trecho in t, trecho


def test_recibo_emitente_vazio_mostra_cnpj():
    assert "11.222.333/0001-81" in texto(gerar_recibo_pdf(carregamento(), None, None))


def test_recibo_sem_assinatura_tem_linha():
    assert "Assinatura do motorista:" in texto(gerar_recibo_pdf(carregamento(), None, None))


def test_recibo_com_assinatura():
    pdf = gerar_recibo_pdf(carregamento(), png_assinatura(), "2026-11-27T14:35:00")
    t = texto(pdf)
    assert "Assinado em: 27/11/2026 14:35" in t
    assert len(PdfReader(io.BytesIO(pdf)).pages[0].images) >= 1


def test_acentos():
    assert "AÇÚCAR & CIA" in texto(gerar_recibo_pdf(carregamento(fornecedor="AÇÚCAR & CIA"), None, None))
