"""Admin: carga inicial, usuários, estorno, exclusão de nota e atualização do sistema."""
from datetime import date, datetime, timedelta
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse, Response

from app import atualizacao as A
from app import carregamentos as C
from app import exportar as X
from app import fornecedores as F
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
    perfis = U.PERFIS if u["principal"] else tuple(p for p in U.PERFIS if p != "ADMIN")
    return render(request, "usuarios.html", u, lista=U.listar_usuarios(conn), perfis=perfis,
                  rotulos=U.ROTULO_PERFIL, pode_gerenciar=U.pode_gerenciar, **ctx)


@router.get("/admin/usuarios")
def usuarios(request: Request, u=Depends(so_admin), conn=Depends(get_conn)):
    return _tela_usuarios(request, u, conn)


@router.post("/admin/usuarios")
def criar(request: Request, login: str = Form(""), nome: str = Form(""), senha: str = Form(""),
          perfil: str = Form(""), u=Depends(so_admin), conn=Depends(get_conn)):
    try:
        U.criar_usuario(conn, login, nome, senha, perfil, provisoria=True, por=u)
    except ErroNegocio as e:
        return _tela_usuarios(request, u, conn, erro=str(e), form={"login": login, "nome": nome, "perfil": perfil})
    aviso = "" if perfil == "TABLET" else " No primeiro acesso ele define uma senha nova."
    return _tela_usuarios(request, u, conn, ok=f"Usuário {login.strip()} criado.{aviso}")


@router.post("/admin/usuarios/{uid}/ativo")
def ativo(request: Request, uid: int, ativo: str = Form("1"), u=Depends(so_admin), conn=Depends(get_conn)):
    try:
        U.definir_ativo(conn, uid, ativo == "1", por=u)
    except ErroNegocio as e:
        return _tela_usuarios(request, u, conn, erro=str(e))
    return _tela_usuarios(request, u, conn, ok="Usuário atualizado.")


@router.post("/admin/usuarios/{uid}/senha")
def senha(request: Request, uid: int, senha: str = Form(""), u=Depends(so_admin), conn=Depends(get_conn)):
    try:
        U.alterar_senha(conn, uid, senha, provisoria=uid != u["id"], por=u)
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


def _tela_fornecedores(request, u, conn, q: str = "", **ctx):
    return render(request, "fornecedores.html", u, lista=F.listar(conn, q), q=q, **ctx)


@router.get("/admin/fornecedores")
def fornecedores(request: Request, q: str = "", u=Depends(so_admin), conn=Depends(get_conn)):
    return _tela_fornecedores(request, u, conn, q)


@router.post("/admin/fornecedores")
def cadastrar_fornecedores(request: Request, nome: str = Form(""), varios: str = Form(""),
                           u=Depends(so_admin), conn=Depends(get_conn)):
    if varios.strip():
        return _tela_fornecedores(request, u, conn, resultados=F.cadastrar_varios(conn, varios, u["id"]))
    try:
        F.cadastrar(conn, nome, u["id"])
    except ErroNegocio as e:
        return _tela_fornecedores(request, u, conn, erro=str(e))
    return _tela_fornecedores(request, u, conn, ok=f"Fornecedor {' '.join(nome.split())} cadastrado.")


@router.post("/admin/fornecedores/{fid}/nome")
def renomear_fornecedor(request: Request, fid: int, nome: str = Form(""), u=Depends(so_admin),
                        conn=Depends(get_conn)):
    try:
        F.renomear(conn, fid, nome)
    except ErroNegocio as e:
        return _tela_fornecedores(request, u, conn, erro=str(e))
    return _tela_fornecedores(request, u, conn, ok="Nome corrigido. Vale para os carregamentos novos.")


@router.post("/admin/fornecedores/{fid}/ativo")
def ativo_fornecedor(request: Request, fid: int, ativo: str = Form("1"), u=Depends(so_admin),
                     conn=Depends(get_conn)):
    F.definir_ativo(conn, fid, ativo == "1")
    return _tela_fornecedores(request, u, conn, ok="Fornecedor atualizado.")


XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _tela_exportar(request, u, de: str = "", ate: str = "", situacao: str = "AMBAS", **ctx):
    hoje = date.today()
    if not de:
        de = hoje.replace(day=1).isoformat()
    if not ate:
        proximo_mes = (hoje.replace(day=28) + timedelta(days=4)).replace(day=1)
        ate = (proximo_mes - timedelta(days=1)).isoformat()
    return render(request, "exportar.html", u, de=de, ate=ate, situacao=situacao,
                  situacoes=X.ROTULO_SITUACAO, **ctx)


@router.get("/admin/exportar")
def exportar(request: Request, u=Depends(so_admin)):
    return _tela_exportar(request, u)


@router.get("/admin/exportar/arquivo")
def exportar_arquivo(request: Request, de: str = "", ate: str = "", situacao: str = "AMBAS",
                     u=Depends(so_admin), conn=Depends(get_conn)):
    try:
        try:
            d1, d2 = date.fromisoformat(de), date.fromisoformat(ate)
        except ValueError:
            raise ErroNegocio("Informe as datas De e Até.")
        linhas = X.linhas(conn, d1, d2, situacao, date.today())
    except ErroNegocio as e:
        return _tela_exportar(request, u, de, ate, situacao, erro=str(e))
    if not linhas:
        return _tela_exportar(request, u, de, ate, situacao, erro="Nenhuma nota encontrada no período.")
    nome = X.nome_arquivo(d1, d2)
    return Response(X.gerar_xlsx(linhas), media_type=XLSX,
                    headers={"Content-Disposition": f"attachment; filename=\"export.xlsx\"; filename*=UTF-8''{quote(nome)}"})
