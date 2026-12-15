"""Filtros Jinja."""
from app.carregamentos import ROTULO_STATUS
from app.chave import formatar_chave
from app.formatos import cnpj, data_hora, destinatario, emitente
from app.relogio import de_iso

ROTULO_NOTA = {"EM_CROSS": "Em Cross", "EXPEDIDO": "Expedido"}


def status_carregamento(c: dict) -> str:
    if c.get("status") == "ASSINADO" and c.get("assinatura_tipo") == "PAPEL":
        return "Assinado em papel"
    return ROTULO_STATUS.get(c.get("status"), c.get("status", ""))


COR_CARREGAMENTO = {"ABERTO": "azul", "AGUARDANDO_ASSINATURA": "amarelo", "ASSINADO": "verde",
                    "CANCELADO": "vermelho"}


def cor_carregamento(c: dict) -> str:
    """Classe da etiqueta de status (assinado em papel fica roxo para diferenciar)."""
    if c.get("status") == "ASSINADO" and c.get("assinatura_tipo") == "PAPEL":
        return "roxo"
    return COR_CARREGAMENTO.get(c.get("status"), "")


def hora(iso: str | None) -> str:
    d = de_iso(iso)
    return f"{d:%H:%M}" if d else ""


def registrar(env) -> None:
    env.filters.update(
        data_hora=data_hora,
        hora=hora,
        cnpj=cnpj,
        chave=formatar_chave,
        emitente=emitente,
        destinatario=destinatario,
        status_nota=lambda s: ROTULO_NOTA.get(s, s),
        status_carregamento=status_carregamento,
        cor_carregamento=cor_carregamento,
        num=lambda n: f"{int(n):04d}",
    )
