# Controle de Notas do Cross — Plano de Implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Sistema web interno em que o Gate cadastra NF-e por XML ("Em Cross"), a Expedição bipa as chaves num carregamento ("Expedido") e o motorista assina o recibo num tablet.

**Architecture:** Aplicação FastAPI com páginas renderizadas no servidor (Jinja2) e dois scripts pequenos em JavaScript (bipagem e quadro de assinatura). As regras de negócio ficam em módulos Python puros (`app/*.py`), que recebem uma conexão SQLite e são testados sem a camada web. A camada web (`app/web/`) só valida o perfil, chama esses módulos e renderiza as páginas.

**Tech Stack:** Python 3.13, FastAPI, Uvicorn, Jinja2, python-multipart, itsdangerous (sessão), defusedxml, fpdf2 (PDF), sqlite3 (stdlib), pytest, httpx (TestClient), pypdf (só nos testes).

**Spec:** `docs/2026-11-27-controle-cross-design.md`

## Global Constraints

- **Proibido fazer commit, push, tag ou release.** Isso vale também para subagentes. Só acontece quando o usuário disser "Salvar versão". Nos passos "Sem commit", apenas siga para o próximo.
- Chave de acesso e CNPJ/CPF sempre como **texto** (TEXT no banco, `str` no Python). Nunca converter para int.
- "Fornecedor" é o campo **digitado à mão** no carregamento. O nome que vem do XML (`emit/xNome`) aparece na interface e no recibo como **"Emitente"**.
- Status da nota: `EM_CROSS` → exibido "Em Cross" · `EXPEDIDO` → "Expedido".
- Status do carregamento: `ABERTO` "Aberto" · `AGUARDANDO_ASSINATURA` "Aguardando assinatura" · `ASSINADO` "Assinado" · `CANCELADO` "Cancelado". O tipo de assinatura é `TABLET` ou `PAPEL` (este último exibido "Assinado em papel").
- Perfis (código → nome na tela): `LANCAR` "Lançar" (usado pelo Gate), `EXPEDICAO` "Expedição", `TABLET` "Tablet", `ADMIN` "Admin". Cada usuário tem um perfil só. Um setor nunca vê nem acessa as telas de ação do outro.
- O XML é sempre lido com `defusedxml`, nunca com `xml.etree` direto.
- Banco e arquivos ficam em `CROSS_DATA_DIR`, que **não** pode ser pasta do OneDrive. O backup vai para `CROSS_BACKUP_DIR`, que é a pasta do OneDrive.
- Datas e horas no horário local da máquina. Gravar em ISO `YYYY-MM-DDTHH:MM:SS` e exibir `dd/mm/aaaa HH:MM`.
- Toda a interface em português do Brasil, seguindo a identidade visual TCM (skill `design-tcm:design-tcm`).
- Testes nunca usam dados reais de clientes. Os XMLs de teste são gerados por `tests/conftest.py`.
- Todos os comandos rodam na raiz do projeto com o venv: `.venv\Scripts\python -m pytest ...`.

## Review Focus

1. **Leitor que manda espaços, quebra de linha ou prefixo "NFe" junto com a chave.** A bipagem deve funcionar. `normalizar_chave` deixa só os dígitos (teste na Task 1).
2. **Mesma nota bipada em dois carregamentos abertos ao mesmo tempo** (duas pessoas na expedição). Só o primeiro aceita, com um UPDATE condicional `WHERE status='EM_CROSS'`, e o segundo recebe a mensagem de "já expedida" (teste na Task 5).
3. **XML com BOM, `encoding="ISO-8859-1"` ou sem o envelope `nfeProc`.** Deve ser lido normalmente. Um XML com entidades maliciosas (billion laughs) ou um PDF renomeado para `.xml` vira "erro", e os demais arquivos do envio são cadastrados mesmo assim (testes na Task 2 e na Task 4).
4. **Duplo toque em "Confirmar assinatura" ou assinatura em branco.** A segunda chamada falha sem estragar a primeira, e um PNG vazio ou inválido é recusado (teste na Task 6).
5. **Nota da carga inicial cujo XML chega depois.** Ela é completada sem mudar status nem carregamento, mesmo se já tiver sido expedida (teste na Task 4).

---

## Estrutura de arquivos

```
requirements.txt          dependências fixas
pytest.ini                configuração do pytest
README.md                 instalar, rodar, criar admin, agendar backup
app/
  __init__.py
  erros.py                ErroNegocio e subclasses
  chave.py                normalização, DV e dados da chave de 44 dígitos
  nfe_xml.py              leitura do XML da NF-e -> NotaXML
  db.py                   conexão e schema SQLite
  armazem.py              gravação de arquivos (xml, assinaturas, recibos, anexos)
  usuarios.py             usuários, senhas e perfis
  notas.py                cadastro por XML, carga inicial e consultas de notas
  carregamentos.py        ciclo de vida do carregamento, assinatura e estorno
  recibo.py               PDF do recibo
  backup.py               cópia consistente para a pasta do OneDrive
  config.py               Config a partir de variáveis de ambiente
  cli.py                  criar-usuario, backup
  web/
    __init__.py
    main.py               create_app(config)
    auth.py               sessão, login e checagem de perfil
    formato.py            filtros Jinja (datas, CNPJ, chave, status)
    rotas_lancar.py         envio de XML
    rotas_admin.py        carga inicial, usuários, estorno
    rotas_expedicao.py    carregamentos e bipagem
    rotas_tablet.py       fila e assinatura
    rotas_consulta.py     Em Cross, notas, carregamentos, recibo
    templates/            base.html + uma página por tela
    static/               app.css, bip.js, assinatura.js, logo
tests/
  conftest.py             fixtures: conn, armazem, usuários, fazer_xml_nfe, client
  test_chave.py  test_nfe_xml.py  test_usuarios.py  test_notas.py
  test_carregamentos.py  test_assinatura.py  test_recibo.py  test_backup.py
  test_web_auth.py  test_web_lancar_consulta.py  test_web_expedicao.py  test_web_tablet.py
```

---

### Task 1: Projeto e chave de acesso

**Files:**
- Create: `requirements.txt`, `pytest.ini`, `app/__init__.py`, `app/erros.py`, `app/chave.py`
- Test: `tests/test_chave.py`

**Interfaces:**
- Produces:
  - `app.erros`: `class ErroNegocio(Exception)` (a mensagem é o texto mostrado ao usuário); `class ChaveInvalida(ErroNegocio)`; `class XMLInvalido(ErroNegocio)`.
  - `app.chave.normalizar_chave(texto: str) -> str`: retorna só os dígitos.
  - `app.chave.calcular_dv(chave43: str) -> int`
  - `app.chave.validar_chave(chave: str) -> None`: levanta `ChaveInvalida`.
  - `@dataclass(frozen=True) DadosChave(uf: str, ano_mes: str, cnpj_emitente: str, modelo: str, serie: int, numero: int)`
  - `app.chave.dados_da_chave(chave: str) -> DadosChave`
  - `app.chave.formatar_chave(chave: str) -> str`: blocos de 4 separados por espaço.

- [ ] **Step 1: Criar o venv e as dependências**

`requirements.txt`, com as versões mais recentes estáveis no momento da execução, fixadas com `==`: fastapi, uvicorn, jinja2, python-multipart, itsdangerous, defusedxml, fpdf2, pytest, httpx, pypdf.
`pytest.ini`: `[pytest]` com `testpaths = tests` e `pythonpath = .`.

Run: `python -m venv .venv` e depois `.venv\Scripts\pip install -r requirements.txt`
Expected: instalação sem erro.

- [ ] **Step 2: Escrever os testes que falham**

```python
from app.chave import normalizar_chave, calcular_dv, validar_chave, dados_da_chave, formatar_chave
from app.erros import ChaveInvalida
import pytest

BASE43 = "3526111122233300018155001000012345100000001"   # 35|2611|11222333000181|55|001|000012345|1|00000001

def chave_valida():
    return BASE43 + "8"

def test_normaliza_espacos_quebras_e_prefixo():
    c = chave_valida()
    assert normalizar_chave(f"  NFe{c[:20]} {c[20:]}\r\n") == c

def test_dv_regra_mod11():
    # pesos 2..9 da direita para a esquerda; resto 0 ou 1 -> DV 0
    assert calcular_dv("0" * 43) == 0
    assert calcular_dv("1" * 43) == 2   # soma 229, resto 9 -> 11-9
    assert calcular_dv(BASE43) == 8

def test_tamanho_errado():
    with pytest.raises(ChaveInvalida, match="Chave inválida: deve ter 44 dígitos."):
        validar_chave("123")

def test_dv_errado():
    c = chave_valida()
    errada = c[:43] + str((int(c[43]) + 1) % 10)
    with pytest.raises(ChaveInvalida, match="Chave inválida: dígito verificador não confere."):
        validar_chave(errada)

def test_dados_da_chave():
    d = dados_da_chave(chave_valida())
    assert d.uf == "35" and d.ano_mes == "2611" and d.cnpj_emitente == "11222333000181"
    assert d.modelo == "55" and d.serie == 1 and d.numero == 12345

def test_formatar():
    assert formatar_chave(chave_valida()).count(" ") == 10
```

- [ ] **Step 3: Implementar `app/erros.py` e `app/chave.py`**

DV: some cada dígito dos 43 multiplicado pelos pesos 2,3,4,5,6,7,8,9, que se repetem da direita para a esquerda. `resto = soma % 11`. `dv = 0 if resto < 2 else 11 - resto`.
Layout da chave: `cUF[0:2] AAMM[2:6] CNPJ[6:20] mod[20:22] serie[22:25] nNF[25:34] tpEmis[34] cNF[35:43] DV[43]`.
`validar_chave` primeiro checa se são 44 dígitos e depois o DV, com as mensagens exatas dos testes.

- [ ] **Step 4: Rodar os testes**

Run: `.venv\Scripts\python -m pytest tests/test_chave.py -v`
Expected: PASS (6 testes)

`tests/conftest.py` deve calcular o DV com `app.chave.calcular_dv`, e não com valores fixos.

- [ ] **Step 5: Sem commit** (regra do usuário).

---

### Task 2: Leitura do XML da NF-e

**Files:**
- Create: `app/nfe_xml.py`, `tests/conftest.py` (só `fazer_xml_nfe` por enquanto)
- Test: `tests/test_nfe_xml.py`

**Interfaces:**
- Consumes: `normalizar_chave`, `validar_chave`, `calcular_dv`, `XMLInvalido`, `ChaveInvalida`.
- Produces:
  - `@dataclass ItemNota(codigo: str, descricao: str, quantidade: float, unidade: str)`
  - `@dataclass NotaXML(chave: str, numero: int, serie: int, emissao: str | None, autorizacao: str | None, emit_cnpj: str, emit_nome: str, dest_doc: str, dest_nome: str, valor_total: float, itens: list[ItemNota])`
  - `app.nfe_xml.parse_nfe(conteudo: bytes) -> NotaXML`: levanta `XMLInvalido("Arquivo não é uma NF-e válida.")` ou `ChaveInvalida`.
  - fixture helper em `tests/conftest.py`: `fazer_xml_nfe(numero=12345, serie=1, cnpj_emit="11222333000181", nome_emit="ACME EMBALAGENS LTDA", itens=(("EMB-01","CAIXA PAPELAO",10.0,"UN"),), valor=150.0, com_protocolo=True, encoding="UTF-8", bom=False) -> tuple[str, bytes]`. Retorna `(chave, xml)`. A chave é montada com o layout da Task 1 (`"35"+"2611"+cnpj+"55"+serie:03+numero:09+"1"+"00000001"+dv`). Com protocolo, gera `<nfeProc><NFe>…</NFe><protNFe><infProt><chNFe/><dhRecbto>2026-11-20T10:15:30-03:00</dhRecbto>`. Sem protocolo, gera só `<NFe>`. Namespace `http://www.portalfiscal.inf.br/nfe`. `infNFe Id="NFe"+chave`. `ide/dhEmi` = `2026-11-19T08:00:00-03:00`. `dest` com CNPJ `99888777000166` e nome `TCM LOGISTICA`.

- [ ] **Step 1: Escrever os testes que falham**

```python
def test_le_nfe_com_protocolo(): ...
    # chave, numero 12345, serie 1, emit_cnpj "11222333000181" (str), emit_nome,
    # dest_doc "99888777000166", valor_total 150.0, autorizacao começa com "2026-11-20T10:15:30",
    # itens == [ItemNota("EMB-01","CAIXA PAPELAO",10.0,"UN")]
def test_le_nfe_sem_protocolo_usa_id(): ...        # autorizacao is None, chave vem do Id
def test_varios_itens(): ...                         # 3 itens na ordem do XML
def test_iso_8859_1_e_bom(): ...                     # encoding="ISO-8859-1", nome_emit "AÇÃO EMBALAGENS", bom=True
def test_nao_e_nfe(): ...                            # b"%PDF-1.4 ..." -> XMLInvalido
def test_xml_de_outro_tipo(): ...                    # b"<a/>" -> XMLInvalido
def test_billion_laughs(): ...                       # DOCTYPE com entidades -> XMLInvalido
def test_cnpj_com_zero_a_esquerda(): ...             # cnpj_emit "01222333000181" -> emit_cnpj == "01222333000181"
def test_dest_cpf(): ...                             # dest com <CPF> -> dest_doc é o CPF
```

Cada teste monta o XML com `fazer_xml_nfe` (ou bytes literais nos casos inválidos) e verifica os campos indicados.

- [ ] **Step 2: Rodar e ver falhar**

Run: `.venv\Scripts\python -m pytest tests/test_nfe_xml.py -v`
Expected: FAIL (`ModuleNotFoundError: app.nfe_xml`)

- [ ] **Step 3: Implementar `parse_nfe`**

Use `defusedxml.ElementTree.fromstring`. Qualquer exceção de parse, incluindo `DTDForbidden`/`EntitiesForbidden`, vira `XMLInvalido`. A raiz pode ser `nfeProc` ou `NFe`. Se não houver `infNFe`, também é `XMLInvalido`. A chave é `protNFe/infProt/chNFe` ou, se não houver, `infNFe@Id` sem o prefixo `NFe`, sempre normalizada e validada. Quantidade vem de `qCom` e unidade de `uCom`. O documento do destinatário é `dest/CNPJ` ou, se não houver, `dest/CPF` (ou `""`).

- [ ] **Step 4: Rodar os testes**

Run: `.venv\Scripts\python -m pytest tests/test_nfe_xml.py -v`
Expected: PASS (9 testes)

- [ ] **Step 5: Sem commit.**

---

### Task 3: Banco, armazém de arquivos e usuários

**Files:**
- Create: `app/db.py`, `app/armazem.py`, `app/usuarios.py`
- Modify: `tests/conftest.py` (fixtures `conn`, `armazem`, `usuarios`)
- Test: `tests/test_usuarios.py`

**Interfaces:**
- Produces:
  - `app.db.conectar(caminho: Path | str) -> sqlite3.Connection`: `row_factory=sqlite3.Row`, `PRAGMA foreign_keys=ON`, `PRAGMA journal_mode=WAL`. Aceita `":memory:"`.
  - `app.db.criar_schema(conn) -> None`: idempotente. Tabelas:
    - `usuarios(id INTEGER PK, login TEXT UNIQUE NOT NULL, nome TEXT NOT NULL, senha_hash TEXT NOT NULL, perfil TEXT NOT NULL CHECK(perfil IN ('LANCAR','EXPEDICAO','TABLET','ADMIN')), ativo INTEGER NOT NULL DEFAULT 1)`
    - `carregamentos(id INTEGER PK, fornecedor TEXT NOT NULL, motorista TEXT NOT NULL, placa TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('ABERTO','AGUARDANDO_ASSINATURA','ASSINADO','CANCELADO')), assinatura_tipo TEXT CHECK(assinatura_tipo IN ('TABLET','PAPEL')), aberto_em TEXT NOT NULL, aberto_por INTEGER NOT NULL REFERENCES usuarios, fechado_em TEXT, assinado_em TEXT, assinado_registrado_por INTEGER REFERENCES usuarios, assinatura_path TEXT, recibo_path TEXT, anexo_path TEXT, cancelado_em TEXT, cancelado_por INTEGER REFERENCES usuarios, cancelado_motivo TEXT)`. O número exibido do carregamento é o `id`, formatado com 4 dígitos.
    - `notas(id INTEGER PK, chave TEXT UNIQUE NOT NULL, numero INTEGER NOT NULL, serie INTEGER NOT NULL, emissao TEXT, autorizacao TEXT, emit_cnpj TEXT NOT NULL, emit_nome TEXT NOT NULL DEFAULT '', dest_doc TEXT NOT NULL DEFAULT '', dest_nome TEXT NOT NULL DEFAULT '', valor_total REAL, origem TEXT NOT NULL CHECK(origem IN ('XML','CARGA_INICIAL')), xml_path TEXT, status TEXT NOT NULL CHECK(status IN ('EM_CROSS','EXPEDIDO')), entrada_em TEXT NOT NULL, entrada_por INTEGER NOT NULL REFERENCES usuarios, carregamento_id INTEGER REFERENCES carregamentos, bipada_em TEXT, bipada_por INTEGER REFERENCES usuarios)`
    - `itens(id INTEGER PK, nota_id INTEGER NOT NULL REFERENCES notas ON DELETE CASCADE, codigo TEXT, descricao TEXT, quantidade REAL, unidade TEXT)`
    - `estornos(id INTEGER PK, carregamento_id INTEGER NOT NULL REFERENCES carregamentos, nota_id INTEGER NOT NULL REFERENCES notas, motivo TEXT NOT NULL, por INTEGER NOT NULL REFERENCES usuarios, em TEXT NOT NULL)`
  - `app.armazem.Armazem(base: Path)` com `salvar(categoria: Literal['xml','assinaturas','recibos','anexos'], nome: str, conteudo: bytes, quando: datetime) -> str`. Grava em `base/categoria/AAAA/MM/nome`. Se o nome já existir, acrescenta `-1`, `-2` etc. O nome é sanitizado, ficando só com `[A-Za-z0-9._-]`. Retorna o caminho relativo com `/`. Também tem `abrir(caminho_relativo: str) -> bytes` e `caminho_absoluto(rel) -> Path`.
  - `app.usuarios`: `PERFIS`, `hash_senha(senha: str) -> str` (scrypt da stdlib, formato `scrypt$<salt_hex>$<hash_hex>`), `conferir_senha(senha, hash_) -> bool`, `criar_usuario(conn, login, nome, senha, perfil) -> int` (levanta `ErroNegocio("Login já existe.")` ou `ErroNegocio("Perfil inválido.")`), `autenticar(conn, login, senha) -> sqlite3.Row | None` (usuário inativo retorna `None`), `listar_usuarios(conn) -> list[Row]`, `definir_ativo(conn, usuario_id, ativo: bool)`, `alterar_senha(conn, usuario_id, nova)`.
  - fixtures em `conftest.py`: `conn` (memória com schema), `armazem` (`Armazem(tmp_path/"arquivos")`), `ids` (dict com um usuário de cada perfil: `{"lancar":…, "expedicao":…, "tablet":…, "admin":…}`, todos com a senha `"senha-teste"`).

- [ ] **Step 1: Testes que falham**

```python
def test_criar_e_autenticar(conn): ...          # autenticar("ana","s3nha") -> Row com perfil "LANCAR"
def test_senha_errada(conn): ...                # -> None
def test_inativo_nao_autentica(conn): ...
def test_login_duplicado(conn): ...             # ErroNegocio "Login já existe."
def test_perfil_invalido(conn): ...             # ErroNegocio "Perfil inválido."
def test_hash_nao_guarda_senha(conn): ...       # "s3nha" not in senha_hash
def test_armazem_nome_repetido(armazem): ...    # duas gravações "a.xml" -> caminhos diferentes, ambos com conteúdo
def test_armazem_sanitiza(armazem): ...         # nome "../x y.xml" -> fica dentro de base
def test_schema_idempotente(conn): ...          # criar_schema 2x sem erro
```

- [ ] **Step 2: Rodar e ver falhar**: `.venv\Scripts\python -m pytest tests/test_usuarios.py -v` → FAIL
- [ ] **Step 3: Implementar `db.py`, `armazem.py`, `usuarios.py`** conforme Interfaces.
- [ ] **Step 4: Rodar os testes**: mesmo comando → PASS (9)
- [ ] **Step 5: Sem commit.**

---

### Task 4: Cadastro de notas (Gate e carga inicial) e consultas

**Files:**
- Create: `app/notas.py`
- Test: `tests/test_notas.py`

**Interfaces:**
- Consumes: `parse_nfe`, `NotaXML`, `normalizar_chave`, `validar_chave`, `dados_da_chave`, `Armazem`, `ErroNegocio`.
- Produces:
  - `@dataclass ResultadoArquivo(arquivo: str, situacao: Literal['cadastrada','duplicada','completada','erro'], mensagem: str)`
  - `cadastrar_xmls(conn, armazem, arquivos: list[tuple[str, bytes]], usuario_id: int, agora: datetime | None = None) -> list[ResultadoArquivo]`. Processa um arquivo por vez, cada um na sua transação, e o erro de um não afeta os outros. Mensagens:
    - cadastrada: `"NF {numero} cadastrada."`
    - duplicada: `"NF {numero} já cadastrada."`
    - completada: `"NF {numero}: dados completados (nota da carga inicial)."`. Atualiza os dados, troca `origem` para `XML`, grava `xml_path` e substitui os itens. **Não** altera `status`, `carregamento_id` nem `entrada_*`.
    - erro: a mensagem da exceção `ErroNegocio`.
    - O XML original é salvo como `armazem.salvar("xml", f"{chave}.xml", …)`.
  - `carga_inicial(conn, texto: str, usuario_id: int, agora=None) -> list[ResultadoArquivo]`. Cada linha não vazia é uma chave (normalizada). Válida e nova: cria nota `origem='CARGA_INICIAL'`, `status='EM_CROSS'`, com `numero`, `serie` e `emit_cnpj` da chave e `emit_nome=''`, e a mensagem é `"NF {numero} cadastrada (sem XML)."`. Já existente: `duplicada` com `"NF {numero} já cadastrada."`. Inválida: `erro` com a mensagem de `ChaveInvalida`. `arquivo` = a linha original sem espaços nas pontas.
  - `listar_em_cross(conn, hoje: date, busca: str = "") -> list[dict]`. Retorna as notas `EM_CROSS` com as chaves `id, chave, numero, emit_nome, emit_cnpj, origem, entrada_em, dias_parada`, ordenadas por `entrada_em` crescente. `busca` filtra por número exato, chave normalizada exata ou `emit_nome LIKE %busca%` (sem diferenciar maiúsculas).
  - `buscar_notas(conn, termo: str) -> list[sqlite3.Row]`: mesmo filtro, em qualquer status, no máximo 200 resultados, mais recentes primeiro.
  - `obter_nota(conn, nota_id: int) -> dict | None`: colunas da nota mais `itens: list[dict]`, `carregamento: dict | None` (id, fornecedor, motorista, placa, status) e `estornos: list[dict]`.

- [ ] **Step 1: Testes que falham**

```python
def test_cadastra_xml(conn, armazem, ids): ...
    # situacao "cadastrada", status EM_CROSS, origem XML, 1 item, arquivo salvo e legível via armazem.abrir
def test_duplicado_ignorado(conn, armazem, ids): ...       # 2º envio -> "duplicada"; COUNT(notas)=1
def test_lote_misto_continua(conn, armazem, ids): ...
    # [válido, b"%PDF", billion laughs, válido2] -> ["cadastrada","erro","erro","cadastrada"]
def test_carga_inicial(conn, ids): ...
    # texto com 2 chaves válidas + 1 inválida + linha em branco -> 3 resultados; emit_nome == ""
def test_carga_inicial_depois_xml_completa(conn, armazem, ids): ...
    # carga_inicial(chave); depois cadastrar_xmls(xml da mesma chave) -> "completada"; emit_nome preenchido; origem XML
def test_completa_sem_mudar_status(conn, armazem, ids): ...
    # nota da carga inicial com status EXPEDIDO e carregamento_id=X (via UPDATE direto) -> após completar continua EXPEDIDO/X
def test_listar_em_cross_dias_e_ordem(conn, armazem, ids): ...
    # entradas em 2026-11-20 e 2026-11-25, hoje=2026-11-27 -> dias [7, 2], mais antiga primeiro
def test_busca_por_numero_chave_emitente(conn, armazem, ids): ...
def test_obter_nota_com_itens(conn, armazem, ids): ...
```

- [ ] **Step 2: Rodar e ver falhar**: `.venv\Scripts\python -m pytest tests/test_notas.py -v` → FAIL
- [ ] **Step 3: Implementar `app/notas.py`** conforme Interfaces.
- [ ] **Step 4: Rodar os testes** → PASS (9)
- [ ] **Step 5: Sem commit.**

---

### Task 5: Carregamento: abrir, bipar, remover, fechar, reabrir, cancelar

**Files:**
- Create: `app/carregamentos.py`
- Test: `tests/test_carregamentos.py`

**Interfaces:**
- Consumes: `normalizar_chave`, `validar_chave`, `ErroNegocio`.
- Produces (todas levantam `ErroNegocio` com as mensagens exatas abaixo):
  - `abrir(conn, fornecedor: str, motorista: str, placa: str, usuario_id: int, agora=None) -> int`. Faz `strip` nos três campos, e a placa fica em maiúsculas sem espaços nem hífen. Se algum ficar vazio: `"Preencha fornecedor, motorista e placa."`.
  - `bipar(conn, carregamento_id: int, texto_chave: str, usuario_id: int, agora=None) -> dict`. Retorna `{id, numero, emit_nome, emit_cnpj, chave, bipada_em}`. Ordem das checagens:
    1. Carregamento diferente de `ABERTO`: `"Carregamento não está aberto."`
    2. Chave normalizada e validada: mensagens de `ChaveInvalida`.
    3. Nota não existe: `"Nota não cadastrada no Cross."`
    4. Nota já está neste carregamento: `"NF {numero} já está neste carregamento."`
    5. Nota `EXPEDIDO` em outro carregamento: `"NF {numero} já expedida no carregamento {cid:04d} em {dd/mm HH:MM}."`
    6. Senão, faz `UPDATE notas SET status='EXPEDIDO', carregamento_id=?, bipada_em=?, bipada_por=? WHERE id=? AND status='EM_CROSS'`. Se `rowcount == 0`, relê a nota e aplica a regra 5.
  - `remover_nota(conn, carregamento_id, nota_id) -> None`. Exige `ABERTO`. Nota fora do carregamento: `"Nota não está neste carregamento."`. Volta a nota para `EM_CROSS` e limpa `carregamento_id`, `bipada_em` e `bipada_por`.
  - `fechar(conn, carregamento_id, agora=None)`. Exige `ABERTO`. Sem notas: `"Bipe pelo menos uma nota antes de fechar."`. Passa para `AGUARDANDO_ASSINATURA` e grava `fechado_em`.
  - `reabrir(conn, carregamento_id)`. Exige `AGUARDANDO_ASSINATURA` (senão `"Só é possível reabrir um carregamento aguardando assinatura."`). Passa para `ABERTO` e limpa `fechado_em`.
  - `cancelar(conn, carregamento_id, motivo: str, usuario_id, agora=None)`. Exige `ABERTO` ou `AGUARDANDO_ASSINATURA` (senão `"Este carregamento não pode ser cancelado."`). Motivo vazio: `"Informe o motivo."`. Todas as notas voltam para `EM_CROSS`, como em `remover_nota`. Grava os campos `cancelado_*`.
  - `obter(conn, carregamento_id) -> dict | None`: colunas mais `notas: list[dict]` (ordem de bipagem; chaves `id, numero, chave, emit_nome, emit_cnpj, bipada_em`) e `estornos: list[dict]` (com `numero` da nota).
  - `listar(conn, status: str | None = None, busca: str = "") -> list[dict]`: inclui `total_notas`, mais recentes primeiro. `busca` usa LIKE em fornecedor, motorista e placa.
  - `fornecedores_usados(conn) -> list[str]`: distintos, em ordem alfabética.

- [ ] **Step 1: Testes que falham**

```python
def test_abrir_normaliza_placa(conn, ids): ...             # " abc-1d23 " -> "ABC1D23"
def test_abrir_campo_vazio(conn, ids): ...
def test_bipar_ok_vira_expedido(conn, armazem, ids): ...   # status EXPEDIDO, bipada_em = agora fixado
def test_bipar_chave_com_lixo_do_leitor(conn, armazem, ids): ...  # f" {chave}\r\n" funciona
def test_bipar_inexistente(conn, ids): ...
def test_bipar_duas_vezes_mesmo(conn, armazem, ids): ...  # "NF 12345 já está neste carregamento."
def test_bipar_em_outro_carregamento(conn, armazem, ids): ...
    # c1 e c2 abertos; bipa em c1 às 2026-11-26 14:10; bipa em c2 ->
    # "NF 12345 já expedida no carregamento 0001 em 26/11 14:10."
def test_bipar_carregamento_fechado(conn, armazem, ids): ...
def test_remover_volta_em_cross(conn, armazem, ids): ...
def test_fechar_vazio(conn, ids): ...
def test_fechar_reabrir_fechar(conn, armazem, ids): ...
def test_cancelar_devolve_notas(conn, armazem, ids): ...  # notas EM_CROSS, status CANCELADO, motivo gravado
def test_cancelar_sem_motivo(conn, ids): ...
def test_fornecedores_usados(conn, ids): ...
```

- [ ] **Step 2: Rodar e ver falhar**: `.venv\Scripts\python -m pytest tests/test_carregamentos.py -v` → FAIL
- [ ] **Step 3: Implementar** conforme Interfaces. Cada função de escrita roda dentro de `with conn:`.
- [ ] **Step 4: Rodar os testes** → PASS (14)
- [ ] **Step 5: Sem commit.**

---

### Task 6: Recibo em PDF, assinatura (tablet e papel) e estorno

**Files:**
- Create: `app/recibo.py`
- Modify: `app/carregamentos.py` (acrescentar funções)
- Test: `tests/test_recibo.py`, `tests/test_assinatura.py`

**Interfaces:**
- Consumes: `obter`, `Armazem`, `formatar_chave`.
- Produces:
  - `app.recibo.gerar_recibo_pdf(carregamento: dict, assinatura_png: bytes | None, assinado_em: str | None) -> bytes`. Usa fpdf2, A4 retrato e a fonte DejaVu ou outra TTF com acentos, incluída em `app/web/static/fonts/`. Conteúdo, em ordem:
    1. `"RECIBO DE CARREGAMENTO Nº {id:04d}"` e a data/hora de fechamento `dd/mm/aaaa HH:MM`
    2. `"Fornecedor: {fornecedor}"`, `"Motorista: {motorista}"`, `"Placa: {placa}"`
    3. Tabela `NF | Emitente | Chave de acesso` com `formatar_chave`. Se `emit_nome` estiver vazio, usa o CNPJ formatado `00.000.000/0000-00`.
    4. `"Total de notas: {n}"`
    5. Com assinatura: a imagem e `"Assinado em: dd/mm/aaaa HH:MM"`. Sem assinatura: `"Assinatura do motorista: ______________________________"`.
    - Logo TCM no cabeçalho, se `app/web/static/logo-tcm.png` existir.
  - em `app/carregamentos.py`:
    - `assinar_tablet(conn, armazem, carregamento_id, png: bytes, agora=None) -> None`. Exige `AGUARDANDO_ASSINATURA` (senão `"Este carregamento não está aguardando assinatura."`). O PNG precisa começar com `b"\x89PNG\r\n\x1a\n"` e ter pelo menos 1000 bytes (senão `"Assinatura vazia ou inválida."`). Salva `assinaturas/{id:04d}.png`, gera o PDF e salva `recibos/recibo-{id:04d}.pdf`. Depois `status='ASSINADO'`, `assinatura_tipo='TABLET'` e `assinado_em`. A checagem de status e a gravação ficam na mesma transação, com `UPDATE … WHERE status='AGUARDANDO_ASSINATURA'`. Se `rowcount == 0`, levanta o erro de status.
    - `assinar_papel(conn, armazem, carregamento_id, nome_arquivo: str, anexo: bytes, usuario_id, agora=None) -> None`. Mesmo status exigido. A extensão deve ser `.jpg/.jpeg/.png/.pdf` (sem diferenciar maiúsculas) e o arquivo não pode estar vazio (senão `"Anexe a foto ou o scan do recibo assinado (JPG, PNG ou PDF)."`). Salva em `anexos/`, com `assinatura_tipo='PAPEL'`, `anexo_path` e `assinado_registrado_por`.
    - `recibo_para_imprimir(conn, carregamento_id) -> bytes`: PDF sem assinatura, só para `AGUARDANDO_ASSINATURA` ou `ABERTO`.
    - `estornar(conn, carregamento_id, nota_id, motivo, usuario_id, agora=None) -> None`. Exige `ASSINADO` (senão `"Antes da assinatura, reabra o carregamento para corrigir."`). Motivo vazio: `"Informe o motivo."`. Nota fora do carregamento: `"Nota não está neste carregamento."`. Volta a nota para `EM_CROSS`, limpa os campos da bipagem e insere em `estornos`. Não toca em `recibo_path`.

- [ ] **Step 1: Testes que falham**

```python
# test_recibo.py (texto extraído com pypdf)
def test_recibo_contem_cabecalho_e_notas(): ...    # "RECIBO DE CARREGAMENTO Nº 0007", "Fornecedor: EMBALA SUL", "Placa: ABC1D23", "Total de notas: 2"
def test_recibo_emitente_vazio_mostra_cnpj(): ...  # "11.222.333/0001-81"
def test_recibo_sem_assinatura_tem_linha(): ...    # "Assinatura do motorista:"
def test_recibo_com_assinatura(): ...              # "Assinado em: 27/11/2026 14:35"
def test_acentos(): ...                            # fornecedor "AÇÚCAR & CIA" sai legível

# test_assinatura.py — png_valido gerado com zlib/struct, 200x80 com traços, >1000 bytes
def test_assinar_tablet(conn, armazem, ids): ...   # ASSINADO/TABLET, recibo_path existe e abre como PDF
def test_assinar_duas_vezes(conn, armazem, ids): ...  # 2ª -> ErroNegocio; recibo_path inalterado
def test_assinatura_vazia(conn, armazem, ids): ... # b"" e PNG < 1000 bytes -> "Assinatura vazia ou inválida."
def test_assinar_aberto_falha(conn, armazem, ids): ...
def test_assinar_papel_exige_anexo(conn, armazem, ids): ...   # b"" e ".txt" -> mensagem; ".JPG" ok -> PAPEL
def test_estorno_depois_assinado(conn, armazem, ids): ...
    # nota volta EM_CROSS; estornos tem 1 linha; bytes do recibo inalterados; obter() lista o estorno
def test_estorno_antes_de_assinar(conn, armazem, ids): ...    # mensagem "Antes da assinatura, reabra…"
def test_recibo_para_imprimir(conn, armazem, ids): ...        # PDF com "Assinatura do motorista:"
```

- [ ] **Step 2: Rodar e ver falhar**: `.venv\Scripts\python -m pytest tests/test_recibo.py tests/test_assinatura.py -v` → FAIL
- [ ] **Step 3: Implementar `app/recibo.py` e as funções novas** conforme Interfaces. Baixar a fonte DejaVuSans.ttf (licença livre) para `app/web/static/fonts/`.
- [ ] **Step 4: Rodar os testes** → PASS (13)
- [ ] **Step 5: Sem commit.**

---

### Task 7: Backup, configuração e linha de comando

**Files:**
- Create: `app/backup.py`, `app/config.py`, `app/cli.py`
- Test: `tests/test_backup.py`

**Interfaces:**
- Produces:
  - `@dataclass Config(data_dir: Path, backup_dir: Path | None, secret_key: str)`, com `db_path` = `data_dir/"cross.sqlite3"` e `arquivos_dir` = `data_dir/"arquivos"` como propriedades. `Config.do_ambiente() -> Config` lê `CROSS_DATA_DIR` (obrigatória), `CROSS_BACKUP_DIR` (opcional) e `CROSS_SECRET_KEY` (obrigatória; se faltar, `SystemExit` com mensagem clara). Se `data_dir` contiver `OneDrive` no caminho, também `SystemExit("CROSS_DATA_DIR não pode ficar no OneDrive; use CROSS_BACKUP_DIR para o backup.")`.
  - `app.backup.fazer_backup(db_path: Path, arquivos_dir: Path, destino: Path, agora: datetime, reter: int = 30) -> Path`. Usa `sqlite3.connect(db_path).backup(...)` para gerar `destino/banco/cross-AAAAMMDD-HHMMSS.sqlite3`, mantém só as `reter` cópias mais novas e copia para `destino/arquivos/` os arquivos que faltam ou têm tamanho diferente. Retorna o caminho da cópia do banco.
  - `app.cli` (`python -m app.cli`):
    - `criar-usuario --login L --nome N --perfil P`: senha por `getpass`, pedida duas vezes.
    - `backup`: usa `Config.do_ambiente()`. Sem `backup_dir`, sai com erro.
    - `init`: cria as pastas e o schema.

- [ ] **Step 1: Testes que falham**

```python
def test_backup_copia_banco_consistente(tmp_path): ...  # banco com 1 nota; cópia abre e tem 1 nota
def test_backup_retencao(tmp_path): ...                 # 32 backups com horários diferentes, reter=30 -> 30 arquivos
def test_backup_copia_arquivos_novos(tmp_path): ...     # 2ª execução só copia o arquivo novo (mtime do antigo intacto)
def test_config_recusa_onedrive(monkeypatch, tmp_path): ...
```

- [ ] **Step 2: Rodar e ver falhar**: `.venv\Scripts\python -m pytest tests/test_backup.py -v` → FAIL
- [ ] **Step 3: Implementar** conforme Interfaces.
- [ ] **Step 4: Rodar os testes** → PASS (4)
- [ ] **Step 5: Sem commit.**

---

### Task 8: Web: app, login, perfis e layout TCM

**Files:**
- Create: `app/web/__init__.py`, `app/web/main.py`, `app/web/auth.py`, `app/web/formato.py`, `app/web/templates/base.html`, `app/web/templates/login.html`, `app/web/static/app.css`
- Modify: `tests/conftest.py` (fixture `client(perfil)`)
- Test: `tests/test_web_auth.py`

**Interfaces:**
- Consumes: `Config`, `conectar`, `criar_schema`, `Armazem`, `autenticar`.
- Produces:
  - `app.web.main.create_app(config: Config) -> FastAPI`. Guarda `config`, `armazem` e um caminho de banco em `app.state`. Usa `SessionMiddleware(secret_key, same_site="lax", max_age=12h)`. Uma dependência `get_conn` abre a conexão por requisição e fecha no fim. Monta `/static`. A instância para o Uvicorn é `app.web.main:app`, criada com `create_app(Config.do_ambiente())` de forma preguiçosa (função `app_factory` + `uvicorn --factory`).
  - `app.web.auth.exigir(*perfis: str)` é uma dependência que retorna o `Row` do usuário. Sem sessão, redireciona 303 para `/login`. Perfil fora da lista (o ADMIN sempre passa) dá 403 com a página "Sem permissão".
  - Rotas: `GET /login`, `POST /login` (form `login`, `senha`; com erro mostra `"Usuário ou senha inválidos."`), `POST /sair`, `GET /`. O `GET /` redireciona por perfil: LANCAR → `/lancar`, EXPEDICAO → `/expedicao`, TABLET → `/tablet`, ADMIN → `/expedicao`.
  - `app.web.formato`: filtros Jinja `data_hora` (`dd/mm/aaaa HH:MM`), `cnpj`, `chave` (= `formatar_chave`), `status_nota`, `status_carregamento` (rótulos das Global Constraints), `num` (`{:04d}`).
  - `base.html`: cabeçalho TCM com o nome do usuário e "Sair", área de mensagens e um menu que mostra só o que o perfil pode usar:
    - LANCAR: "Lançar" · "Consultas"
    - EXPEDICAO: "Expedição" · "Consultas"
    - ADMIN: "Lançar" · "Expedição" · "Tablet" · "Consultas" · "Admin" (carga inicial e usuários)
    - TABLET: sem menu
  - O sistema sempre abre na tela de login: qualquer rota sem sessão redireciona para `/login`.
  - fixture `client(perfil)`: `TestClient(create_app(Config(tmp_path, None, "teste")))` já logado com o usuário do perfil.

- [ ] **Step 1: Invocar a skill `design-tcm:design-tcm`** e aplicar cores, fontes e logo em `app.css` e `base.html`.
- [ ] **Step 2: Testes que falham**

```python
def test_sem_login_redireciona(): ...         # GET /lancar -> 303 /login
def test_login_errado(): ...                  # contém "Usuário ou senha inválidos."
def test_login_redireciona_por_perfil(): ...  # parametrize LANCAR->/lancar, EXPEDICAO->/expedicao, TABLET->/tablet
def test_tablet_nao_acessa_lancar(): ...        # 403
def test_lancar_nao_acessa_expedicao(): ...     # LANCAR em /expedicao e POST /expedicao/carregamentos -> 403
def test_expedicao_nao_acessa_lancar(): ...     # EXPEDICAO em /lancar e POST /lancar/xml -> 403
def test_menu_por_perfil(): ...                 # LANCAR não vê link "Expedição"; EXPEDICAO não vê "Lançar"; só ADMIN vê "Admin"
def test_admin_acessa_tudo(): ...             # /lancar, /expedicao, /tablet, /admin/usuarios -> 200
def test_sair(): ...
```

- [ ] **Step 3: Rodar e ver falhar**: `.venv\Scripts\python -m pytest tests/test_web_auth.py -v` → FAIL. As rotas `/lancar`, `/expedicao`, `/tablet` e `/admin/usuarios` ainda não existem. Nesta task, crie cada uma como página simples com título, e as próximas tasks completam o conteúdo.
- [ ] **Step 4: Implementar** conforme Interfaces.
- [ ] **Step 5: Rodar os testes** → PASS
- [ ] **Step 6: Sem commit.**

---

### Task 9: Web: Gate, carga inicial, usuários e consultas

**Files:**
- Create: `app/web/rotas_lancar.py`, `app/web/rotas_admin.py`, `app/web/rotas_consulta.py`, templates `lancar.html`, `resultado_envio.html`, `carga_inicial.html`, `usuarios.html`, `em_cross.html`, `notas.html`, `nota.html`, `carregamentos.html`, `carregamento.html`
- Test: `tests/test_web_lancar_consulta.py`

**Interfaces:**
- Consumes: `cadastrar_xmls`, `carga_inicial`, `listar_em_cross`, `buscar_notas`, `obter_nota`, `carregamentos.listar/obter/estornar`, `usuarios.*`.
- Produces (rotas):
  - `GET /lancar` (LANCAR): formulário `multipart` com `<input type=file name=arquivos multiple accept=".xml">` e área de arrastar e soltar.
  - `POST /lancar/xml` (LANCAR): renderiza `resultado_envio.html` com o resumo "X cadastradas · Y duplicadas · Z completadas · W com erro" e uma tabela por arquivo. Limite de 5 MB por arquivo, e o que passar disso vira `erro` com `"Arquivo maior que 5 MB."`.
  - `GET/POST /admin/carga-inicial` (ADMIN): `<textarea name=chaves>` (aceita colar ou bipar em sequência) e o mesmo resultado.
  - `GET /admin/usuarios`, `POST /admin/usuarios` (criar), `POST /admin/usuarios/{id}/ativo`, `POST /admin/usuarios/{id}/senha` (ADMIN).
  - `GET /consulta/cross?q=` (LANCAR, EXPEDICAO): tabela NF · Emitente · Entrada · Dias parada, com a marca "sem XML" quando `origem=CARGA_INICIAL`.
  - `GET /consulta/notas?q=` e `GET /consulta/notas/{id}` (LANCAR, EXPEDICAO): detalhe com itens, status, entrada e carregamento com link.
  - `GET /consulta/carregamentos?q=&status=` e `GET /consulta/carregamentos/{id}` (LANCAR, EXPEDICAO): o detalhe mostra os estornos e o link do recibo. O ADMIN vê, por nota, o formulário `POST /carregamentos/{id}/estornar` (campos `nota_id`, `motivo`).
  - `GET /carregamentos/{id}/recibo` (LANCAR, EXPEDICAO): `ASSINADO/TABLET` devolve o PDF salvo; `ASSINADO/PAPEL` devolve o anexo com o content-type certo; `ABERTO/AGUARDANDO_ASSINATURA` devolve `recibo_para_imprimir`; `CANCELADO` dá 404.
  - Erros de negócio aparecem como mensagem vermelha na própria página, nunca como página de erro 500.

- [ ] **Step 1: Testes que falham**

```python
def test_envio_varios_xml(client): ...           # 2 válidos + 1 inválido -> página com "2 cadastradas" e "1 com erro"
def test_envio_arquivo_grande(client): ...       # 6 MB -> "Arquivo maior que 5 MB."
def test_carga_inicial_somente_admin(client): ...# LANCAR -> 403; ADMIN -> resultado
def test_em_cross_lista_dias(client): ...
def test_detalhe_nota(client): ...               # mostra item e "Em Cross"
def test_recibo_estados(client): ...             # AGUARDANDO -> application/pdf; CANCELADO -> 404
def test_estorno_pela_web(client): ...           # ADMIN estorna; página mostra o motivo
def test_criar_usuario_admin(client): ...
```

- [ ] **Step 2: Rodar e ver falhar**: `.venv\Scripts\python -m pytest tests/test_web_lancar_consulta.py -v` → FAIL
- [ ] **Step 3: Implementar** conforme Interfaces, com o layout da Task 8.
- [ ] **Step 4: Rodar os testes** → PASS
- [ ] **Step 5: Sem commit.**

---

### Task 10: Web: tela da Expedição com bipagem

**Files:**
- Create: `app/web/rotas_expedicao.py`, templates `expedicao.html`, `carregamento_bipagem.html`, `app/web/static/bip.js`
- Test: `tests/test_web_expedicao.py`

**Interfaces:**
- Consumes: `carregamentos.abrir/bipar/remover_nota/fechar/reabrir/cancelar/assinar_papel/obter/listar/fornecedores_usados`.
- Produces (rotas, perfil EXPEDICAO):
  - `GET /expedicao`: formulário "Abrir carregamento" (fornecedor com `<datalist>` de `fornecedores_usados`, motorista, placa) e listas "Abertos" e "Aguardando assinatura".
  - `POST /expedicao/carregamentos`: abre e redireciona 303 para `/expedicao/carregamentos/{id}`. Com erro, volta ao formulário com a mensagem e os campos preenchidos.
  - `GET /expedicao/carregamentos/{id}`: cabeçalho (nº, fornecedor, motorista, placa, status), campo de bipagem `#bip` com `autofocus`, tabela NF · Emitente · Horário · [Remover] e o total. Os botões mudam conforme o status:
    - `ABERTO`: Fechar e Cancelar.
    - `AGUARDANDO_ASSINATURA`: Reabrir, Imprimir recibo, Registrar assinatura em papel (upload) e Cancelar.
    - `ASSINADO`: link do recibo.
  - `POST /expedicao/carregamentos/{id}/bipar`: JSON `{"chave": "..."}` → 200 `{"ok": true, "mensagem": "NF 12345 adicionada.", "nota": {"id","numero","emitente","horario":"HH:MM"}, "total": n}` ou 200 `{"ok": false, "mensagem": "<ErroNegocio>"}`. Emitente vazio vira o CNPJ formatado.
  - `POST …/notas/{nota_id}/remover`, `POST …/fechar`, `POST …/reabrir`, `POST …/cancelar` (form `motivo`), `POST …/assinar-papel` (multipart `anexo`): todos redirecionam 303 para a página do carregamento com a mensagem.
  - `bip.js`: no Enter do `#bip`, faz POST JSON, mostra a mensagem (verde ou vermelha, grande) e toca um som curto com WebAudio (agudo se ok, grave e mais longo se erro). Se ok, acrescenta a linha e atualiza o total. Em qualquer caso limpa o campo e devolve o foco a ele, sem exigir clique. Ignora Enter com o campo vazio. Enquanto um POST está em andamento, enfileira as leituras seguintes em vez de descartá-las.

- [ ] **Step 1: Testes que falham**

```python
def test_abrir_e_ver_pagina(client): ...          # 303 e página com "ABC1D23"
def test_bipar_json_ok(client): ...               # ok true, total 1
def test_bipar_json_erro(client): ...             # ok false, "Nota não cadastrada no Cross."
def test_fechar_reabrir_cancelar_fluxo(client): ...
def test_assinar_papel_pela_web(client): ...      # upload .jpg -> status "Assinado em papel" na página
def test_datalist_fornecedores(client): ...
```

- [ ] **Step 2: Rodar e ver falhar**: `.venv\Scripts\python -m pytest tests/test_web_expedicao.py -v` → FAIL
- [ ] **Step 3: Implementar rotas, templates e `bip.js`.**
- [ ] **Step 4: Rodar os testes** → PASS
- [ ] **Step 5: Verificação manual no navegador**: rodar o servidor (Task 12, Step 2), abrir um carregamento e colar ou digitar 3 chaves seguidas com Enter sem clicar. Espera-se 3 linhas, foco sempre no campo e sons diferentes para sucesso e erro.
- [ ] **Step 6: Sem commit.**

---

### Task 11: Web: tablet e assinatura

**Files:**
- Create: `app/web/rotas_tablet.py`, templates `tablet_fila.html`, `tablet_assinar.html`, `app/web/static/assinatura.js`
- Test: `tests/test_web_tablet.py`

**Interfaces:**
- Consumes: `carregamentos.listar(status="AGUARDANDO_ASSINATURA")`, `obter`, `assinar_tablet`.
- Produces (perfil TABLET):
  - `GET /tablet`: cartões grandes com Placa, Motorista e Fornecedor, um por carregamento aguardando assinatura. A página recarrega sozinha a cada 10 s (meta refresh). Sem carregamentos, mostra `"Nenhum carregamento aguardando assinatura."`.
  - `GET /tablet/{id}`: lista de NFs (NF · Emitente), total, `<canvas>` de assinatura que ocupa a largura, e os botões "Limpar", "Confirmar assinatura" e "Voltar". Se o carregamento não estiver aguardando assinatura, redireciona 303 para `/tablet`.
  - `POST /tablet/{id}/assinar`: JSON `{"imagem": "data:image/png;base64,..."}` → `{"ok": true}` ou `{"ok": false, "mensagem": ...}`. Data URL malformada: `"Assinatura vazia ou inválida."`.
  - `assinatura.js`: desenho com Pointer Events (dedo, caneta e mouse), linha de 3 px. "Confirmar" fica desabilitado até haver traço. Ao confirmar, desabilita o botão (evita duplo toque), envia e, se ok, mostra "Assinatura registrada" por 2 s e volta para `/tablet`. Se der erro, mostra a mensagem e reabilita o botão.

- [ ] **Step 1: Testes que falham**

```python
def test_fila_so_aguardando(client): ...         # ABERTO e ASSINADO não aparecem
def test_fila_vazia_mensagem(client): ...
def test_assinar_via_json(client): ...           # PNG válido em data URL -> ok; status ASSINADO
def test_assinar_dataurl_invalida(client): ...
def test_pagina_assinatura_de_assinado_redireciona(client): ...
```

- [ ] **Step 2: Rodar e ver falhar**: `.venv\Scripts\python -m pytest tests/test_web_tablet.py -v` → FAIL
- [ ] **Step 3: Implementar.**
- [ ] **Step 4: Rodar os testes** → PASS
- [ ] **Step 5: Verificação manual**: no navegador com emulação de tablet (768x1024), assinar com o mouse, confirmar e abrir o recibo. Espera-se ver a assinatura no PDF.
- [ ] **Step 6: Sem commit.**

---

### Task 12: Rodar, documentar e verificar ponta a ponta

**Files:**
- Create: `README.md`, `.graphifyignore`

**Interfaces:**
- Consumes: tudo.

- [ ] **Step 1: README.md** com: requisitos (Python 3.13), instalação (venv + `pip install -r requirements.txt`), variáveis `CROSS_DATA_DIR`/`CROSS_BACKUP_DIR`/`CROSS_SECRET_KEY`, `python -m app.cli init` e `python -m app.cli criar-usuario --perfil ADMIN ...`, como rodar (`.venv\Scripts\python -m uvicorn app.web.main:app_factory --factory --host 0.0.0.0 --port 8000`), acesso pelo tablet (`http://<ip-do-servidor>:8000`, liberar a porta no Firewall do Windows) e agendamento do backup no Agendador de Tarefas: duas tarefas diárias, 12:00 e 19:00, rodando `python -m app.cli backup`, com o comando `schtasks` pronto. Inclui também como restaurar (parar o sistema, copiar o `.sqlite3` mais recente e a pasta `arquivos` de volta para `CROSS_DATA_DIR`).
- [ ] **Step 2: Suíte completa**: `.venv\Scripts\python -m pytest -v` → todos PASS.
- [ ] **Step 3: Ponta a ponta manual** com dados de teste (`fazer_xml_nfe` salvando 3 XMLs numa pasta temporária):
  1. Gate envia 3 XMLs, e um deles de novo: 3 cadastradas, 1 duplicada.
  2. Expedição abre o carregamento (fornecedor, motorista, placa), bipa 2 notas, tenta bipar a 2ª de novo (aviso) e fecha.
  3. O tablet vê o carregamento, assina e o recibo PDF sai com a assinatura.
  4. "Em Cross" mostra só 1 nota.
  5. `python -m app.cli backup`: os arquivos aparecem em `CROSS_BACKUP_DIR`.
- [ ] **Step 4: Graphify** (regra do usuário para projeto novo): criar `.graphifyignore` com `.venv/`, `dados/`, `*.sqlite3`, `*.xml` fora de `tests/`, `arquivos/` e `backup/`. Rodar `/graphify .` e conferir `skipped_sensitive`. Depois rodar `graphify claude install`. Não é repositório git, então pule `graphify hook install`.
- [ ] **Step 5: Sem commit.** Avise o usuário que o sistema está pronto para "Salvar versão" quando ele quiser.
