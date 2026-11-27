"""Consultas (somente leitura) e recibo."""
import mimetypes
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response

from app import carregamentos as C
from app.notas import buscar_notas, listar_em_cross, obter_nota
from app.web.auth import exigir
from app.web.deps import get_armazem, get_conn
from app.web.render import render

router = APIRouter()
leitura = exigir("LANCAR", "EXPEDICAO")


@router.get("/consulta/cross")
def em_cross(request: Request, q: str = "", u=Depends(leitura), conn=Depends(get_conn)):
    return render(request, "em_cross.html", u, notas=listar_em_cross(conn, date.today(), q), q=q)


@router.get("/consulta/notas")
def notas(request: Request, q: str = "", u=Depends(leitura), conn=Depends(get_conn)):
    return render(request, "notas.html", u, notas=buscar_notas(conn, q), q=q)


@router.get("/consulta/notas/{nid}")
def nota(request: Request, nid: int, u=Depends(leitura), conn=Depends(get_conn)):
    n = obter_nota(conn, nid)
    if n is None:
        raise HTTPException(404)
    return render(request, "nota.html", u, n=n)


@router.get("/consulta/carregamentos")
def carregamentos(request: Request, q: str = "", status: str = "", data: str = "", u=Depends(leitura),
                  conn=Depends(get_conn)):
    try:
        dia = date.fromisoformat(data) if data else None
    except ValueError:
        dia, data = None, ""
    return render(request, "carregamentos.html", u, lista=C.listar(conn, status or None, q, dia), q=q,
                  status=status, data=data, rotulos=C.ROTULO_STATUS)


@router.get("/consulta/carregamentos/{cid}")
def carregamento(request: Request, cid: int, u=Depends(leitura), conn=Depends(get_conn)):
    c = C.obter(conn, cid)
    if c is None:
        raise HTTPException(404)
    return render(request, "carregamento.html", u, c=c)


@router.get("/carregamentos/{cid}/recibo")
def recibo(cid: int, u=Depends(leitura), conn=Depends(get_conn), armazem=Depends(get_armazem)):
    c = C.obter(conn, cid)
    if c is None or c["status"] == "CANCELADO":
        raise HTTPException(404)
    if c["status"] == "ASSINADO" and c["assinatura_tipo"] == "PAPEL":
        tipo = mimetypes.guess_type(c["anexo_path"])[0] or "application/octet-stream"
        return Response(armazem.abrir(c["anexo_path"]), media_type=tipo)
    if c["status"] == "ASSINADO":
        dados = armazem.abrir(c["recibo_path"])
    else:
        dados = C.recibo_para_imprimir(conn, cid)
    return Response(dados, media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="recibo-{cid:04d}.pdf"'})
