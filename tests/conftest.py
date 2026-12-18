from xml.sax.saxutils import escape

import pytest

from app.chave import calcular_dv

NS = "http://www.portalfiscal.inf.br/nfe"


def montar_chave(numero=12345, serie=1, cnpj_emit="11222333000181") -> str:
    base = "35" + "2611" + cnpj_emit + "55" + f"{serie:03d}" + f"{numero:09d}" + "1" + "00000001"
    return base + str(calcular_dv(base))


def fazer_xml_nfe(numero=12345, serie=1, cnpj_emit="11222333000181", nome_emit="ACME EMBALAGENS LTDA",
                  itens=(("EMB-01", "CAIXA PAPELAO", 10.0, "UN"),), valor=150.0, com_protocolo=True,
                  encoding="UTF-8", bom=False, dest_cpf=None, nome_dest="TCM LOGISTICA"):
    chave = montar_chave(numero, serie, cnpj_emit)
    dets = "".join(
        f'<det nItem="{i}"><prod><cProd>{escape(c)}</cProd><xProd>{escape(d)}</xProd>'
        f"<uCom>{u}</uCom><qCom>{q:.4f}</qCom><qTrib>{q:.4f}</qTrib></prod></det>"
        for i, (c, d, q, u) in enumerate(itens, 1)
    )
    dest_doc = f"<CPF>{dest_cpf}</CPF>" if dest_cpf else "<CNPJ>99888777000166</CNPJ>"
    nfe = (
        f'<NFe xmlns="{NS}"><infNFe Id="NFe{chave}" versao="4.00">'
        f"<ide><cUF>35</cUF><serie>{serie}</serie><nNF>{numero}</nNF>"
        f"<dhEmi>2026-11-19T08:00:00-03:00</dhEmi></ide>"
        f"<emit><CNPJ>{cnpj_emit}</CNPJ><xNome>{escape(nome_emit)}</xNome></emit>"
        f"<dest>{dest_doc}<xNome>{escape(nome_dest)}</xNome></dest>"
        f"{dets}<total><ICMSTot><vNF>{valor:.2f}</vNF></ICMSTot></total>"
        f"</infNFe></NFe>"
    )
    if com_protocolo:
        corpo = (
            f'<nfeProc xmlns="{NS}" versao="4.00">{nfe}<protNFe versao="4.00"><infProt>'
            f"<chNFe>{chave}</chNFe><dhRecbto>2026-11-20T10:15:30-03:00</dhRecbto>"
            f"<cStat>100</cStat></infProt></protNFe></nfeProc>"
        )
    else:
        corpo = nfe
    xml = f'<?xml version="1.0" encoding="{encoding}"?>{corpo}'.encode(encoding)
    if bom:
        xml = b"\xef\xbb\xbf" + xml if encoding.upper() == "UTF-8" else xml
    return chave, xml


BILLION_LAUGHS = b"""<?xml version="1.0"?>
<!DOCTYPE lolz [<!ENTITY lol "lol"><!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">
<!ENTITY lol3 "&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;">]>
<nfeProc xmlns="http://www.portalfiscal.inf.br/nfe">&lol3;</nfeProc>"""


@pytest.fixture
def conn():
    from app.db import conectar, criar_schema

    c = conectar(":memory:")
    criar_schema(c)
    yield c
    c.close()


@pytest.fixture
def armazem(tmp_path):
    from app.armazem import Armazem

    return Armazem(tmp_path / "arquivos")


SENHA_TESTE = "senha-teste"
# Fornecedores fictícios que os testes usam ao abrir carregamento (a abertura exige fornecedor cadastrado).
FORNECEDORES_TESTE = ("EMBALA SUL", "F", "FORN X", "FORNECEDOR X", "A", "B", "ALFA", "BETA", "ALFA EMB")


def cadastrar_fornecedores_teste(conn):
    from app.fornecedores import cadastrar

    for nome in FORNECEDORES_TESTE:
        cadastrar(conn, nome, None)


@pytest.fixture
def ids(conn):
    from app.usuarios import criar_usuario

    ids = {
        p.lower(): criar_usuario(conn, p.lower(), p.title(), SENHA_TESTE, p)
        for p in ("LANCAR", "EXPEDICAO", "TABLET", "ADMIN")
    }
    cadastrar_fornecedores_teste(conn)
    return ids


@pytest.fixture
def nota(conn, armazem, ids):
    """Cadastra notas via XML e devolve a chave. Uso: chave = nota(numero=1)."""
    from datetime import datetime

    from app.notas import cadastrar_xmls

    def _f(numero=12345, **kw):
        chave, xml = fazer_xml_nfe(numero=numero, **kw)
        cadastrar_xmls(conn, armazem, [(f"{numero}.xml", xml)], ids["lancar"], datetime(2026, 11, 20, 8))
        return chave

    return _f


def png_assinatura(w=200, h=80) -> bytes:
    """PNG RGB com ruído (garante > 1000 bytes)."""
    import os
    import struct
    import zlib

    raw = b"".join(b"\x00" + os.urandom(w * 3) for _ in range(h))

    def chunk(tipo, dados):
        return struct.pack(">I", len(dados)) + tipo + dados + struct.pack(">I", zlib.crc32(tipo + dados) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


@pytest.fixture
def web(tmp_path):
    """App web isolado. web.login(perfil) devolve um TestClient logado; web.conn acessa o banco."""
    from fastapi.testclient import TestClient

    from app.config import Config
    from app.db import conectar
    from app.usuarios import criar_usuario
    from app.web.main import create_app

    cfg = Config(tmp_path / "dados", None, "chave-teste")
    app = create_app(cfg)

    class Web:
        pass

    w = Web()
    w.app, w.cfg = app, cfg
    w.conn = conectar(cfg.db_path)
    w.ids = {p.lower(): criar_usuario(w.conn, p.lower(), p.title(), SENHA_TESTE, p)
             for p in ("LANCAR", "EXPEDICAO", "TABLET", "ADMIN")}
    cadastrar_fornecedores_teste(w.conn)

    def login(perfil: str):
        c = TestClient(app)
        r = c.post("/login", data={"login": perfil.lower(), "senha": SENHA_TESTE}, follow_redirects=False)
        assert r.status_code == 303, r.text
        return c

    w.login = login
    w.anon = lambda: TestClient(app)
    yield w
    w.conn.close()
