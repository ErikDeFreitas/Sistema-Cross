"""Cadastro de notas (XML e carga inicial), consultas e exclusão."""
import logging
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal

from app.armazem import Armazem
from app.chave import dados_da_chave, normalizar_chave, validar_chave
from app.erros import ErroNegocio
from app.nfe_xml import NotaXML, parse_nfe
from app.relogio import agora_iso, de_iso

log = logging.getLogger(__name__)

Situacao = Literal["cadastrada", "duplicada", "completada", "erro"]


@dataclass
class ResultadoArquivo:
    arquivo: str
    situacao: Situacao
    mensagem: str


def _gravar_itens(conn, nota_id: int, nota: NotaXML) -> None:
    conn.execute("DELETE FROM itens WHERE nota_id=?", (nota_id,))
    conn.executemany(
        "INSERT INTO itens (nota_id, codigo, descricao, quantidade, unidade) VALUES (?,?,?,?,?)",
        [(nota_id, i.codigo, i.descricao, i.quantidade, i.unidade) for i in nota.itens],
    )


def _cadastrar_um(conn, armazem: Armazem, conteudo: bytes, usuario_id: int, quando: datetime) -> tuple[Situacao, str]:
    nota = parse_nfe(conteudo)
    existente = conn.execute("SELECT id, origem FROM notas WHERE chave=?", (nota.chave,)).fetchone()
    if existente and existente["origem"] == "XML":
        return "duplicada", f"NF {nota.numero} já cadastrada."
    xml_path = armazem.salvar("xml", f"{nota.chave}.xml", conteudo, quando)
    campos = (nota.numero, nota.serie, nota.emissao, nota.autorizacao, nota.emit_cnpj, nota.emit_nome,
              nota.dest_doc, nota.dest_nome, nota.valor_total, xml_path)
    with conn:
        if existente:
            conn.execute(
                "UPDATE notas SET numero=?, serie=?, emissao=?, autorizacao=?, emit_cnpj=?, emit_nome=?,"
                " dest_doc=?, dest_nome=?, valor_total=?, xml_path=?, origem='XML' WHERE id=?",
                campos + (existente["id"],),
            )
            _gravar_itens(conn, existente["id"], nota)
            return "completada", f"NF {nota.numero}: dados completados (nota da carga inicial)."
        cur = conn.execute(
            "INSERT INTO notas (numero, serie, emissao, autorizacao, emit_cnpj, emit_nome, dest_doc, dest_nome,"
            " valor_total, xml_path, chave, origem, status, entrada_em, entrada_por)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,'XML','EM_CROSS',?,?)",
            campos + (nota.chave, agora_iso(quando), usuario_id),
        )
        _gravar_itens(conn, cur.lastrowid, nota)
    return "cadastrada", f"NF {nota.numero} cadastrada."


def cadastrar_xmls(conn: sqlite3.Connection, armazem: Armazem, arquivos: list[tuple[str, bytes]],
                   usuario_id: int, agora: datetime | None = None) -> list[ResultadoArquivo]:
    quando = agora or datetime.now()
    resultado = []
    for nome, conteudo in arquivos:
        try:
            situacao, msg = _cadastrar_um(conn, armazem, conteudo, usuario_id, quando)
        except ErroNegocio as e:
            situacao, msg = "erro", e.mensagem
        resultado.append(ResultadoArquivo(nome, situacao, msg))
    return resultado


def carga_inicial(conn: sqlite3.Connection, texto: str, usuario_id: int,
                  agora: datetime | None = None) -> list[ResultadoArquivo]:
    resultado = []
    for linha in (texto or "").splitlines():
        original = linha.strip()
        if not original:
            continue
        chave = normalizar_chave(original)
        try:
            validar_chave(chave)
        except ErroNegocio as e:
            resultado.append(ResultadoArquivo(original, "erro", e.mensagem))
            continue
        d = dados_da_chave(chave)
        if conn.execute("SELECT 1 FROM notas WHERE chave=?", (chave,)).fetchone():
            resultado.append(ResultadoArquivo(original, "duplicada", f"NF {d.numero} já cadastrada."))
            continue
        with conn:
            conn.execute(
                "INSERT INTO notas (chave, numero, serie, emit_cnpj, emit_nome, origem, status, entrada_em, entrada_por)"
                " VALUES (?,?,?,?,'','CARGA_INICIAL','EM_CROSS',?,?)",
                (chave, d.numero, d.serie, d.cnpj_emitente, agora_iso(agora), usuario_id),
            )
        resultado.append(ResultadoArquivo(original, "cadastrada", f"NF {d.numero} cadastrada (sem XML)."))
    return resultado


def _filtro(busca: str) -> tuple[str, list]:
    busca = (busca or "").strip()
    if not busca:
        return "", []
    conds, params = ["emit_nome LIKE ?", "dest_nome LIKE ?"], [f"%{busca}%", f"%{busca}%"]
    digitos = normalizar_chave(busca)
    if digitos and len(digitos) == 44:
        conds.append("chave = ?")
        params.append(digitos)
    if busca.isdigit() and len(busca) <= 9:  # número da NF tem até 9 dígitos; a chave bipada tem 44
        conds.append("numero = ?")
        params.append(int(busca))
    return " AND (" + " OR ".join(conds) + ")", params


def listar_em_cross(conn: sqlite3.Connection, hoje: date, busca: str = "") -> list[dict]:
    where, params = _filtro(busca)
    rows = conn.execute(
        "SELECT id, chave, numero, emit_nome, emit_cnpj, dest_nome, dest_doc, origem, entrada_em FROM notas"
        f" WHERE status='EM_CROSS'{where} ORDER BY entrada_em, id",
        params,
    ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["dias_parada"] = (hoje - de_iso(r["entrada_em"]).date()).days
        out.append(d)
    return out


def buscar_notas(conn: sqlite3.Connection, termo: str) -> list[sqlite3.Row]:
    where, params = _filtro(termo)
    if not where:
        return []
    return conn.execute(
        f"SELECT * FROM notas WHERE 1=1{where} ORDER BY entrada_em DESC, id DESC LIMIT 200", params
    ).fetchall()


def obter_nota(conn: sqlite3.Connection, nota_id: int) -> dict | None:
    n = conn.execute("SELECT * FROM notas WHERE id=?", (nota_id,)).fetchone()
    if n is None:
        return None
    d = dict(n)
    d["itens"] = [dict(i) for i in conn.execute("SELECT * FROM itens WHERE nota_id=? ORDER BY id", (nota_id,))]
    c = None
    if n["carregamento_id"]:
        c = conn.execute("SELECT id, fornecedor, motorista, placa, status FROM carregamentos WHERE id=?",
                         (n["carregamento_id"],)).fetchone()
    d["carregamento"] = dict(c) if c else None
    d["estornos"] = [dict(e) for e in conn.execute(
        "SELECT e.*, u.nome AS por_nome FROM estornos e JOIN usuarios u ON u.id=e.por WHERE nota_id=? ORDER BY e.id",
        (nota_id,))]
    return d


def excluir_nota(conn: sqlite3.Connection, nota_id: int, motivo: str, usuario_id: int,
                 agora: datetime | None = None) -> sqlite3.Row:
    """Admin: tira do sistema uma nota Em Cross e guarda o registro em notas_excluidas."""
    motivo = (motivo or "").strip()
    if not motivo:
        raise ErroNegocio("Informe o motivo.")
    with conn:
        n = conn.execute("SELECT * FROM notas WHERE id=?", (nota_id,)).fetchone()
        if n is None:
            raise ErroNegocio("Nota não encontrada.")
        if n["status"] != "EM_CROSS":
            raise ErroNegocio("Só dá para excluir nota Em Cross. Se ela foi expedida, estorne antes.")
        estornos = "; ".join(
            f"carregamento {e['carregamento_id']} em {e['em']} por {e['por_nome']}: {e['motivo']}"
            for e in conn.execute(
                "SELECT e.*, u.nome AS por_nome FROM estornos e JOIN usuarios u ON u.id=e.por"
                " WHERE e.nota_id=? ORDER BY e.id", (nota_id,)))
        conn.execute(
            "INSERT INTO notas_excluidas (nota_id, chave, numero, serie, emit_cnpj, emit_nome, origem, entrada_em,"
            " estornos, motivo, por, em) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (nota_id, n["chave"], n["numero"], n["serie"], n["emit_cnpj"], n["emit_nome"], n["origem"],
             n["entrada_em"], estornos, motivo, usuario_id, agora_iso(agora)))
        conn.execute("DELETE FROM estornos WHERE nota_id=?", (nota_id,))
        # Só apaga se ainda estiver Em Cross: se alguém bipou nesse meio-tempo, desfaz tudo.
        if conn.execute("DELETE FROM notas WHERE id=? AND status='EM_CROSS'", (nota_id,)).rowcount != 1:
            raise ErroNegocio("Só dá para excluir nota Em Cross. Se ela foi expedida, estorne antes.")
    log.info("Nota excluída: NF %s chave %s por usuário %s. Motivo: %s", n["numero"], n["chave"], usuario_id, motivo)
    return n


def listar_exclusoes(conn: sqlite3.Connection) -> list[dict]:
    return [dict(r) for r in conn.execute(
        "SELECT x.*, u.nome AS por_nome FROM notas_excluidas x JOIN usuarios u ON u.id=x.por"
        " ORDER BY x.em DESC, x.id DESC")]
