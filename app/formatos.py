"""Formatação comum (usada no PDF e nas telas)."""
from app.relogio import de_iso


def data_hora(iso: str | None) -> str:
    d = de_iso(iso)
    return f"{d:%d/%m/%Y %H:%M}" if d else ""


def cnpj(doc: str | None) -> str:
    doc = doc or ""
    if len(doc) == 14 and doc.isdigit():
        return f"{doc[:2]}.{doc[2:5]}.{doc[5:8]}/{doc[8:12]}-{doc[12:]}"
    if len(doc) == 11 and doc.isdigit():
        return f"{doc[:3]}.{doc[3:6]}.{doc[6:9]}-{doc[9:]}"
    return doc


def emitente(nota: dict) -> str:
    return nota.get("emit_nome") or cnpj(nota.get("emit_cnpj"))


def destinatario(nota: dict) -> str:
    return nota.get("dest_nome") or cnpj(nota.get("dest_doc")) or "—"
