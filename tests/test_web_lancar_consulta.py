from datetime import datetime

from app import carregamentos as C
from app.notas import cadastrar_xmls
from tests.conftest import fazer_xml_nfe, montar_chave, png_assinatura

T = datetime(2026, 11, 27, 10, 0)


def cadastrar(web, numero=1, **kw):
    chave, xml = fazer_xml_nfe(numero=numero, **kw)
    cadastrar_xmls(web.conn, web.app.state.armazem, [(f"{numero}.xml", xml)], web.ids["lancar"], T)
    return chave


def carregamento_fechado(web, *numeros):
    cid = C.abrir(web.conn, "EMBALA SUL", "João", "ABC1D23", web.ids["expedicao"], T)
    for n in numeros:
        C.bipar(web.conn, cid, cadastrar(web, n), web.ids["expedicao"], T)
    C.fechar(web.conn, cid, T)
    return cid


def test_envio_varios_xml(web):
    _, x1 = fazer_xml_nfe(numero=1)
    _, x2 = fazer_xml_nfe(numero=2)
    r = web.login("LANCAR").post("/lancar/xml", files=[("arquivos", ("1.xml", x1)), ("arquivos", ("2.xml", x2)),
                                                       ("arquivos", ("ruim.xml", b"lixo"))])
    assert r.status_code == 200
    assert "2 cadastradas" in r.text and "1 com erro" in r.text and "ruim.xml" in r.text
    assert "Arquivo não é uma NF-e válida." in r.text


def test_envio_arquivo_grande(web):
    r = web.login("LANCAR").post("/lancar/xml", files=[("arquivos", ("g.xml", b"x" * (5 * 1024 * 1024 + 1)))])
    assert "Arquivo maior que 5 MB." in r.text


def test_envio_sem_arquivo(web):
    r = web.login("LANCAR").post("/lancar/xml", files=[])
    assert r.status_code == 200 and "Selecione pelo menos um arquivo XML." in r.text


def test_carga_inicial_somente_admin(web):
    assert web.login("LANCAR").post("/admin/carga-inicial", data={"chaves": montar_chave(5)}).status_code == 403
    r = web.login("ADMIN").post("/admin/carga-inicial", data={"chaves": montar_chave(5) + "\n123"})
    assert "1 cadastradas" in r.text and "1 com erro" in r.text and "NF 5 cadastrada (sem XML)." in r.text


def test_em_cross_lista_dias(web):
    cadastrar(web, 7, nome_emit="ALFA EMB")
    r = web.login("EXPEDICAO").get("/consulta/cross")
    assert "TCM LOGISTICA" in r.text and "dias" in r.text  # a tela mostra o destinatário
    assert "TCM LOGISTICA" in web.login("EXPEDICAO").get("/consulta/cross?q=alfa emb").text  # busca ainda acha pelo emitente
    assert "TCM LOGISTICA" not in web.login("EXPEDICAO").get("/consulta/cross?q=zzz").text


def test_detalhe_nota(web):
    cadastrar(web, 8, itens=(("PECA-9", "CAIXA AZUL", 3.0, "UN"),))
    nid = web.conn.execute("SELECT id FROM notas WHERE numero=8").fetchone()[0]
    r = web.login("LANCAR").get(f"/consulta/notas/{nid}")
    assert "PECA-9" in r.text and "Em Cross" in r.text
    assert "8" in web.login("LANCAR").get("/consulta/notas?q=8").text
    assert web.login("LANCAR").get("/consulta/notas/999").status_code == 404


def test_recibo_estados(web):
    cid = carregamento_fechado(web, 1)
    c = web.login("EXPEDICAO")
    r = c.get(f"/carregamentos/{cid}/recibo")
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    C.assinar_tablet(web.conn, web.app.state.armazem, cid, png_assinatura(), T)
    assert c.get(f"/carregamentos/{cid}/recibo").content.startswith(b"%PDF")
    cid2 = carregamento_fechado(web, 2)
    C.cancelar(web.conn, cid2, "x", web.ids["expedicao"], T)
    assert c.get(f"/carregamentos/{cid2}/recibo").status_code == 404


def test_lista_e_detalhe_carregamento(web):
    cid = carregamento_fechado(web, 1, 2)
    c = web.login("LANCAR")
    assert "ABC1D23" in c.get("/consulta/carregamentos").text
    r = c.get(f"/consulta/carregamentos/{cid}")
    assert "EMBALA SUL" in r.text and "Aguardando assinatura" in r.text and "estornar" not in r.text


def test_estorno_pela_web(web):
    cid = carregamento_fechado(web, 1)
    C.assinar_tablet(web.conn, web.app.state.armazem, cid, png_assinatura(), T)
    nid = C.obter(web.conn, cid)["notas"][0]["id"]
    assert web.login("EXPEDICAO").post(f"/carregamentos/{cid}/estornar",
                                       data={"nota_id": nid, "motivo": "x"}).status_code == 403
    r = web.login("ADMIN").post(f"/carregamentos/{cid}/estornar", data={"nota_id": nid, "motivo": "Devolvida pelo cliente"})
    assert r.status_code == 200 and "Devolvida pelo cliente" in r.text


def test_criar_usuario_admin(web):
    c = web.login("ADMIN")
    r = c.post("/admin/usuarios", data={"login": "maria", "nome": "Maria", "senha": "abc12345", "perfil": "EXPEDICAO"})
    assert "Usuário maria criado." in r.text and "Maria" in r.text
    r = c.post("/admin/usuarios", data={"login": "maria", "nome": "Maria", "senha": "x", "perfil": "EXPEDICAO"})
    assert "Login já existe." in r.text
    uid = web.conn.execute("SELECT id FROM usuarios WHERE login='maria'").fetchone()[0]
    c.post(f"/admin/usuarios/{uid}/ativo", data={"ativo": "0"})
    assert web.conn.execute("SELECT ativo FROM usuarios WHERE id=?", (uid,)).fetchone()[0] == 0
    c.post(f"/admin/usuarios/{uid}/senha", data={"senha": "nova-senha"})
    c.post(f"/admin/usuarios/{uid}/ativo", data={"ativo": "1"})
    assert web.anon().post("/login", data={"login": "maria", "senha": "nova-senha"},
                           follow_redirects=False).status_code == 303


def test_admin_nao_desativa_a_si_mesmo(web):
    r = web.login("ADMIN").post(f"/admin/usuarios/{web.ids['admin']}/ativo", data={"ativo": "0"})
    assert "O Admin principal não pode ser desativado." in r.text


def test_carregamentos_filtro_data(web):
    carregamento_fechado(web, 1)
    c = web.login("LANCAR")
    assert "ABC1D23" in c.get("/consulta/carregamentos?data=2026-11-27").text
    assert "ABC1D23" not in c.get("/consulta/carregamentos?data=2026-01-01").text


def test_excluir_nota_pela_web(web):
    cadastrar(web, 1, nome_emit="ALFA EMB")
    nid = web.conn.execute("SELECT id FROM notas WHERE numero=1").fetchone()[0]
    admin = web.login("ADMIN")
    assert f"/notas/{nid}/excluir" in admin.get(f"/consulta/notas/{nid}").text
    assert f"/notas/{nid}/excluir" not in web.login("LANCAR").get(f"/consulta/notas/{nid}").text
    assert web.login("EXPEDICAO").post(f"/notas/{nid}/excluir", data={"motivo": "x"}).status_code == 403
    r = admin.post(f"/notas/{nid}/excluir", data={"motivo": "Lançada em duplicidade"})
    assert r.status_code == 200 and str(r.url).endswith("/consulta/cross") and "NF 1 excluída." in r.text
    assert "ALFA EMB" not in r.text
    r = admin.get("/admin/exclusoes")
    assert "Lançada em duplicidade" in r.text and "ALFA EMB" in r.text and "Admin" in r.text


def test_excluir_pela_web_erro_volta_para_nota(web):
    cadastrar(web, 2)
    nid = web.conn.execute("SELECT id FROM notas WHERE numero=2").fetchone()[0]
    admin = web.login("ADMIN")
    r = admin.post(f"/notas/{nid}/excluir", data={"motivo": " "})
    assert str(r.url).endswith(f"/consulta/notas/{nid}") and "Informe o motivo." in r.text
    r = admin.post("/notas/999/excluir", data={"motivo": "x"})
    assert r.status_code == 200 and "Nota não encontrada." in r.text


def test_nota_expedida_nao_mostra_excluir(web):
    cid = carregamento_fechado(web, 3)
    nid = C.obter(web.conn, cid)["notas"][0]["id"]
    assert f"/notas/{nid}/excluir" not in web.login("ADMIN").get(f"/consulta/notas/{nid}").text


def test_em_cross_mostra_destinatario_e_ordena(web):
    cadastrar(web, 5, nome_emit="EMITENTE ZETA")
    carga = montar_chave(6)
    from app.notas import carga_inicial
    carga_inicial(web.conn, carga, web.ids["admin"], T)
    c = web.login("EXPEDICAO")
    r = c.get("/consulta/cross")
    assert "Destinatário" in r.text and "TCM LOGISTICA" in r.text and "EMITENTE ZETA" not in r.text
    assert 'class="tabela ordenavel"' in r.text and "/static/ordenar.js" in r.text
    assert 'data-ordem="2026-11-27T10:00:00"' in r.text  # Entrada ordena pela data, não pelo texto dd/mm
    assert "TCM LOGISTICA" in c.get("/consulta/cross?q=tcm logistica").text
    assert c.get("/static/ordenar.js").status_code == 200
