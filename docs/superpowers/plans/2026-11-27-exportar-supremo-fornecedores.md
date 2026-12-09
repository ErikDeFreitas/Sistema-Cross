# Exportar Excel, Admin supremo e Fornecedores — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Admin exporta a "Planilha 3" em .xlsx por período/situação; o Admin principal fica intocável e é o único que gerencia Admins; o fornecedor do carregamento passa a vir de um cadastro.

**Architecture:** Regras de negócio em módulos `app/*.py` (puro SQLite + `ErroNegocio`), rotas finas em `app/web/rotas_*.py`, telas Jinja2. Migrações em `app/db.py::criar_schema` no padrão "ADD COLUMN se não existe". Excel gerado com openpyxl em memória e devolvido como download.

**Tech Stack:** Python 3.13, FastAPI, Jinja2, SQLite, openpyxl 3.1.5, pytest.

**Spec:** `docs/superpowers/specs/2026-11-27-exportar-supremo-fornecedores-design.md`

## Global Constraints

- **Nunca fazer commit, push, tag ou release** (regra do usuário, prioridade sobre esta skill). Pule todo passo de commit; as mudanças ficam só nos arquivos até o usuário dizer "Salvar versão". Subagentes também não commitam.
- Repositório público: testes e seeds só com dados fictícios (nada da planilha real em Downloads; não abrir arquivos .xlsx reais).
- Textos da interface em português; mensagens de erro via `ErroNegocio(texto mostrado ao usuário)`.
- Bancos já em produção: toda mudança de esquema por migração idempotente em `criar_schema`.
- Dependência nova entra em `requirements.txt` e precisa funcionar dentro do `SistemaCross.exe`.
- Testes: `.venv\Scripts\python -m pytest -q` (hoje 187 passando) tem que terminar verde ao fim de cada tarefa.
- Após mudar código: `C:\Users\erik.freitas\.local\bin\graphify.exe update .`.

## Review Focus

1. Banco de produção em que o `admin` está **desativado** e existe outro Admin: a migração tem que dar o título ao `admin` (menor id) e reativá-lo — teste em Task 1.
2. POST forjado por Admin comum para desativar/trocar senha do principal ou de outro Admin, ou criar Admin — recusado na regra, não só escondido na tela — testes em Task 1.
3. Nota bipada em carregamento ABERTO/AGUARDANDO_ASSINATURA não pode sair como "EXPEDIDA" no Excel; nota de carregamento CANCELADO/estornada volta a ser Em Cross — testes em Task 4.
4. Chave de 44 dígitos e CNPJ com zero à esquerda saem como texto idêntico no .xlsx — teste em Task 4.
5. Nome de fornecedor que só difere por espaço/acento/pontuação/caixa ("M M Beija-Flor" × "MM BEIJAFLOR") nunca vira dois cadastros, inclusive vindo da Expedição e da migração — testes em Task 2 e 3.

---

### Task 1: Admin supremo

**Files:**
- Modify: `app/db.py` (coluna `usuarios.principal` + migração), `app/usuarios.py`, `app/web/rotas_admin.py`, `app/web/templates/usuarios.html`, `app/cli.py`
- Test: `tests/test_supremo.py`

**Interfaces:**
- Produces (`app/usuarios.py`):
  - `criar_usuario(conn, login, nome, senha, perfil, provisoria=False, por: sqlite3.Row | None = None) -> int` — `por` é quem cria (None = linha de comando). Se `perfil == "ADMIN"` e `por` não é o principal → `ErroNegocio("Só o Admin principal pode gerenciar Admins.")`. Se não existe principal e perfil ADMIN → o novo recebe `principal=1`.
  - `definir_ativo(conn, usuario_id, ativo, por: sqlite3.Row | None = None)` e `alterar_senha(conn, usuario_id, nova, provisoria=False, por: sqlite3.Row | None = None)` — com `por` informado aplicam as regras; `por=None` (CLI) não aplica.
  - `pode_gerenciar(por: sqlite3.Row, alvo: sqlite3.Row) -> bool` — usado pela tela para esconder botões.
  - `listar_usuarios` passa a devolver também `principal`.
- `app/cli.py`: subcomando `redefinir-senha --login X` (pede senha 2x, `alterar_senha(..., por=None)`, reativa o usuário? **não**, só senha; mensagem "Senha de X redefinida.").

Regras (spec 7.2): principal não é desativado por ninguém (nem ele: "O Admin principal não pode ser desativado."); senha do principal não é redefinida pela lista por ninguém ("A senha do Admin principal só é trocada por ele, em Trocar minha senha."); só o principal cria Admin, desativa/reativa Admin, redefine senha de Admin. A regra antiga "não pode desativar o próprio usuário" continua.

Migração: se a coluna não existe, cria; depois, se nenhum `principal=1`, marca o `ADMIN` de menor id **e seta `ativo=1`** nele.

- [ ] **Step 1: Write the failing tests** (`tests/test_supremo.py`, usando fixtures `conn`/`web` de `tests/conftest.py`)
  - `test_primeiro_admin_vira_principal(conn)`: dois `criar_usuario(... "ADMIN")` via CLI (`por=None`) → só o primeiro tem `principal==1`.
  - `test_migracao_marca_admin_mais_antigo_mesmo_desativado(tmp_path)`: banco com tabela `usuarios` sem coluna `principal`, admin id1 `ativo=0`, admin id2 ativo → `criar_schema` → id1 `principal=1, ativo=1`, id2 `principal=0`.
  - `test_ninguem_desativa_o_principal(conn)`: principal e outro admin; `definir_ativo(conn, principal, False, por=outro)` e `por=principal` → `ErroNegocio` "não pode ser desativado".
  - `test_senha_do_principal_nao_muda_pela_lista(conn)`: `alterar_senha(conn, principal, "x"*8, por=outro)` e `por=principal_row` → `ErroNegocio`.
  - `test_admin_comum_nao_gerencia_admins(conn)`: `por=outro_admin`: criar ADMIN, desativar outro ADMIN, redefinir senha de ADMIN → `ErroNegocio("Só o Admin principal pode gerenciar Admins.")`; criar/desativar/redefinir LANCAR → ok.
  - `test_principal_gerencia_admins(conn)`: `por=principal` cria ADMIN, desativa e redefine senha do outro ADMIN → ok.
  - `test_tela_esconde_e_recusa(web)`: com um segundo admin `adm2` (criado pelo principal `admin` da fixture via POST), logado como adm2: `/admin/usuarios` não tem `<option value="ADMIN"` e mostra "Principal"; POST `/admin/usuarios/{id_admin}/ativo` com `ativo=0` responde com a mensagem de erro e o admin segue ativo.
  - `test_cli_redefinir_senha(tmp_path, monkeypatch)`: `cli.main(["redefinir-senha","--login","admin"], cfg)` com `getpass` monkeypatched → retorna 0 e `autenticar` aceita a senha nova.
- [ ] **Step 2: Run** `.venv\Scripts\python -m pytest tests/test_supremo.py -q` — Expected: FAIL (colunas/funções não existem).
- [ ] **Step 3: Implement** esquema/migração, regras em `usuarios.py`, rotas admin passando `por=u`, template (etiqueta "Principal", opção ADMIN só para o principal, botões só quando `pode_gerenciar`), CLI `redefinir-senha`. `criar_usuario` da CLI e de `scripts/seed_dev.py` seguem com `por=None`.
- [ ] **Step 4: Run** `.venv\Scripts\python -m pytest -q` — Expected: tudo PASS.
- [ ] **Step 5: (sem commit — regra do usuário)**

### Task 2: Cadastro de fornecedores (regra)

**Files:**
- Create: `app/fornecedores.py`
- Modify: `app/db.py` (tabela `fornecedores`, coluna `carregamentos.fornecedor_id`, migração)
- Test: `tests/test_fornecedores.py`

**Interfaces:**
- Produces (`app/fornecedores.py`):
  - `chave_nome(nome: str) -> str` — maiúsculas, sem acentos (`unicodedata` NFKD), só `[A-Z0-9]`.
  - `cadastrar(conn, nome: str, usuario_id: int | None) -> int` — nome com `strip` e espaços internos colapsados; vazio → `ErroNegocio("Informe o nome do fornecedor.")`; colisão de `nome_chave` → `ErroNegocio(f"Já existe: {nome_existente}")`.
  - `cadastrar_varios(conn, texto: str, usuario_id) -> list[dict]` — um por linha, ignora linhas vazias; cada item `{"nome": str, "ok": bool, "mensagem": str}`.
  - `buscar(conn, termo: str, so_ativos=True, limite=20) -> list[sqlite3.Row]` — compara `chave_nome(termo)` contida em `nome_chave`; termo vazio → todos (ordem por nome).
  - `parecidos(conn, nome: str, limite=5) -> list[sqlite3.Row]` — ativos com mesma chave, uma chave contém a outra, ou `difflib.SequenceMatcher(None, a, b).ratio() >= 0.8`.
  - `por_chave(conn, nome: str) -> sqlite3.Row | None` (ativo ou não).
  - `renomear(conn, fid, nome)` (mesma validação de colisão, ignorando o próprio), `definir_ativo(conn, fid, ativo: bool)`, `listar(conn, busca="") -> list[sqlite3.Row]` com `criado_por_nome`.
- Esquema: `fornecedores(id INTEGER PK, nome TEXT NOT NULL, nome_chave TEXT UNIQUE NOT NULL, ativo INTEGER NOT NULL DEFAULT 1, criado_em TEXT NOT NULL, criado_por INTEGER REFERENCES usuarios(id))`; `carregamentos.fornecedor_id INTEGER REFERENCES fornecedores(id)`.
- Migração (só quando a coluna `fornecedor_id` é criada): para cada `DISTINCT fornecedor` de `carregamentos` em ordem alfabética, cria o fornecedor se a chave não existe (`criado_por` NULL) e faz `UPDATE carregamentos SET fornecedor_id=?` para todos cujo `chave_nome(fornecedor)` bate (registrar `chave_nome` como função SQLite via `conn.create_function` ou fazer em Python).

- [ ] **Step 1: Write the failing tests** (`tests/test_fornecedores.py`, nomes fictícios)
  - `test_chave_nome`: `chave_nome("M M Beija-Flor") == chave_nome("mm beijaflor") == "MMBEIJAFLOR"`; `chave_nome("Açúcar & Cia.") == "ACUCARCIA"`.
  - `test_cadastrar_recusa_variacao(conn, ids)`: cadastra "M M BEIJA FLOR"; `cadastrar("mm Beija-flor")` → `ErroNegocio` com "Já existe: M M BEIJA FLOR".
  - `test_cadastrar_varios(conn, ids)`: `"ALFA\n\nBETA\nalfa"` → 3 resultados, o último `ok=False`.
  - `test_buscar_ignora_espaco_e_acento(conn, ids)`: "Embalagens São Jorge" achado por "saojorge" e por "SÃO J"; desativado não aparece com `so_ativos=True`.
  - `test_parecidos(conn, ids)`: cadastra "EMBALAGENS PAULISTA"; `parecidos("EMBALAGEM PAULISTA")` traz ele; `parecidos("XYZ")` vazio.
  - `test_renomear_e_desativar(conn, ids)`.
  - `test_migracao_junta_grafias(tmp_path)`: banco sem `fornecedores`, carregamentos com "MM Beijaflor", "M M Beija Flor", "ALFA" → após `criar_schema`: 2 fornecedores; os dois primeiros carregamentos com o mesmo `fornecedor_id`; textos `carregamentos.fornecedor` inalterados. Rodar `criar_schema` de novo não duplica.
- [ ] **Step 2: Run** `.venv\Scripts\python -m pytest tests/test_fornecedores.py -q` — Expected: FAIL (módulo não existe).
- [ ] **Step 3: Implement** `app/fornecedores.py` e o esquema/migração.
- [ ] **Step 4: Run** `.venv\Scripts\python -m pytest -q` — Expected: tudo PASS.
- [ ] **Step 5: (sem commit)**

### Task 3: Fornecedor no carregamento, Expedição e Admin → Fornecedores

**Files:**
- Modify: `app/carregamentos.py` (`abrir`, `listar`; remover `fornecedores_usados`), `app/web/rotas_expedicao.py`, `app/web/templates/expedicao.html`, `app/web/rotas_admin.py`, `app/web/templates/_admin_abas.html`, `tests/conftest.py`, testes que abrem carregamento (`test_assinatura.py`, `test_carregamentos.py`, `test_concorrencia.py`, `test_web_auth.py`, `test_web_expedicao.py`, `test_web_lancar_consulta.py`, `test_web_tablet.py`)
- Create: `app/web/templates/fornecedores.html`, `app/web/static/fornecedor.js` (se usar JS)
- Test: `tests/test_web_fornecedores.py`

**Interfaces:**
- Consumes: Task 2 (`app/fornecedores.py`).
- Produces:
  - `carregamentos.abrir(conn, fornecedor: str, motorista, placa, usuario_id, agora=None) -> int` — mesma assinatura; resolve `fornecedor` por `F.por_chave`; inexistente ou inativo → `ErroNegocio("Fornecedor não cadastrado. Escolha um da lista ou cadastre um novo.")`; grava `fornecedor_id` e `fornecedor = nome do cadastro`.
  - `carregamentos.listar(...)`: a busca também casa `fornecedores.nome` via `LEFT JOIN fornecedores f ON f.id=c.fornecedor_id` (e `nome_chave LIKE %chave_nome(busca)%`).
  - Rota `GET /expedicao/fornecedores?q=` (perfil EXPEDICAO) → JSON `[{"id", "nome"}]` dos ativos (`F.buscar`).
  - Rota `POST /expedicao/fornecedores` (perfil EXPEDICAO) com `nome` e `confirmar` ("1" quando a pessoa já viu os parecidos): se `por_chave` acha um **inativo**, reativa e responde com aviso "Fornecedor estava desativado e foi reativado."; se acha ativo, usa ele; se não acha e há `parecidos` e `confirmar != "1"`, devolve a tela de Expedição com "Você quis dizer: …?" e o botão "É um fornecedor novo"; senão cadastra (`criado_por = u["id"]`). Em todos os casos volta para `/expedicao` com o fornecedor preenchido no formulário.
  - Admin: `GET/POST /admin/fornecedores` (cadastrar um / colar vários), `POST /admin/fornecedores/{fid}/nome`, `POST /admin/fornecedores/{fid}/ativo`; aba "Fornecedores" em `_admin_abas.html`.
  - `tests/conftest.py`: fixture/helper `fornecedor(conn, nome)` que cadastra se não existir; atualizar os call sites de teste para cadastrar o fornecedor antes de abrir (Ruling já tomada: `abrir` continua recebendo o nome, para não mexer nas assinaturas das rotas e do recibo).
- Tela Expedição: o campo Fornecedor pesquisa na lista de ativos enquanto digita (datalist alimentado pela rota JSON, ou datalist com todos os ativos — ~100 nomes cabe); a regra de "só cadastrado" fica no servidor (`abrir`). Ao lado, link/botão "Cadastrar novo fornecedor" que envia o texto digitado para `POST /expedicao/fornecedores`.

- [ ] **Step 1: Write the failing tests** (`tests/test_web_fornecedores.py` + ajuste em `tests/test_carregamentos.py`)
  - `test_abrir_exige_fornecedor_cadastrado(conn, ids)`: `C.abrir(conn, "NAO EXISTE", ...)` → `ErroNegocio` "Fornecedor não cadastrado"; cadastrado "EMBALA SUL", `C.abrir(conn, "embala  sul", ...)` grava `fornecedor == "EMBALA SUL"` e `fornecedor_id`.
  - `test_abrir_recusa_fornecedor_desativado(conn, ids)`.
  - `test_listar_acha_grafias_antigas_pelo_cadastro(conn, ids)`: carregamento antigo com texto "MM Beijaflor" e `fornecedor_id` do cadastro "M M BEIJA FLOR" → `C.listar(conn, busca="beija flor")` traz ele.
  - `test_expedicao_pesquisa_fornecedor(web)`: GET `/expedicao/fornecedores?q=sul` → JSON com "EMBALA SUL"; LANCAR → 403.
  - `test_expedicao_cadastra_novo_com_aviso_de_parecido(web)`: existe "EMBALAGENS PAULISTA"; POST `nome="EMBALAGEM PAULISTA"` sem confirmar → página contém "Você quis dizer" e nada é cadastrado; com `confirmar=1` → cadastrado com `criado_por` = id expedicao.
  - `test_expedicao_reativa_desativado(web)`.
  - `test_expedicao_nome_igual_usa_existente(web)`: POST `"embala-sul"` não cria segundo cadastro.
  - `test_admin_fornecedores(web)`: cadastrar, colar vários (mostra "Já existe"), renomear, desativar; EXPEDICAO → 403 em `/admin/fornecedores`.
- [ ] **Step 2: Run** `.venv\Scripts\python -m pytest tests/test_web_fornecedores.py tests/test_carregamentos.py -q` — Expected: FAIL.
- [ ] **Step 3: Implement** regra em `carregamentos.py`, rotas, telas; atualizar `tests/conftest.py` e os call sites de teste listados.
- [ ] **Step 4: Run** `.venv\Scripts\python -m pytest -q` — Expected: tudo PASS.
- [ ] **Step 5: (sem commit)**

### Task 4: Exportar Excel

**Files:**
- Create: `app/exportar.py`, `app/web/templates/exportar.html`
- Modify: `app/web/rotas_admin.py`, `app/web/templates/_admin_abas.html`, `requirements.txt` (`openpyxl==3.1.5`)
- Test: `tests/test_exportar.py`

**Interfaces:**
- Produces (`app/exportar.py`):
  - `SITUACOES = ("CROSS", "EXPEDIDAS", "AMBAS")`.
  - `linhas(conn, de: date, ate: date, situacao: str, hoje: date) -> list[dict]` — chaves: `entrada: date, expedicao: date | None, dias: int, nf: int, descricao: str | None, valor: float | None, cnpj: str, fornecedor: str, qtde: float | None, status: str, chave: str`. `de > ate` ou situação inválida → `ErroNegocio`.
  - `gerar_xlsx(linhas: list[dict]) -> bytes`.
  - `nome_arquivo(de: date, ate: date) -> str` → `"Embalagens Man - 01-08-2026 a 31-08-2026.xlsx"`.
- Regras (spec 7.1): expedida = nota com `carregamento_id` de carregamento `status='ASSINADO'`; data de expedição = `date(carregamentos.assinado_em)`. Em Cross = o resto (EM_CROSS, ou EXPEDIDO em carregamento não assinado). CROSS filtra por `date(entrada_em)`; EXPEDIDAS por `date(assinado_em)`; AMBAS = união sem repetir. Uma linha por item (`LEFT JOIN itens`), nota sem itens = 1 linha. Ordem: entrada, NF, `itens.id`. `dias` = (expedição ou `hoje`) − entrada em dias de calendário. Status `"EM CROSS 🚨"` / `"EXPEDIDA ✅"`.
- xlsx: aba "Planilha 3"; colunas `DATA ENTRADA, DATA EXPEDIÇÃO, DIAS ABERTO, NF, DESCRIÇÃO, VALOR NF, CNPJ, FORNECEDOR, QTDE, STATUS, CHAVE`; datas com `number_format = "DD/MM/YYYY"`; VALOR com `'"R$" #,##0.00'`; CNPJ e CHAVE como string com `number_format = "@"`; cabeçalho negrito, `freeze_panes = "A2"`, `auto_filter.ref` na área usada, larguras ajustadas.
- Rotas: `GET /admin/exportar` (form, padrão: primeiro e último dia do mês atual, situação AMBAS); `GET /admin/exportar/arquivo?de=&ate=&situacao=` → `Response` com `media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"` e `Content-Disposition` com `filename*=UTF-8''<nome url-encoded>`; sem linhas ou erro → volta ao form com aviso ("Nenhuma nota encontrada no período."). Qualquer Admin.

- [ ] **Step 1: Write the failing tests** (`tests/test_exportar.py`, usar fixtures `nota`, `ids`, `conn`, `web`; datas fixas)
  - `test_nota_em_cross_entra_pela_data_de_entrada`.
  - `test_bipada_em_carregamento_nao_assinado_sai_como_em_cross`: bipada, carregamento ABERTO e depois AGUARDANDO_ASSINATURA → em `CROSS` com `status == "EM CROSS 🚨"`, ausente em `EXPEDIDAS`.
  - `test_expedida_usa_data_da_assinatura_e_dias`: entrada 01/08, assinado 05/08 → `expedicao == date(2026,8,5)`, `dias == 4`, `status == "EXPEDIDA ✅"`; período 05/08–05/08 com EXPEDIDAS traz; 01/08–04/08 não.
  - `test_em_cross_dias_ate_hoje`: entrada 01/08, `hoje=10/08` → `dias == 9`.
  - `test_ambas_sem_repetir`: nota que entrou e saiu no período aparece uma vez por item.
  - `test_uma_linha_por_item_e_nota_sem_itens`: XML com 2 itens → 2 linhas com mesmo NF/valor; nota de carga inicial → 1 linha com descrição None.
  - `test_periodo_invertido_recusa`.
  - `test_xlsx_guarda_chave_e_cnpj_como_texto`: abre o bytes com `openpyxl.load_workbook(BytesIO(...))`; aba "Planilha 3"; cabeçalho exato; célula CHAVE == chave de 44 dígitos (str) e CNPJ com zero à esquerda preservado (usar emitente fictício `"01222333000181"`); DATA ENTRADA é `datetime`.
  - `test_nome_arquivo`.
  - `test_tela_exportar(web)`: ADMIN GET `/admin/exportar/arquivo?...` → 200, content-type xlsx, `Content-Disposition` contém `Embalagens%20Man`; período sem notas → página com "Nenhuma nota encontrada"; EXPEDICAO → 403.
- [ ] **Step 2: Run** `.venv\Scripts\python -m pytest tests/test_exportar.py -q` — Expected: FAIL.
- [ ] **Step 3: Implement** `app/exportar.py`, rotas, tela, aba, `requirements.txt`.
- [ ] **Step 4: Run** `.venv\Scripts\python -m pytest -q` — Expected: tudo PASS.
- [ ] **Step 5: (sem commit)**

### Task 5: Fechamento (versão, README, exe, conferência)

**Files:**
- Modify: `app/versao.py` (`0.3.0`), `README.md`, `scripts/gerar_exe.ps1` (só se o exe não achar o openpyxl)

- [ ] **Step 1:** README: seções curtas para Admin → Exportar, Admin → Fornecedores (inclui cadastro pela Expedição), Admin principal e `SistemaCross.exe redefinir-senha --login admin`.
- [ ] **Step 2:** `powershell -ExecutionPolicy Bypass -File scripts\gerar_exe.ps1` — Expected: testes passam e `dist\SistemaCross.exe` gerado.
- [ ] **Step 3:** Rodar o exe numa pasta do scratchpad (porta 8001, `cross.ini` próprio), criar admin pela CLI, entrar e baixar um Excel vazio→aviso e um com nota (seed fictício) — Expected: arquivo abre e tem a aba "Planilha 3". Encerrar o exe.
- [ ] **Step 4:** `C:\Users\erik.freitas\.local\bin\graphify.exe update .`
- [ ] **Step 5: (sem commit — aguardar "Salvar versão")**
