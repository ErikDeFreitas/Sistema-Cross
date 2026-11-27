"""PDF do recibo de carregamento (fpdf2, fontes core latin-1)."""
import io
from pathlib import Path

from fpdf import FPDF

from app.chave import formatar_chave
from app.formatos import data_hora, emitente

LOGO = Path(__file__).parent / "web" / "static" / "logo-tcm.png"
AZUL = (0, 51, 102)


def _t(texto: str) -> str:
    return (texto or "").encode("latin-1", "replace").decode("latin-1")


def gerar_recibo_pdf(carregamento: dict, assinatura_png: bytes | None, assinado_em: str | None) -> bytes:
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()
    if LOGO.exists():
        pdf.image(str(LOGO), x=10, y=8, h=14)
        pdf.set_y(26)
    pdf.set_font("Helvetica", "B", 15)
    pdf.set_text_color(*AZUL)
    pdf.cell(0, 9, _t(f"RECIBO DE CARREGAMENTO Nº {carregamento['id']:04d}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, _t(f"Fechado em: {data_hora(carregamento.get('fechado_em'))}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_font("Helvetica", "", 11)
    for rotulo, campo in (("Fornecedor", "fornecedor"), ("Motorista", "motorista"), ("Placa", "placa")):
        pdf.cell(0, 7, _t(f"{rotulo}: {carregamento.get(campo, '')}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    larguras = (22, 70, 98)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(230, 236, 245)
    for w, cab in zip(larguras, ("NF", "Emitente", "Chave de acesso")):
        pdf.cell(w, 7, _t(cab), border=1, fill=True)
    pdf.ln()
    pdf.set_font("Helvetica", "", 8)
    for n in carregamento.get("notas", []):
        pdf.cell(larguras[0], 6, str(n["numero"]), border=1)
        pdf.cell(larguras[1], 6, _t(emitente(n)[:42]), border=1)
        pdf.cell(larguras[2], 6, formatar_chave(n["chave"]), border=1)
        pdf.ln()
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, _t(f"Total de notas: {len(carregamento.get('notas', []))}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(8)

    pdf.set_font("Helvetica", "", 11)
    if assinatura_png:
        pdf.cell(0, 7, _t("Assinatura do motorista:"), new_x="LMARGIN", new_y="NEXT")
        pdf.image(io.BytesIO(assinatura_png), w=80)
        pdf.cell(0, 7, _t(f"Assinado em: {data_hora(assinado_em)}"), new_x="LMARGIN", new_y="NEXT")
    else:
        pdf.cell(0, 7, _t("Assinatura do motorista: ______________________________"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)
        pdf.cell(0, 7, _t("Data: ____/____/________"), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
