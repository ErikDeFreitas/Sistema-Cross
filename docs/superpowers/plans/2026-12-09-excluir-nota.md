# Excluir nota Em Cross — plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Admin exclui uma nota Em Cross pela tela da nota, com motivo, e a exclusão fica registrada.

**Architecture:** Regra em `app/notas.py` (transação única: registra em `notas_excluidas`, apaga estornos e a nota). Rotas em `app/web/rotas_admin.py`; botão em `nota.html`; aba "Exclusões" no Admin.

**Tech Stack:** Python, FastAPI, Jinja2, SQLite, pytest.

**Spec:** `docs/superpowers/specs/2026-12-09-excluir-nota-design.md`

## Global Constraints
- Sem commit: o usuário só versiona quando disser "Salvar versão" (pular todo passo de commit).
- Só perfil ADMIN; só nota `EM_CROSS`; motivo obrigatório.
- Mensagens: `"Informe o motivo."`, `"Só dá para excluir nota Em Cross. Se ela foi expedida, estorne antes."`, `"Nota não encontrada."`, sucesso `"NF {numero} excluída."`.
- O XML continua na pasta de dados.

## Review Focus
- Nota que já foi estornada (tem linha em `estornos`): a exclusão não pode quebrar por chave estrangeira; o histórico vai para o registro.
- Relançar o mesmo XML depois de excluir: deve cadastrar de novo como nota nova.
- Dois cliques / nota já excluída: `POST` para id inexistente vira aviso "Nota não encontrada.", não erro 500.
- Perfil não-Admin postando direto na rota: 403.
- Nota bipada num carregamento ainda ABERTO: `bipar` já muda o status para EXPEDIDO, então a regra "só EM_CROSS" bloqueia (conferido em `carregamentos.bipar`); coberto por `test_excluir_so_em_cross`.

---

### Task 1: Regra de exclusão e tabela

**Files:**
- Modify: `app/db.py` (SCHEMA: tabela nova)
- Modify: `app/notas.py`
- Test: `tests/test_notas.py`

**Interfaces:**
- Produces: `excluir_nota(conn, nota_id: int, motivo: str, usuario_id: int, agora: datetime | None = None) -> sqlite3.Row` (devolve a linha da nota excluída, para a mensagem); `listar_exclusoes(conn) -> list[dict]` (mais recente primeiro, com `por_nome`).

Tabela `notas_excluidas`: `id INTEGER PRIMARY KEY, nota_id INTEGER NOT NULL, chave TEXT NOT NULL, numero INTEGER, serie INTEGER, emit_cnpj TEXT, emit_nome TEXT, origem TEXT, entrada_em TEXT, estornos TEXT NOT NULL DEFAULT '', motivo TEXT NOT NULL, por INTEGER NOT NULL REFERENCES usuarios(id), em TEXT NOT NULL`. Sem FK para `notas` (a nota some).

- [ ] **Step 1: testes que falham** em `tests/test_notas.py`:
  - `test_excluir_nota_em_cross`: cadastra XML, exclui com motivo "Lançada errada"; nota e itens somem; `listar_exclusoes` tem 1 linha com chave, número, motivo, `por_nome` do admin; relançar o mesmo XML cadastra de novo.
  - `test_excluir_exige_motivo`: motivo `"  "` → `ErroNegocio("Informe o motivo.")`, nota continua.
  - `test_excluir_so_em_cross`: `UPDATE notas SET status='EXPEDIDO'` → erro "Só dá para excluir nota Em Cross...".
  - `test_excluir_inexistente`: id 999 → "Nota não encontrada."
  - `test_excluir_nota_ja_estornada` (em `tests/test_assinatura.py`, usa fixture `fechado`): assina, estorna, exclui; `estornos` da nota vazio; registro tem o motivo do estorno no campo `estornos`.
- [ ] **Step 2:** `.venv/Scripts/python -m pytest -q tests/test_notas.py tests/test_assinatura.py` → falham (import).
- [ ] **Step 3:** implementar tabela e funções; uma transação `with conn:`; `logging.getLogger(__name__).info(...)` com NF, chave, usuário e motivo.
- [ ] **Step 4:** mesmos testes passam.

### Task 2: Tela

**Files:**
- Modify: `app/web/rotas_admin.py`, `app/web/templates/nota.html`, `app/web/templates/_admin_abas.html`
- Create: `app/web/templates/exclusoes.html`
- Test: `tests/test_web_lancar_consulta.py`

**Interfaces:**
- Consumes: `excluir_nota`, `listar_exclusoes` (Task 1).
- Produces: `POST /notas/{nid}/excluir` (form `motivo`), `GET /admin/exclusoes`.

- [ ] **Step 1: testes que falham:**
  - `test_excluir_nota_pela_web`: página da nota para ADMIN contém `"/notas/{nid}/excluir"`; para LANCAR não; POST de EXPEDICAO → 403; POST de ADMIN com motivo segue para `/consulta/cross` com "NF 1 excluída."; `/admin/exclusoes` mostra o motivo.
  - `test_excluir_pela_web_erro_volta_para_nota`: motivo vazio → volta para `/consulta/notas/{nid}` com "Informe o motivo."; id 999 → aviso "Nota não encontrada." sem 500.
- [ ] **Step 2:** rodar → falham.
- [ ] **Step 3:** rota com `so_admin` e `avisar` (padrão do estorno); card no `nota.html` só se `usuario.perfil == 'ADMIN' and n.status == 'EM_CROSS'`, com `confirm('Excluir a NF X? Não tem volta.')` e motivo `required`; aba "Exclusões" e tabela Data/hora | NF | Chave | Emitente | Entrada | Excluída por | Motivo.
- [ ] **Step 4:** `.venv/Scripts/python -m pytest -q` → tudo passa; `graphify update .`.
