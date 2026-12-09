"""Aplicação web."""
from pathlib import Path

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.armazem import Armazem
from app.atualizacao import Atualizador
from app.config import Config
from app.db import conectar, criar_schema
from app.erros import ErroNegocio
from app.usuarios import autenticar, trocar_propria_senha
from app.versao import VERSAO
from app.web.auth import INICIO, MINHA_SENHA, Redirecionar, SemPermissao, destino_apos_login, usuario_atual
from app.web.deps import get_conn
from app.web.render import avisar, render

STATIC = Path(__file__).parent / "static"


def create_app(config: Config, atualizador: Atualizador | None = None) -> FastAPI:
    config.data_dir.mkdir(parents=True, exist_ok=True)
    config.arquivos_dir.mkdir(parents=True, exist_ok=True)
    c = conectar(config.db_path)
    criar_schema(c)
    c.close()

    app = FastAPI(title="Controle de Notas do Cross", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.config = config
    app.state.armazem = Armazem(config.arquivos_dir)
    app.state.atualizador = atualizador
    app.add_middleware(SessionMiddleware, secret_key=config.secret_key, same_site="lax",
                       max_age=12 * 3600, session_cookie="cross_sessao")
    app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")

    @app.exception_handler(Redirecionar)
    async def _redir(request: Request, exc: Redirecionar):
        return RedirectResponse(exc.para, status_code=303)

    @app.exception_handler(SemPermissao)
    async def _sem_permissao(request: Request, exc: SemPermissao):
        return render(request, "sem_permissao.html", None, status_code=403)

    @app.get("/saude")
    def saude():
        return {"versao": VERSAO}

    @app.get("/login")
    def login_form(request: Request):
        return render(request, "login.html")

    @app.post("/login")
    def login(request: Request, login: str = Form(""), senha: str = Form(""), conn=Depends(get_conn)):
        u = autenticar(conn, login, senha)
        if u is None:
            return render(request, "login.html", erro="Usuário ou senha inválidos.", login=login)
        request.session.clear()
        request.session["uid"] = u["id"]
        return RedirectResponse(destino_apos_login(u), status_code=303)

    @app.get(MINHA_SENHA)
    def minha_senha_form(request: Request, u=Depends(usuario_atual)):
        return render(request, "minha_senha.html", u)

    @app.post(MINHA_SENHA)
    def minha_senha(request: Request, atual: str = Form(""), nova: str = Form(""), repetir: str = Form(""),
                    u=Depends(usuario_atual), conn=Depends(get_conn)):
        try:
            trocar_propria_senha(conn, u["id"], atual, nova, repetir)
        except ErroNegocio as e:
            return render(request, "minha_senha.html", u, erro=str(e))
        avisar(request, "Senha alterada.")
        return RedirectResponse(INICIO[u["perfil"]], status_code=303)

    @app.post("/sair")
    def sair(request: Request):
        request.session.clear()
        return RedirectResponse("/login", status_code=303)

    @app.get("/")
    def inicio(u=Depends(usuario_atual)):
        return RedirectResponse(INICIO[u["perfil"]], status_code=303)

    from app.web import rotas_admin, rotas_consulta, rotas_expedicao, rotas_lancar, rotas_tablet

    for m in (rotas_lancar, rotas_admin, rotas_expedicao, rotas_tablet, rotas_consulta):
        app.include_router(m.router)
    return app


def app_factory() -> FastAPI:
    return create_app(Config.do_ambiente())
