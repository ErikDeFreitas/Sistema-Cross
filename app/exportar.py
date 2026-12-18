"""Exportar a "Planilha 3" (embalagens) em .xlsx por período e situação.

No Excel, "expedida" = nota de carregamento que o motorista já assinou (data = assinado_em).
Nota bipada em carregamento ainda não assinado sai como Em Cross.
FORNECEDOR e CNPJ = destinatário da nota (quem recebe), não o emitente.
"""
import sqlite3
from datetime import date, datetime
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font

from app.erros import ErroNegocio
from app.formatos import cnpj
from app.relogio import de_iso

SITUACOES = ("CROSS", "EXPEDIDAS", "AMBAS")
ROTULO_SITUACAO = {"CROSS": "Em Cross", "EXPEDIDAS": "Expedidas", "AMBAS": "Ambas"}
EM_CROSS, EXPEDIDA = "EM CROSS 🚨", "EXPEDIDA ✅"
COLUNAS = [  # (título, chave da linha, largura)
    ("DATA ENTRADA", "entrada", 14), ("DATA EXPEDIÇÃO", "expedicao", 16), ("DIAS ABERTO", "dias", 13),
    ("NF", "nf", 10), ("DESCRIÇÃO", "descricao", 18), ("VALOR NF", "valor", 14), ("CNPJ", "cnpj", 17),
    ("FORNECEDOR", "fornecedor", 40), ("QTDE", "qtde", 9), ("STATUS", "status", 14), ("CHAVE", "chave", 48),
]
_EXPEDIDA_SQL = "c.status = 'ASSINADO'"
_FILTROS = {
    "CROSS": f"(NOT COALESCE({_EXPEDIDA_SQL}, 0) AND substr(n.entrada_em, 1, 10) BETWEEN :de AND :ate)",
    "EXPEDIDAS": f"({_EXPEDIDA_SQL} AND substr(c.assinado_em, 1, 10) BETWEEN :de AND :ate)",
}
_FILTROS["AMBAS"] = f"({_FILTROS['CROSS']} OR {_FILTROS['EXPEDIDAS']})"


def linhas(conn: sqlite3.Connection, de: date, ate: date, situacao: str, hoje: date) -> list[dict]:
    if situacao not in SITUACOES:
        raise ErroNegocio("Situação inválida.")
    if de > ate:
        raise ErroNegocio("A data inicial não pode ser depois da final.")
    rows = conn.execute(
        "SELECT n.numero, n.entrada_em, n.valor_total, n.dest_nome, n.dest_doc, n.chave,"
        f" CASE WHEN {_EXPEDIDA_SQL} THEN c.assinado_em END AS expedida_em, i.codigo, i.quantidade"
        " FROM notas n LEFT JOIN carregamentos c ON c.id = n.carregamento_id"
        " LEFT JOIN itens i ON i.nota_id = n.id"
        f" WHERE {_FILTROS[situacao]} ORDER BY n.entrada_em, n.numero, n.id, i.id",
        {"de": de.isoformat(), "ate": ate.isoformat()},
    ).fetchall()
    out = []
    for r in rows:
        entrada = de_iso(r["entrada_em"]).date()
        expedicao = de_iso(r["expedida_em"]).date() if r["expedida_em"] else None
        out.append({
            "entrada": entrada, "expedicao": expedicao, "dias": ((expedicao or hoje) - entrada).days,
            "nf": r["numero"], "descricao": r["codigo"], "valor": r["valor_total"], "cnpj": r["dest_doc"] or "",
            "fornecedor": r["dest_nome"] or cnpj(r["dest_doc"]), "qtde": r["quantidade"],
            "status": EXPEDIDA if expedicao else EM_CROSS, "chave": r["chave"],
        })
    return out


def entrada_mais_antiga_em_cross(conn: sqlite3.Connection) -> date | None:
    """Data de entrada da nota mais antiga que ainda está Em Cross (pré-filtro da tela)."""
    r = conn.execute(
        "SELECT MIN(substr(n.entrada_em, 1, 10)) FROM notas n"
        " LEFT JOIN carregamentos c ON c.id = n.carregamento_id"
        f" WHERE NOT COALESCE({_EXPEDIDA_SQL}, 0)"
    ).fetchone()[0]
    return date.fromisoformat(r) if r else None


def gerar_xlsx(linhas: list[dict]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Planilha 3"
    ws.append([titulo for titulo, _, _ in COLUNAS])
    for celula in ws[1]:
        celula.font = Font(bold=True)
    for l in linhas:
        ws.append([datetime.combine(v, datetime.min.time()) if isinstance(v, date) else v
                   for v in (l[k] for _, k, _ in COLUNAS)])
    formatos = {"entrada": "DD/MM/YYYY", "expedicao": "DD/MM/YYYY", "valor": '"R$" #,##0.00', "cnpj": "@", "chave": "@"}
    for i, (_, chave, largura) in enumerate(COLUNAS, 1):
        letra = ws.cell(row=1, column=i).column_letter
        ws.column_dimensions[letra].width = largura
        if chave in formatos:
            for (celula,) in ws.iter_rows(min_row=2, min_col=i, max_col=i):
                celula.number_format = formatos[chave]
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def nome_arquivo(de: date, ate: date) -> str:
    return f"Embalagens Man - {de:%d-%m-%Y} a {ate:%d-%m-%Y}.xlsx"
