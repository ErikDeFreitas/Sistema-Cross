"""Admin: carga inicial, usuários e estorno."""
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from app import carregamentos as C
from app import usuarios as U
from app.erros import ErroNegocio
from app.notas import carga_inicial
from app.web.auth import exigir
from app.web.deps import get_conn
from app.web.render import avisar, render
from app.web.rotas_lancar import resumo

router = APIRouter()
so_admin = exigir()


@router.get("/admin/carga-inicial")
def carga_form(request: Request, u=Depends(so_admin)):
    return render(request, "carga_inicial.html", u)


@router.post("/admin/carga-inicial")
def carga(request: Request, chaves: str = Form(""), u=Depends(so_admin), conn=Depends(get_conn)):
    resultados = carga_inicial(conn, chaves, u["id"])
    if not resultados:
        return render(request, "carga_inicial.html", u, erro="Cole ou bipe pelo menos uma chave.")
    return render(request, "carga_inicial.html", u, resultados=resultados, resumo=resumo(resultados))


def _tela_usuarios(request, u, conn, **ctx):
    return render(request, "usuarios.html", u, lista=U.listar_usuarios(conn), perfis=U.PERFIS,
                  rotulos=U.ROTULO_PERFIL, **ctx)


@router.get("/admin/usuarios")
def usuarios(request: Request, u=Depends(so_admin), conn=Depends(get_conn)):
    return _tela_usuarios(request, u, conn)


@router.post("/admin/usuarios")
def criar(request: Request, login: str = Form(""), nome: str = Form(""), senha: str = Form(""),
          perfil: str = Form(""), u=Depends(so_admin), conn=Depends(get_conn)):
    try:
        U.criar_usuario(conn, login, nome, senha, perfil)
    except ErroNegocio as e:
        return _tela_usuarios(request, u, conn, erro=str(e), form={"login": login, "nome": nome, "perfil": perfil})
    return _tela_usuarios(request, u, conn, ok=f"Usuário {login.strip()} criado.")


@router.post("/admin/usuarios/{uid}/ativo")
def ativo(request: Request, uid: int, ativo: str = Form("1"), u=Depends(so_admin), conn=Depends(get_conn)):
    if uid == u["id"] and ativo == "0":
        return _tela_usuarios(request, u, conn, erro="Você não pode desativar o próprio usuário.")
    U.definir_ativo(conn, uid, ativo == "1")
    return _tela_usuarios(request, u, conn, ok="Usuário atualizado.")


@router.post("/admin/usuarios/{uid}/senha")
def senha(request: Request, uid: int, senha: str = Form(""), u=Depends(so_admin), conn=Depends(get_conn)):
    try:
        U.alterar_senha(conn, uid, senha)
    except ErroNegocio as e:
        return _tela_usuarios(request, u, conn, erro=str(e))
    return _tela_usuarios(request, u, conn, ok="Senha alterada.")


@router.post("/carregamentos/{cid}/estornar")
def estornar(request: Request, cid: int, nota_id: int = Form(...), motivo: str = Form(""),
             u=Depends(so_admin), conn=Depends(get_conn)):
    try:
        C.estornar(conn, cid, nota_id, motivo, u["id"])
        avisar(request, "Estorno registrado. A nota voltou para Em Cross.")
    except ErroNegocio as e:
        avisar(request, str(e), "erro")
    return RedirectResponse(f"/consulta/carregamentos/{cid}", status_code=303)
