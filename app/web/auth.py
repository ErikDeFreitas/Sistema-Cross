"""Sessão, login e checagem de perfil."""
from fastapi import Depends, Request

from app.usuarios import obter_usuario
from app.web.deps import get_conn


class Redirecionar(Exception):
    def __init__(self, para: str):
        self.para = para


class SemPermissao(Exception):
    pass


# (rótulo, href, perfis além do ADMIN). Tupla vazia = só ADMIN.
MENU = [
    ("Lançar", "/lancar", ("LANCAR",)),
    ("Expedição", "/expedicao", ("EXPEDICAO",)),
    ("Tablet", "/tablet", ()),
    ("Consultas", "/consulta/cross", ("LANCAR", "EXPEDICAO")),
    ("Admin", "/admin/usuarios", ()),
]

INICIO = {"LANCAR": "/lancar", "EXPEDICAO": "/expedicao", "TABLET": "/tablet", "ADMIN": "/expedicao"}
MINHA_SENHA = "/minha-senha"


def destino_apos_login(u) -> str:
    return MINHA_SENHA if u["trocar_senha"] else INICIO[u["perfil"]]


def menu_para(perfil: str) -> list[tuple[str, str]]:
    if perfil == "TABLET":
        return []
    return [(r, h) for r, h, ps in MENU if perfil == "ADMIN" or perfil in ps]


def usuario_atual(request: Request, conn=Depends(get_conn)):
    uid = request.session.get("uid")
    u = obter_usuario(conn, uid) if uid else None
    if u is None:
        request.session.clear()
        raise Redirecionar("/login")
    if u["trocar_senha"] and request.url.path != MINHA_SENHA:
        raise Redirecionar(MINHA_SENHA)
    return u


def exigir(*perfis: str):
    def dep(u=Depends(usuario_atual)):
        if u["perfil"] != "ADMIN" and u["perfil"] not in perfis:
            raise SemPermissao()
        return u

    return dep
