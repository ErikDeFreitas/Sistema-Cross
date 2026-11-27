"""Renderização com layout, menu e avisos."""
from pathlib import Path

from fastapi import Request
from fastapi.templating import Jinja2Templates

from app.usuarios import ROTULO_PERFIL
from app.web import formato

templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
formato.registrar(templates.env)


def avisar(request: Request, texto: str, tipo: str = "ok") -> None:
    avisos = request.session.get("avisos", [])
    avisos.append({"tipo": tipo, "texto": texto})
    request.session["avisos"] = avisos


def render(request: Request, nome: str, usuario=None, status_code: int = 200, **ctx):
    from app.web.auth import menu_para

    avisos = request.session.pop("avisos", []) if "session" in request.scope else []
    ctx.update(
        usuario=usuario,
        rotulo_perfil=ROTULO_PERFIL.get(usuario["perfil"]) if usuario else "",
        menu=menu_para(usuario["perfil"]) if usuario else [],
        avisos=avisos,
        caminho=request.url.path,
    )
    return templates.TemplateResponse(request, nome, ctx, status_code=status_code)
