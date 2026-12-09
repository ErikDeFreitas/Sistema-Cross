"""Troca de senha: obrigatória no primeiro acesso (menos Tablet) e "Trocar minha senha"."""
import pytest

from app.db import conectar, criar_schema
from app.erros import ErroNegocio
from app.usuarios import alterar_senha, autenticar, criar_usuario, trocar_propria_senha
from tests.conftest import SENHA_TESTE


def _pendente(conn, uid):
    return conn.execute("SELECT trocar_senha FROM usuarios WHERE id=?", (uid,)).fetchone()[0] == 1


# --- regra (app.usuarios) ---

def test_senha_provisoria_marca_troca_menos_no_tablet(conn):
    ana = criar_usuario(conn, "ana", "Ana", "provisoria", "LANCAR", provisoria=True)
    tab = criar_usuario(conn, "tab", "Tablet", "provisoria", "TABLET", provisoria=True)
    adm = criar_usuario(conn, "adm", "Adm", "s3nha", "ADMIN")
    assert _pendente(conn, ana) and not _pendente(conn, tab) and not _pendente(conn, adm)


def test_redefinir_pelo_admin_marca_troca_menos_no_tablet(conn):
    ana = criar_usuario(conn, "ana", "Ana", "s3nha", "LANCAR")
    tab = criar_usuario(conn, "tab", "Tablet", "s3nha", "TABLET")
    alterar_senha(conn, ana, "nova123", provisoria=True)
    alterar_senha(conn, tab, "nova123", provisoria=True)
    assert _pendente(conn, ana) and not _pendente(conn, tab)


def test_trocar_propria_senha_limpa_pendencia(conn):
    uid = criar_usuario(conn, "ana", "Ana", "provisoria", "LANCAR", provisoria=True)
    trocar_propria_senha(conn, uid, "provisoria", "minha-nova", "minha-nova")
    assert autenticar(conn, "ana", "minha-nova") is not None
    assert autenticar(conn, "ana", "provisoria") is None
    assert not _pendente(conn, uid)


@pytest.mark.parametrize("atual,nova,repetir,msg", [
    ("errada", "minha-nova", "minha-nova", "Senha atual incorreta."),
    ("provisoria", "minha-nova", "outra-coisa", "As senhas novas não conferem."),
    ("provisoria", "12345", "12345", "pelo menos 6"),
    ("provisoria", "provisoria", "provisoria", "diferente da atual"),
])
def test_trocar_propria_senha_recusa(conn, atual, nova, repetir, msg):
    uid = criar_usuario(conn, "ana", "Ana", "provisoria", "LANCAR", provisoria=True)
    with pytest.raises(ErroNegocio, match=msg):
        trocar_propria_senha(conn, uid, atual, nova, repetir)
    assert _pendente(conn, uid) and autenticar(conn, "ana", "provisoria") is not None


def test_banco_antigo_ganha_a_coluna(tmp_path):
    db = tmp_path / "antigo.sqlite3"
    c = conectar(db)
    c.execute("CREATE TABLE usuarios (id INTEGER PRIMARY KEY, login TEXT UNIQUE NOT NULL, nome TEXT NOT NULL, "
              "senha_hash TEXT NOT NULL, perfil TEXT NOT NULL, ativo INTEGER NOT NULL DEFAULT 1)")
    c.execute("INSERT INTO usuarios (login, nome, senha_hash, perfil) VALUES ('adm','Adm','x','ADMIN')")
    c.commit()
    criar_schema(c)
    assert c.execute("SELECT trocar_senha FROM usuarios").fetchone()[0] == 0
    c.close()


# --- telas ---

def _admin_cria(web, login, perfil, senha="provisoria"):
    web.login("ADMIN").post("/admin/usuarios", data={"login": login, "nome": login.title(),
                                                       "senha": senha, "perfil": perfil})


def _entrar(web, login, senha="provisoria"):
    from fastapi.testclient import TestClient

    c = TestClient(web.app)
    r = c.post("/login", data={"login": login, "senha": senha}, follow_redirects=False)
    return c, r


def test_usuario_criado_pelo_admin_vai_para_troca_e_fica_preso_nela(web):
    _admin_cria(web, "joao", "EXPEDICAO")
    c, r = _entrar(web, "joao")
    assert r.headers["location"] == "/minha-senha"
    r = c.get("/expedicao", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/minha-senha"
    assert "Defina uma senha nova" in c.get("/minha-senha").text


def test_depois_de_trocar_entra_normalmente(web):
    _admin_cria(web, "joao", "EXPEDICAO")
    c, _ = _entrar(web, "joao")
    r = c.post("/minha-senha", data={"atual": "provisoria", "nova": "senha-do-joao", "repetir": "senha-do-joao"},
               follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/expedicao"
    assert c.get("/expedicao").status_code == 200
    _, r = _entrar(web, "joao", "senha-do-joao")
    assert r.headers["location"] == "/expedicao"


def test_erro_na_troca_aparece_na_tela(web):
    _admin_cria(web, "joao", "EXPEDICAO")
    c, _ = _entrar(web, "joao")
    r = c.post("/minha-senha", data={"atual": "errada", "nova": "senha-do-joao", "repetir": "senha-do-joao"})
    assert r.status_code == 200 and "Senha atual incorreta." in r.text


def test_tablet_criado_pelo_admin_nao_e_obrigado_a_trocar(web):
    _admin_cria(web, "tablet2", "TABLET")
    _, r = _entrar(web, "tablet2")
    assert r.headers["location"] == "/tablet"


def test_admin_redefine_senha_de_outro_e_ele_troca_no_proximo_login(web):
    adm = web.login("ADMIN")
    adm.post(f"/admin/usuarios/{web.ids['lancar']}/senha", data={"senha": "provisoria"})
    _, r = _entrar(web, "lancar")
    assert r.headers["location"] == "/minha-senha"
    assert "Troca pendente" in adm.get("/admin/usuarios").text


def test_admin_principal_troca_a_propria_senha_so_em_minha_senha(web):
    adm = web.login("ADMIN")
    r = adm.post(f"/admin/usuarios/{web.ids['admin']}/senha", data={"senha": "nova-do-admin"})
    assert "A senha do Admin principal só é trocada por ele, em Trocar minha senha." in r.text
    _, r = _entrar(web, "admin", SENHA_TESTE)
    assert r.headers["location"] == "/expedicao"


def test_qualquer_perfil_menos_tablet_ve_trocar_minha_senha(web):
    assert 'href="/minha-senha"' in web.login("LANCAR").get("/lancar").text
    assert 'href="/minha-senha"' not in web.login("TABLET").get("/tablet").text
    c = web.login("LANCAR")
    r = c.post("/minha-senha", data={"atual": SENHA_TESTE, "nova": "outra-senha", "repetir": "outra-senha"},
               follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/lancar"


def test_minha_senha_exige_login(web):
    r = web.anon().get("/minha-senha", follow_redirects=False)
    assert r.headers["location"] == "/login"
