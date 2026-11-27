import pytest


def test_sem_login_redireciona(web):
    c = web.anon()
    for rota in ("/", "/lancar", "/expedicao", "/tablet", "/consulta/cross"):
        r = c.get(rota, follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"] == "/login", rota


def test_login_errado(web):
    r = web.anon().post("/login", data={"login": "lancar", "senha": "errada"})
    assert "Usuário ou senha inválidos." in r.text


@pytest.mark.parametrize("perfil,destino", [("LANCAR", "/lancar"), ("EXPEDICAO", "/expedicao"),
                                            ("TABLET", "/tablet"), ("ADMIN", "/expedicao")])
def test_login_redireciona_por_perfil(web, perfil, destino):
    r = web.login(perfil).get("/", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == destino


def test_tablet_nao_acessa_lancar(web):
    c = web.login("TABLET")
    assert c.get("/lancar").status_code == 403
    assert c.get("/consulta/cross").status_code == 403


def test_lancar_nao_acessa_expedicao(web):
    c = web.login("LANCAR")
    assert c.get("/expedicao").status_code == 403
    r = c.post("/expedicao/carregamentos", data={"fornecedor": "F", "motorista": "M", "placa": "P"},
               follow_redirects=False)
    assert r.status_code == 403
    assert c.get("/admin/usuarios").status_code == 403


def test_expedicao_nao_acessa_lancar(web):
    c = web.login("EXPEDICAO")
    assert c.get("/lancar").status_code == 403
    assert c.post("/lancar/xml", files=[("arquivos", ("a.xml", b"x"))]).status_code == 403


def test_menu_por_perfil(web):
    lancar = web.login("LANCAR").get("/lancar").text
    exped = web.login("EXPEDICAO").get("/expedicao").text
    admin = web.login("ADMIN").get("/expedicao").text
    assert 'href="/lancar"' in lancar and 'href="/expedicao"' not in lancar and 'href="/admin/usuarios"' not in lancar
    assert 'href="/expedicao"' in exped and 'href="/lancar"' not in exped
    assert all(h in admin for h in ('href="/lancar"', 'href="/expedicao"', 'href="/tablet"', 'href="/admin/usuarios"'))


def test_admin_acessa_tudo(web):
    c = web.login("ADMIN")
    for rota in ("/lancar", "/expedicao", "/tablet", "/admin/usuarios", "/admin/carga-inicial", "/consulta/cross"):
        assert c.get(rota).status_code == 200, rota


def test_sair(web):
    c = web.login("LANCAR")
    c.post("/sair")
    assert c.get("/lancar", follow_redirects=False).status_code == 303


def test_usuario_desativado_perde_sessao(web):
    from app.usuarios import definir_ativo

    c = web.login("LANCAR")
    definir_ativo(web.conn, web.ids["lancar"], False)
    assert c.get("/lancar", follow_redirects=False).status_code == 303
