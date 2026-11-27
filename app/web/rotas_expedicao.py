"""Expedição: carregamentos e bipagem."""
from fastapi import APIRouter, Body, Depends, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse

from app import carregamentos as C
from app.erros import ErroNegocio
from app.formatos import emitente
from app.web.auth import exigir
from app.web.deps import get_armazem, get_conn
from app.web.formato import hora
from app.web.render import avisar, render

router = APIRouter()
expedicao = exigir("EXPEDICAO")


def _url(cid: int) -> str:
    return f"/expedicao/carregamentos/{cid}"


def _tela_inicial(request, u, conn, **ctx):
    return render(request, "expedicao.html", u, abertos=C.listar(conn, "ABERTO"),
                  aguardando=C.listar(conn, "AGUARDANDO_ASSINATURA"),
                  fornecedores=C.fornecedores_usados(conn), **ctx)


@router.get("/expedicao")
def pagina(request: Request, u=Depends(expedicao), conn=Depends(get_conn)):
    return _tela_inicial(request, u, conn)


@router.post("/expedicao/carregamentos")
def abrir(request: Request, fornecedor: str = Form(""), motorista: str = Form(""), placa: str = Form(""),
          u=Depends(expedicao), conn=Depends(get_conn)):
    try:
        cid = C.abrir(conn, fornecedor, motorista, placa, u["id"])
    except ErroNegocio as e:
        return _tela_inicial(request, u, conn, erro=str(e),
                             form={"fornecedor": fornecedor, "motorista": motorista, "placa": placa})
    return RedirectResponse(_url(cid), status_code=303)


@router.get("/expedicao/carregamentos/{cid}")
def carregamento(request: Request, cid: int, u=Depends(expedicao), conn=Depends(get_conn)):
    c = C.obter(conn, cid)
    if c is None:
        raise HTTPException(404)
    return render(request, "carregamento_bipagem.html", u, c=c)


@router.post("/expedicao/carregamentos/{cid}/bipar")
def bipar(cid: int, dados: dict = Body(default={}), u=Depends(expedicao), conn=Depends(get_conn)):
    try:
        n = C.bipar(conn, cid, str(dados.get("chave", "")), u["id"])
    except ErroNegocio as e:
        return {"ok": False, "mensagem": str(e)}
    total = conn.execute("SELECT COUNT(*) FROM notas WHERE carregamento_id=?", (cid,)).fetchone()[0]
    return {"ok": True, "mensagem": f"NF {n['numero']} adicionada.", "total": total,
            "nota": {"id": n["id"], "numero": n["numero"], "emitente": emitente(n), "horario": hora(n["bipada_em"])}}


def _acao(request: Request, cid: int, fn, sucesso: str):
    try:
        fn()
        avisar(request, sucesso)
    except ErroNegocio as e:
        avisar(request, str(e), "erro")
    return RedirectResponse(_url(cid), status_code=303)


@router.post("/expedicao/carregamentos/{cid}/notas/{nid}/remover")
def remover(request: Request, cid: int, nid: int, u=Depends(expedicao), conn=Depends(get_conn)):
    return _acao(request, cid, lambda: C.remover_nota(conn, cid, nid), "Nota removida. Ela voltou para Em Cross.")


@router.post("/expedicao/carregamentos/{cid}/fechar")
def fechar(request: Request, cid: int, u=Depends(expedicao), conn=Depends(get_conn)):
    return _acao(request, cid, lambda: C.fechar(conn, cid),
                 "Carregamento fechado. Ele já aparece no tablet para o motorista assinar.")


@router.post("/expedicao/carregamentos/{cid}/reabrir")
def reabrir(request: Request, cid: int, u=Depends(expedicao), conn=Depends(get_conn)):
    return _acao(request, cid, lambda: C.reabrir(conn, cid), "Carregamento reaberto para correção.")


@router.post("/expedicao/carregamentos/{cid}/cancelar")
def cancelar(request: Request, cid: int, motivo: str = Form(""), u=Depends(expedicao), conn=Depends(get_conn)):
    return _acao(request, cid, lambda: C.cancelar(conn, cid, motivo, u["id"]),
                 "Carregamento cancelado. As notas voltaram para Em Cross.")


@router.post("/expedicao/carregamentos/{cid}/assinar-papel")
async def assinar_papel(request: Request, cid: int, anexo: UploadFile | None = None, u=Depends(expedicao),
                        conn=Depends(get_conn), armazem=Depends(get_armazem)):
    limite = 20 * 1024 * 1024
    nome = anexo.filename if anexo else ""
    conteudo = await anexo.read(limite + 1) if anexo else b""
    if len(conteudo) > limite:
        avisar(request, "Arquivo maior que 20 MB.", "erro")
        return RedirectResponse(_url(cid), status_code=303)
    return _acao(request, cid, lambda: C.assinar_papel(conn, armazem, cid, nome, conteudo, u["id"]),
                 "Assinatura em papel registrada.")
