"""Ciclo de vida do carregamento, assinatura e estorno."""
import re
import sqlite3
from datetime import datetime

from app import fornecedores as F
from app.chave import normalizar_chave, validar_chave
from app.erros import ErroNegocio
from app.relogio import agora_iso, de_iso

ROTULO_STATUS = {
    "ABERTO": "Aberto",
    "AGUARDANDO_ASSINATURA": "Aguardando assinatura",
    "ASSINADO": "Assinado",
    "CANCELADO": "Cancelado",
}


def _carregamento(conn, cid: int) -> sqlite3.Row:
    c = conn.execute("SELECT * FROM carregamentos WHERE id=?", (cid,)).fetchone()
    if c is None:
        raise ErroNegocio("Carregamento não encontrado.")
    return c


def _exigir_status(c, *status: str, mensagem: str) -> None:
    if c["status"] not in status:
        raise ErroNegocio(mensagem)


def _liberar_nota(conn, nota_id: int) -> None:
    conn.execute(
        "UPDATE notas SET status='EM_CROSS', carregamento_id=NULL, bipada_em=NULL, bipada_por=NULL WHERE id=?",
        (nota_id,),
    )


def abrir(conn, fornecedor: str, motorista: str, placa: str, usuario_id: int, agora: datetime | None = None) -> int:
    fornecedor, motorista = (fornecedor or "").strip(), (motorista or "").strip()
    placa = re.sub(r"[\s-]", "", (placa or "")).upper()
    if not fornecedor or not motorista or not placa:
        raise ErroNegocio("Preencha fornecedor, motorista e placa.")
    cadastro = F.por_chave(conn, fornecedor)
    if cadastro is None or not cadastro["ativo"]:
        raise ErroNegocio("Fornecedor não cadastrado. Escolha um da lista ou cadastre um novo.")
    with conn:
        cur = conn.execute(
            "INSERT INTO carregamentos (fornecedor, fornecedor_id, motorista, placa, status, aberto_em, aberto_por)"
            " VALUES (?,?,?,?,'ABERTO',?,?)",
            (cadastro["nome"], cadastro["id"], motorista, placa, agora_iso(agora), usuario_id),
        )
    return cur.lastrowid


def _ja_expedida(n) -> ErroNegocio:
    quando = de_iso(n["bipada_em"])
    em = f" em {quando:%d/%m %H:%M}" if quando else ""
    return ErroNegocio(f"NF {n['numero']} já expedida no carregamento {n['carregamento_id']:04d}{em}.")


def bipar(conn, carregamento_id: int, texto_chave: str, usuario_id: int, agora: datetime | None = None) -> dict:
    c = _carregamento(conn, carregamento_id)
    _exigir_status(c, "ABERTO", mensagem="Carregamento não está aberto.")
    chave = normalizar_chave(texto_chave)
    validar_chave(chave)
    n = conn.execute("SELECT * FROM notas WHERE chave=?", (chave,)).fetchone()
    if n is None:
        raise ErroNegocio("Nota não cadastrada no Cross.")
    if n["carregamento_id"] == carregamento_id:
        raise ErroNegocio(f"NF {n['numero']} já está neste carregamento.")
    if n["status"] == "EXPEDIDO":
        raise _ja_expedida(n)
    quando = agora_iso(agora)
    with conn:
        cur = conn.execute(
            "UPDATE notas SET status='EXPEDIDO', carregamento_id=?, bipada_em=?, bipada_por=?"
            " WHERE id=? AND status='EM_CROSS' AND EXISTS (SELECT 1 FROM carregamentos WHERE id=? AND status='ABERTO')",
            (carregamento_id, quando, usuario_id, n["id"], carregamento_id),
        )
    if cur.rowcount == 0:
        atual = conn.execute("SELECT * FROM notas WHERE id=?", (n["id"],)).fetchone()
        if atual["status"] == "EXPEDIDO":
            raise _ja_expedida(atual)
        raise ErroNegocio("Carregamento não está aberto.")
    return {"id": n["id"], "numero": n["numero"], "emit_nome": n["emit_nome"], "emit_cnpj": n["emit_cnpj"],
            "chave": chave, "bipada_em": quando}


def remover_nota(conn, carregamento_id: int, nota_id: int) -> None:
    c = _carregamento(conn, carregamento_id)
    _exigir_status(c, "ABERTO", mensagem="Carregamento não está aberto.")
    with conn:
        cur = conn.execute(
            "UPDATE notas SET status='EM_CROSS', carregamento_id=NULL, bipada_em=NULL, bipada_por=NULL"
            " WHERE id=? AND carregamento_id=? AND EXISTS (SELECT 1 FROM carregamentos WHERE id=? AND status='ABERTO')",
            (nota_id, carregamento_id, carregamento_id),
        )
    if cur.rowcount == 0:
        if _carregamento(conn, carregamento_id)["status"] != "ABERTO":
            raise ErroNegocio("Carregamento não está aberto.")
        raise ErroNegocio("Nota não está neste carregamento.")


def fechar(conn, carregamento_id: int, agora: datetime | None = None) -> None:
    c = _carregamento(conn, carregamento_id)
    _exigir_status(c, "ABERTO", mensagem="Carregamento não está aberto.")
    with conn:
        cur = conn.execute(
            "UPDATE carregamentos SET status='AGUARDANDO_ASSINATURA', fechado_em=?, versao=versao+1"
            " WHERE id=? AND status='ABERTO' AND EXISTS (SELECT 1 FROM notas WHERE carregamento_id=?)",
            (agora_iso(agora), carregamento_id, carregamento_id),
        )
    if cur.rowcount == 0:
        if _carregamento(conn, carregamento_id)["status"] != "ABERTO":
            raise ErroNegocio("Carregamento não está aberto.")
        raise ErroNegocio("Bipe pelo menos uma nota antes de fechar.")


def reabrir(conn, carregamento_id: int) -> None:
    c = _carregamento(conn, carregamento_id)
    _exigir_status(c, "AGUARDANDO_ASSINATURA",
                   mensagem="Só é possível reabrir um carregamento aguardando assinatura.")
    with conn:
        cur = conn.execute("UPDATE carregamentos SET status='ABERTO', fechado_em=NULL"
                           " WHERE id=? AND status='AGUARDANDO_ASSINATURA'", (carregamento_id,))
    if cur.rowcount == 0:
        raise ErroNegocio("Só é possível reabrir um carregamento aguardando assinatura.")


def cancelar(conn, carregamento_id: int, motivo: str, usuario_id: int, agora: datetime | None = None) -> None:
    c = _carregamento(conn, carregamento_id)
    _exigir_status(c, "ABERTO", "AGUARDANDO_ASSINATURA", mensagem="Este carregamento não pode ser cancelado.")
    motivo = (motivo or "").strip()
    if not motivo:
        raise ErroNegocio("Informe o motivo.")
    with conn:
        cur = conn.execute(
            "UPDATE carregamentos SET status='CANCELADO', cancelado_em=?, cancelado_por=?, cancelado_motivo=?"
            " WHERE id=? AND status IN ('ABERTO','AGUARDANDO_ASSINATURA')",
            (agora_iso(agora), usuario_id, motivo, carregamento_id),
        )
        if cur.rowcount == 0:
            raise ErroNegocio("Este carregamento não pode ser cancelado.")
        conn.execute(
            "UPDATE notas SET status='EM_CROSS', carregamento_id=NULL, bipada_em=NULL, bipada_por=NULL"
            " WHERE carregamento_id=?", (carregamento_id,))


def obter(conn, carregamento_id: int) -> dict | None:
    c = conn.execute("SELECT * FROM carregamentos WHERE id=?", (carregamento_id,)).fetchone()
    if c is None:
        return None
    d = dict(c)
    d["notas"] = [dict(n) for n in conn.execute(
        "SELECT id, numero, chave, emit_nome, emit_cnpj, bipada_em FROM notas WHERE carregamento_id=?"
        " ORDER BY bipada_em, id", (carregamento_id,))]
    d["estornos"] = [dict(e) for e in conn.execute(
        "SELECT e.*, n.numero, n.chave, u.nome AS por_nome FROM estornos e JOIN notas n ON n.id=e.nota_id"
        " JOIN usuarios u ON u.id=e.por WHERE e.carregamento_id=? ORDER BY e.id", (carregamento_id,))]
    return d


def listar(conn, status: str | None = None, busca: str = "", data=None) -> list[dict]:
    sql = ("SELECT c.*, (SELECT COUNT(*) FROM notas n WHERE n.carregamento_id=c.id) AS total_notas"
           " FROM carregamentos c WHERE 1=1")
    params: list = []
    if status:
        sql += " AND c.status=?"
        params.append(status)
    busca = (busca or "").strip()
    if busca:
        # Também acha pelo nome do cadastro: grafias antigas juntadas na migração e nomes corrigidos depois.
        sql += (" AND (c.fornecedor LIKE ? OR c.motorista LIKE ? OR c.placa LIKE ? OR c.fornecedor_id IN"
                " (SELECT id FROM fornecedores WHERE nome_chave LIKE ?))")
        params += [f"%{busca}%"] * 3 + [f"%{F.chave_nome(busca) or busca}%"]
    if data:
        sql += " AND substr(c.aberto_em, 1, 10) = ?"
        params.append(data.isoformat())
    sql += " ORDER BY c.id DESC"
    return [dict(r) for r in conn.execute(sql, params)]


# --- Assinatura, recibo e estorno -------------------------------------------------

PNG_MAGICO = b"\x89PNG\r\n\x1a\n"
EXTENSOES_ANEXO = (".jpg", ".jpeg", ".png", ".pdf")
ASSINATURAS_ANEXO = (b"\xff\xd8", b"\x89PNG\r\n\x1a\n", b"%PDF")
MSG_NAO_AGUARDANDO = "Este carregamento não está aguardando assinatura."


def _validar_png(png: bytes) -> None:
    from PIL import Image

    if not png or not png.startswith(PNG_MAGICO) or len(png) < 1000:
        raise ErroNegocio("Assinatura vazia ou inválida.")
    import io

    try:
        Image.open(io.BytesIO(png)).verify()
        img = Image.open(io.BytesIO(png)).convert("RGBA")
    except Exception:
        raise ErroNegocio("Assinatura vazia ou inválida.")
    fundo = Image.new("RGBA", img.size, (255, 255, 255, 255))
    cinza = Image.alpha_composite(fundo, img).convert("L")
    # sem nenhum traço escuro = quadro em branco
    if cinza.point(lambda v: 255 if v < 160 else 0).getbbox() is None:
        raise ErroNegocio("Assinatura vazia ou inválida.")


MSG_LISTA_MUDOU = "A lista de notas mudou. Confira as notas de novo antes de assinar."


def assinar_tablet(conn, armazem, carregamento_id: int, png: bytes, agora: datetime | None = None,
                   versao: int | None = None) -> None:
    from app.recibo import gerar_recibo_pdf

    c = _carregamento(conn, carregamento_id)
    _exigir_status(c, "AGUARDANDO_ASSINATURA", mensagem=MSG_NAO_AGUARDANDO)
    _validar_png(png)
    quando_dt = agora or datetime.now()
    quando = agora_iso(quando_dt)
    dados = obter(conn, carregamento_id)
    if versao is not None and dados["versao"] != versao:
        raise ErroNegocio(MSG_LISTA_MUDOU)
    pdf = gerar_recibo_pdf(dados, png, quando)
    with conn:
        cur = conn.execute(
            "UPDATE carregamentos SET status='ASSINADO', assinatura_tipo='TABLET', assinado_em=?"
            " WHERE id=? AND status='AGUARDANDO_ASSINATURA' AND versao=?",
            (quando, carregamento_id, dados["versao"]),
        )
        if cur.rowcount == 0:
            atual = _carregamento(conn, carregamento_id)
            raise ErroNegocio(MSG_LISTA_MUDOU if atual["status"] == "AGUARDANDO_ASSINATURA" else MSG_NAO_AGUARDANDO)
        ass = armazem.salvar("assinaturas", f"{carregamento_id:04d}.png", png, quando_dt)
        rec = armazem.salvar("recibos", f"recibo-{carregamento_id:04d}.pdf", pdf, quando_dt)
        conn.execute("UPDATE carregamentos SET assinatura_path=?, recibo_path=? WHERE id=?",
                     (ass, rec, carregamento_id))


def assinar_papel(conn, armazem, carregamento_id: int, nome_arquivo: str, anexo: bytes, usuario_id: int,
                  agora: datetime | None = None) -> None:
    c = _carregamento(conn, carregamento_id)
    _exigir_status(c, "AGUARDANDO_ASSINATURA", mensagem=MSG_NAO_AGUARDANDO)
    nome = (nome_arquivo or "").strip()
    if not anexo or not nome.lower().endswith(EXTENSOES_ANEXO) or not anexo.startswith(ASSINATURAS_ANEXO):
        raise ErroNegocio("Anexe a foto ou o scan do recibo assinado (JPG, PNG ou PDF).")
    quando_dt = agora or datetime.now()
    ext = nome.rsplit(".", 1)[1].lower()
    with conn:
        cur = conn.execute(
            "UPDATE carregamentos SET status='ASSINADO', assinatura_tipo='PAPEL', assinado_em=?,"
            " assinado_registrado_por=? WHERE id=? AND status='AGUARDANDO_ASSINATURA'",
            (agora_iso(quando_dt), usuario_id, carregamento_id),
        )
        if cur.rowcount == 0:
            raise ErroNegocio(MSG_NAO_AGUARDANDO)
        rel = armazem.salvar("anexos", f"recibo-papel-{carregamento_id:04d}.{ext}", anexo, quando_dt)
        conn.execute("UPDATE carregamentos SET anexo_path=? WHERE id=?", (rel, carregamento_id))


def recibo_para_imprimir(conn, carregamento_id: int) -> bytes:
    from app.recibo import gerar_recibo_pdf

    c = _carregamento(conn, carregamento_id)
    _exigir_status(c, "ABERTO", "AGUARDANDO_ASSINATURA", mensagem="Recibo indisponível para este carregamento.")
    return gerar_recibo_pdf(obter(conn, carregamento_id), None, None)


def estornar(conn, carregamento_id: int, nota_id: int, motivo: str, usuario_id: int,
             agora: datetime | None = None) -> None:
    c = _carregamento(conn, carregamento_id)
    _exigir_status(c, "ASSINADO", mensagem="Antes da assinatura, reabra o carregamento para corrigir.")
    motivo = (motivo or "").strip()
    if not motivo:
        raise ErroNegocio("Informe o motivo.")
    with conn:
        if conn.execute("SELECT 1 FROM notas WHERE id=? AND carregamento_id=?", (nota_id, carregamento_id)).fetchone() is None:
            raise ErroNegocio("Nota não está neste carregamento.")
        _liberar_nota(conn, nota_id)
        conn.execute("INSERT INTO estornos (carregamento_id, nota_id, motivo, por, em) VALUES (?,?,?,?,?)",
                     (carregamento_id, nota_id, motivo, usuario_id, agora_iso(agora)))
