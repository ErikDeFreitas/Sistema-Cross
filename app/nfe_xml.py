"""Leitura do XML da NF-e (sempre via defusedxml)."""
from dataclasses import dataclass, field

from defusedxml import ElementTree as DET

from app.chave import normalizar_chave, validar_chave
from app.erros import XMLInvalido

NS = {"n": "http://www.portalfiscal.inf.br/nfe"}
MSG_INVALIDO = "Arquivo não é uma NF-e válida."


@dataclass
class ItemNota:
    codigo: str
    descricao: str
    quantidade: float
    unidade: str


@dataclass
class NotaXML:
    chave: str
    numero: int
    serie: int
    emissao: str | None
    autorizacao: str | None
    emit_cnpj: str
    emit_nome: str
    dest_doc: str
    dest_nome: str
    valor_total: float
    itens: list[ItemNota] = field(default_factory=list)


def _txt(el, caminho: str, padrao: str | None = "") -> str | None:
    if el is None:
        return padrao
    achado = el.find(caminho, NS)
    if achado is None or achado.text is None:
        return padrao
    return achado.text.strip()


def _num(valor: str | None, tipo=float):
    try:
        return tipo(valor)
    except (TypeError, ValueError):
        raise XMLInvalido(MSG_INVALIDO)


def parse_nfe(conteudo: bytes) -> NotaXML:
    bom = b"\xef\xbb\xbf"
    conteudo = conteudo or b""
    if conteudo.startswith(bom):
        conteudo = bom + conteudo[len(bom):].lstrip()
    else:
        conteudo = conteudo.lstrip()
    try:
        raiz = DET.fromstring(conteudo)
    except Exception:  # ParseError, DTDForbidden, EntitiesForbidden, etc.
        raise XMLInvalido(MSG_INVALIDO)

    if raiz.tag == f"{{{NS['n']}}}infNFe":
        inf = raiz
    else:
        inf = raiz.find(".//n:infNFe", NS)
    if inf is None:
        raise XMLInvalido(MSG_INVALIDO)

    ch = _txt(raiz, ".//n:protNFe/n:infProt/n:chNFe", None)
    chave = normalizar_chave(ch if ch else (inf.get("Id") or "")[3:])
    validar_chave(chave)

    emit = inf.find("n:emit", NS)
    dest = inf.find("n:dest", NS)
    itens = [
        ItemNota(
            codigo=_txt(det, "n:prod/n:cProd"),
            descricao=_txt(det, "n:prod/n:xProd"),
            quantidade=_num(_txt(det, "n:prod/n:qCom", "0")),
            unidade=_txt(det, "n:prod/n:uCom"),
        )
        for det in inf.findall("n:det", NS)
    ]
    return NotaXML(
        chave=chave,
        numero=_num(_txt(inf, "n:ide/n:nNF", None), int),
        serie=_num(_txt(inf, "n:ide/n:serie", None), int),
        emissao=_txt(inf, "n:ide/n:dhEmi", None),
        autorizacao=_txt(raiz, ".//n:protNFe/n:infProt/n:dhRecbto", None),
        emit_cnpj=_txt(emit, "n:CNPJ") or _txt(emit, "n:CPF"),
        emit_nome=_txt(emit, "n:xNome"),
        dest_doc=_txt(dest, "n:CNPJ") or _txt(dest, "n:CPF"),
        dest_nome=_txt(dest, "n:xNome"),
        valor_total=_num(_txt(inf, "n:total/n:ICMSTot/n:vNF", "0")),
        itens=itens,
    )
