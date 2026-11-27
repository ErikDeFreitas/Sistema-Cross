"""Tablet: fila de carregamentos aguardando assinatura e quadro de assinatura."""
import base64
import binascii

from fastapi import APIRouter, Body, Depends, Request
from fastapi.responses import RedirectResponse

from app import carregamentos as C
from app.erros import ErroNegocio
from app.web.auth import exigir
from app.web.deps import get_armazem, get_conn
from app.web.render import render

router = APIRouter()
tablet = exigir("TABLET")
PREFIXO = "data:image/png;base64,"
INVALIDA = {"ok": False, "mensagem": "Assinatura vazia ou inválida."}


@router.get("/tablet")
def fila(request: Request, u=Depends(tablet), conn=Depends(get_conn)):
    return render(request, "tablet_fila.html", u, lista=C.listar(conn, "AGUARDANDO_ASSINATURA"))


@router.get("/tablet/{cid}")
def assinar_pagina(request: Request, cid: int, u=Depends(tablet), conn=Depends(get_conn)):
    c = C.obter(conn, cid)
    if c is None or c["status"] != "AGUARDANDO_ASSINATURA":
        return RedirectResponse("/tablet", status_code=303)
    return render(request, "tablet_assinar.html", u, c=c)


@router.post("/tablet/{cid}/assinar")
def assinar(cid: int, dados: dict = Body(default={}), u=Depends(tablet), conn=Depends(get_conn),
            armazem=Depends(get_armazem)):
    imagem = dados.get("imagem")
    if not isinstance(imagem, str) or not imagem.startswith(PREFIXO):
        return INVALIDA
    try:
        png = base64.b64decode(imagem[len(PREFIXO):], validate=True)
    except (binascii.Error, ValueError):
        return INVALIDA
    versao = dados.get("versao")
    if not isinstance(versao, int):
        return {"ok": False, "mensagem": C.MSG_LISTA_MUDOU}
    try:
        C.assinar_tablet(conn, armazem, cid, png, versao=versao)
    except ErroNegocio as e:
        return {"ok": False, "mensagem": str(e)}
    return {"ok": True}
