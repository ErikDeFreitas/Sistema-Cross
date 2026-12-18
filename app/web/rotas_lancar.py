"""Lançar (Gate): envio de XML e exportação do Excel."""
from collections import Counter
from datetime import date, timedelta
from urllib.parse import quote

from fastapi import APIRouter, Depends, Request, UploadFile
from fastapi.responses import Response

from app import exportar as X
from app.erros import ErroNegocio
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


XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def tela_exportar(request, u, acao: str, de: str = "", ate: str = "", situacao: str = "AMBAS", **ctx):
    hoje = date.today()
    if ctx.pop("prefiltro", "") == "cross":
        mais_antiga = X.entrada_mais_antiga_em_cross(ctx.pop("conn"))
        if mais_antiga is None:
            ctx["erro"] = "Nenhuma embalagem em Cross no momento."
        else:
            de, ate, situacao = mais_antiga.isoformat(), hoje.isoformat(), "CROSS"
            ctx["ok"] = f"Pré-filtro: embalagens em Cross desde {mais_antiga:%d/%m/%Y} (nota mais antiga) até hoje."
    ctx.pop("conn", None)
    if not de:
        de = hoje.replace(day=1).isoformat()
    if not ate:
        proximo_mes = (hoje.replace(day=28) + timedelta(days=4)).replace(day=1)
        ate = (proximo_mes - timedelta(days=1)).isoformat()
    return render(request, "exportar.html", u, acao=acao, de=de, ate=ate, situacao=situacao,
                  situacoes=X.ROTULO_SITUACAO, **ctx)


def baixar_excel(request, u, conn, acao: str, de: str, ate: str, situacao: str):
    try:
        try:
            d1, d2 = date.fromisoformat(de), date.fromisoformat(ate)
        except ValueError:
            raise ErroNegocio("Informe as datas De e Até.")
        linhas = X.linhas(conn, d1, d2, situacao, date.today())
    except ErroNegocio as e:
        return tela_exportar(request, u, acao, de, ate, situacao, erro=str(e))
    if not linhas:
        return tela_exportar(request, u, acao, de, ate, situacao, erro="Nenhuma nota encontrada no período.")
    nome = X.nome_arquivo(d1, d2)
    return Response(X.gerar_xlsx(linhas), media_type=XLSX,
                    headers={"Content-Disposition": f"attachment; filename=\"export.xlsx\"; filename*=UTF-8''{quote(nome)}"})


@router.get("/lancar/exportar")
def exportar(request: Request, prefiltro: str = "", u=Depends(exigir("LANCAR")), conn=Depends(get_conn)):
    return tela_exportar(request, u, "/lancar/exportar/arquivo", prefiltro=prefiltro, conn=conn)


@router.get("/lancar/exportar/arquivo")
def exportar_arquivo(request: Request, de: str = "", ate: str = "", situacao: str = "AMBAS",
                     u=Depends(exigir("LANCAR")), conn=Depends(get_conn)):
    return baixar_excel(request, u, conn, "/lancar/exportar/arquivo", de, ate, situacao)
