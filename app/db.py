"""Conexão e schema SQLite."""
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
  id INTEGER PRIMARY KEY,
  login TEXT UNIQUE NOT NULL,
  nome TEXT NOT NULL,
  senha_hash TEXT NOT NULL,
  perfil TEXT NOT NULL CHECK (perfil IN ('LANCAR','EXPEDICAO','TABLET','ADMIN')),
  ativo INTEGER NOT NULL DEFAULT 1,
  trocar_senha INTEGER NOT NULL DEFAULT 0,
  principal INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS fornecedores (
  id INTEGER PRIMARY KEY,
  nome TEXT NOT NULL,
  nome_chave TEXT UNIQUE NOT NULL,
  ativo INTEGER NOT NULL DEFAULT 1,
  criado_em TEXT NOT NULL,
  criado_por INTEGER REFERENCES usuarios(id)
);
CREATE TABLE IF NOT EXISTS carregamentos (
  id INTEGER PRIMARY KEY,
  fornecedor TEXT NOT NULL,
  fornecedor_id INTEGER REFERENCES fornecedores(id),
  motorista TEXT NOT NULL,
  placa TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('ABERTO','AGUARDANDO_ASSINATURA','ASSINADO','CANCELADO')),
  assinatura_tipo TEXT CHECK (assinatura_tipo IN ('TABLET','PAPEL')),
  aberto_em TEXT NOT NULL,
  aberto_por INTEGER NOT NULL REFERENCES usuarios(id),
  fechado_em TEXT,
  assinado_em TEXT,
  assinado_registrado_por INTEGER REFERENCES usuarios(id),
  assinatura_path TEXT,
  recibo_path TEXT,
  anexo_path TEXT,
  cancelado_em TEXT,
  cancelado_por INTEGER REFERENCES usuarios(id),
  cancelado_motivo TEXT,
  versao INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS notas (
  id INTEGER PRIMARY KEY,
  chave TEXT UNIQUE NOT NULL,
  numero INTEGER NOT NULL,
  serie INTEGER NOT NULL,
  emissao TEXT,
  autorizacao TEXT,
  emit_cnpj TEXT NOT NULL,
  emit_nome TEXT NOT NULL DEFAULT '',
  dest_doc TEXT NOT NULL DEFAULT '',
  dest_nome TEXT NOT NULL DEFAULT '',
  valor_total REAL,
  origem TEXT NOT NULL CHECK (origem IN ('XML','CARGA_INICIAL')),
  xml_path TEXT,
  status TEXT NOT NULL CHECK (status IN ('EM_CROSS','EXPEDIDO')),
  entrada_em TEXT NOT NULL,
  entrada_por INTEGER NOT NULL REFERENCES usuarios(id),
  carregamento_id INTEGER REFERENCES carregamentos(id),
  bipada_em TEXT,
  bipada_por INTEGER REFERENCES usuarios(id)
);
CREATE INDEX IF NOT EXISTS ix_notas_status ON notas(status, entrada_em);
CREATE INDEX IF NOT EXISTS ix_notas_carregamento ON notas(carregamento_id);
CREATE TABLE IF NOT EXISTS itens (
  id INTEGER PRIMARY KEY,
  nota_id INTEGER NOT NULL REFERENCES notas(id) ON DELETE CASCADE,
  codigo TEXT,
  descricao TEXT,
  quantidade REAL,
  unidade TEXT
);
CREATE TABLE IF NOT EXISTS estornos (
  id INTEGER PRIMARY KEY,
  carregamento_id INTEGER NOT NULL REFERENCES carregamentos(id),
  nota_id INTEGER NOT NULL REFERENCES notas(id),
  motivo TEXT NOT NULL,
  por INTEGER NOT NULL REFERENCES usuarios(id),
  em TEXT NOT NULL
);
-- Notas Em Cross excluídas pelo Admin: a nota sai de `notas`, o registro fica aqui.
CREATE TABLE IF NOT EXISTS notas_excluidas (
  id INTEGER PRIMARY KEY,
  nota_id INTEGER NOT NULL,
  chave TEXT NOT NULL,
  numero INTEGER,
  serie INTEGER,
  emit_cnpj TEXT,
  emit_nome TEXT,
  origem TEXT,
  entrada_em TEXT,
  estornos TEXT NOT NULL DEFAULT '',
  motivo TEXT NOT NULL,
  por INTEGER NOT NULL REFERENCES usuarios(id),
  em TEXT NOT NULL
);
"""


def conectar(caminho: Path | str) -> sqlite3.Connection:
    conn = sqlite3.connect(str(caminho), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


def criar_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    colunas = {r[1] for r in conn.execute("PRAGMA table_info(carregamentos)")}
    if "versao" not in colunas:
        conn.execute("ALTER TABLE carregamentos ADD COLUMN versao INTEGER NOT NULL DEFAULT 0")
    if "fornecedor_id" not in colunas:
        from app.fornecedores import migrar_carregamentos

        conn.execute("ALTER TABLE carregamentos ADD COLUMN fornecedor_id INTEGER REFERENCES fornecedores(id)")
        migrar_carregamentos(conn)
    if "trocar_senha" not in {r[1] for r in conn.execute("PRAGMA table_info(usuarios)")}:
        conn.execute("ALTER TABLE usuarios ADD COLUMN trocar_senha INTEGER NOT NULL DEFAULT 0")
    if "principal" not in {r[1] for r in conn.execute("PRAGMA table_info(usuarios)")}:
        conn.execute("ALTER TABLE usuarios ADD COLUMN principal INTEGER NOT NULL DEFAULT 0")
    if conn.execute("SELECT 1 FROM usuarios WHERE principal=1").fetchone() is None:
        # Admin principal = o Admin mais antigo (o criado na instalação), mesmo que alguém o tenha desativado.
        conn.execute("UPDATE usuarios SET principal=1, ativo=1"
                     " WHERE id=(SELECT MIN(id) FROM usuarios WHERE perfil='ADMIN')")
    conn.commit()
