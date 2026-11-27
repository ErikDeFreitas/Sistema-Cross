"""Lançar (Gate): envio de XML."""
from collections import Counter

from fastapi import APIRouter, Depends, Request, UploadFile

from app.notas import ResultadoArquivo, cadastrar_xmls
from app.web.auth import exigir
from app.web.deps import get_armazem, get_conn
from app.web.render import render

router = APIRouter()
LIMITE = 5 * 1024 * 1024


def resumo(resultados: list[ResultadoArquivo]) -> dict:
    c = Counter(r.situacao for r in resultados)
    return {"cadastrada": c["cadastrada"], "duplicada": c["duplicada"],
            "completada": c["completada"], "erro": c["erro"]}


@router.get("/lancar")
def pagina(request: Request, u=Depends(exigir("LANCAR"))):
    return render(request, "lancar.html", u)


@router.post("/lancar/xml")
async def enviar(request: Request, u=Depends(exigir("LANCAR")), conn=Depends(get_conn),
                 armazem=Depends(get_armazem)):
    form = await request.form()
    arquivos: list[UploadFile] = [a for a in form.getlist("arquivos") if hasattr(a, "read") and a.filename]
    if not arquivos:
        return render(request, "lancar.html", u, erro="Selecione pelo menos um arquivo XML.")
    validos, grandes = [], []
    for a in arquivos:
        conteudo = await a.read(LIMITE + 1)
        if len(conteudo) > LIMITE:
            grandes.append(ResultadoArquivo(a.filename, "erro", "Arquivo maior que 5 MB."))
        else:
            validos.append((a.filename, conteudo))
    resultados = cadastrar_xmls(conn, armazem, validos, u["id"]) + grandes
    return render(request, "lancar.html", u, resultados=resultados, resumo=resumo(resultados))
