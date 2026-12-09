"""Admin: carga inicial, usuários, estorno, exclusão de nota e atualização do sistema."""
from datetime import datetime

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from app import atualizacao as A
from app import carregamentos as C
from app import usuarios as U
from app.erros import ErroNegocio
from app.notas import carga_inicial, excluir_nota, listar_exclusoes
from app.web.auth import exigir
from app.web.deps import get_conn
from app.web.render import avisar, render
from app.web.rotas_lancar import resumo
from app.versao import VERSAO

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
        U.criar_usuario(conn, login, nome, senha, perfil, provisoria=True)
    except ErroNegocio as e:
        return _tela_usuarios(request, u, conn, erro=str(e), form={"login": login, "nome": nome, "perfil": perfil})
    aviso = "" if perfil == "TABLET" else " No primeiro acesso ele define uma senha nova."
    return _tela_usuarios(request, u, conn, ok=f"Usuário {login.strip()} criado.{aviso}")


@router.post("/admin/usuarios/{uid}/ativo")
def ativo(request: Request, uid: int, ativo: str = Form("1"), u=Depends(so_admin), conn=Depends(get_conn)):
    if uid == u["id"] and ativo == "0":
        return _tela_usuarios(request, u, conn, erro="Você não pode desativar o próprio usuário.")
    U.definir_ativo(conn, uid, ativo == "1")
    return _tela_usuarios(request, u, conn, ok="Usuário atualizado.")


@router.post("/admin/usuarios/{uid}/senha")
def senha(request: Request, uid: int, senha: str = Form(""), u=Depends(so_admin), conn=Depends(get_conn)):
    try:
        U.alterar_senha(conn, uid, senha, provisoria=uid != u["id"])
    except ErroNegocio as e:
        return _tela_usuarios(request, u, conn, erro=str(e))
    msg = "Senha alterada." if uid == u["id"] else "Senha alterada. No próximo acesso o usuário define uma senha nova."
    return _tela_usuarios(request, u, conn, ok=msg)


@router.post("/carregamentos/{cid}/estornar")
def estornar(request: Request, cid: int, nota_id: int = Form(...), motivo: str = Form(""),
             u=Depends(so_admin), conn=Depends(get_conn)):
    try:
        C.estornar(conn, cid, nota_id, motivo, u["id"])
        avisar(request, "Estorno registrado. A nota voltou para Em Cross.")
    except ErroNegocio as e:
        avisar(request, str(e), "erro")
    return RedirectResponse(f"/consulta/carregamentos/{cid}", status_code=303)


@router.post("/notas/{nid}/excluir")
def excluir(request: Request, nid: int, motivo: str = Form(""), u=Depends(so_admin), conn=Depends(get_conn)):
    try:
        n = excluir_nota(conn, nid, motivo, u["id"])
    except ErroNegocio as e:
        avisar(request, str(e), "erro")
        existe = conn.execute("SELECT 1 FROM notas WHERE id=?", (nid,)).fetchone()
        return RedirectResponse(f"/consulta/notas/{nid}" if existe else "/consulta/cross", status_code=303)
    avisar(request, f"NF {n['numero']} excluída.")
    return RedirectResponse("/consulta/cross", status_code=303)


@router.get("/admin/exclusoes")
def exclusoes(request: Request, u=Depends(so_admin), conn=Depends(get_conn)):
    return render(request, "exclusoes.html", u, lista=listar_exclusoes(conn))


SO_NO_EXE = "A atualização automática só funciona no SistemaCross.exe instalado na máquina do sistema."


def _ultima(atualizador):
    if atualizador is None:
        return None
    with atualizador.cliente() as cliente:
        return A.buscar_ultima(cliente)


@router.get("/admin/atualizacao")
def atualizacao(request: Request, u=Depends(so_admin)):
    atualizador = request.app.state.atualizador
    ultima = _ultima(atualizador)
    return render(request, "atualizacao.html", u, versao=VERSAO, ultima=ultima, no_exe=atualizador is not None,
                  tem_nova=bool(ultima and A.e_mais_nova(ultima.versao, VERSAO)), so_no_exe=SO_NO_EXE)


@router.post("/admin/atualizacao")
def atualizar(request: Request, u=Depends(so_admin)):
    atualizador = request.app.state.atualizador
    if atualizador is None:
        avisar(request, SO_NO_EXE, "erro")
        return RedirectResponse("/admin/atualizacao", status_code=303)
    cfg = request.app.state.config
    try:
        with atualizador.cliente() as cliente:
            ultima = A.buscar_ultima(cliente)
            if not ultima or not A.e_mais_nova(ultima.versao, VERSAO):
                avisar(request, "O sistema já está na versão mais recente.")
                return RedirectResponse("/admin/atualizacao", status_code=303)
            A.copiar_banco(cfg.db_path, cfg.data_dir / "antes-da-atualizacao", datetime.now())
            A.baixar(cliente, ultima, atualizador.exe.with_name(A.NOME_NOVO))
    except ErroNegocio as e:
        avisar(request, e.mensagem, "erro")
        return RedirectResponse("/admin/atualizacao", status_code=303)
    atualizador.sair()
    return render(request, "atualizando.html", u, nova=ultima.versao)
