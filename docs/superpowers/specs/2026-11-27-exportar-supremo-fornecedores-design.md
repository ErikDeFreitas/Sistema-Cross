# Exportar Excel, Admin supremo e cadastro de fornecedores — Design

Data: 27/11/2026 · Status: aprovado pelo usuário · Sistema: Sistema Cross (FastAPI + Jinja2 + SQLite), versão atual 0.2.0

Itens marcados *(decisão do Claude)* foram propostos por mim e aceitos sem discussão detalhada; confira-os.

## 1. Intenção e porquê

Três melhorias pedidas pelo usuário depois de começar a usar o sistema:

1. **Exportar Excel:** o gestor envia ao cliente (MAN) a planilha de embalagens. Hoje ela é mantida à mão em
   `NOVA EMBALAGENS MAN 2026 AGOST.xlsx`, aba **"Planilha 3"**. O sistema passa a gerar esse arquivo, filtrado
   por período e situação.
2. **Admin supremo:** um segundo Admin conseguiu desativar o Admin principal. O principal tem que ser
   intocável e o único que gerencia outros Admins.
3. **Fornecedores cadastrados:** na Expedição o fornecedor do carregamento é texto livre (com sugestões), e surgem
   variações ("MM Beijaflor" × "M M Beija Flor") que atrapalham a pesquisa depois.

## 2. Objetivos

- Admin baixa um `.xlsx` no formato da "Planilha 3", com filtro de período e situação.
- O Admin principal não pode ser desativado nem ter a senha trocada por ninguém além dele; só ele cria,
  desativa/reativa e redefine senha de Admins.
- O fornecedor do carregamento sai de um cadastro; a Expedição pesquisa e escolhe. Variações de grafia são barradas.

## 3. Não-objetivos

- Abas extras da planilha atual (SEGMENTAÇÃO DE DADOS, Procurar, BASE TIPO COLETAS, Coletas, RECIBO): **só a Planilha 3**.
- Tipo de coleta (JSL / PRELIMINAR CCC / DIRETO) no cadastro de fornecedores.
- Relacionar o fornecedor do carregamento com o emitente das notas. O usuário não sabe se são o mesmo e acredita
  que não ("o pessoal decide na hora qual embalagem vai"). **O sistema não confere** se as notas bipadas são do
  fornecedor do carregamento.
- Apagar fornecedor ou usuário (só desativar).
- Envio do Excel por e-mail; o gestor baixa e envia.

## 4. Anti-objetivos

- Excel com chave/CNPJ estragados (notação científica, zeros perdidos) ou emojis quebrados.
- Expedição travada às 6h porque o fornecedor não está cadastrado e não há Admin no turno.
- Corrigir um nome no cadastro e os carregamentos/recibos antigos mudarem de nome.
- Ficar sem nenhum caminho para recuperar a senha do supremo.

## 5. Restrições

- Roda num Windows 10 como `SistemaCross.exe` (PyInstaller); dependência nova precisa entrar no exe
  (`requirements.txt` + `scripts/gerar_exe.ps1`, se precisar de `--collect-*`).
- Bancos já em produção: mudanças de esquema por migração em `app/db.py::criar_schema` (padrão existente:
  `ALTER TABLE ... ADD COLUMN` se a coluna não existe). Nada pode exigir recriar o banco.
- Volume: ~20 carregamentos/dia; a Planilha 3 real tem ~4.600 linhas, 2.800 notas e 100 fornecedores-emitentes.
- Repositório público: nenhum dado real (nomes de fornecedores da planilha, CNPJs) em testes, seeds ou docs.
- Textos da interface em português.

## 6. Abordagens consideradas

| Decisão | Escolhida | Descartada e por quê |
|---|---|---|
| Gerar Excel | **openpyxl** (xlsx real, tipos corretos, autofiltro) | CSV: Excel estraga chave/CNPJ e emojis. xlsxwriter: equivalente, sem ganho. |
| Fornecedor no carregamento | **`fornecedor_id` (FK para o cadastro) + o texto `fornecedor` guardado como estava no dia** | Só texto validado na abertura: corrigir nome no cadastro deixaria os antigos com o nome velho. |
| Identificar o supremo | **Coluna marcadora `principal`** no usuário | "Admin de menor id": implícito, muda com restauração/recriação. |

Escolhas feitas pelo Claude; o usuário falou de resultado e aceitou ("Beleza, vamos lá").

## 7. Design

### 7.1 Exportar Excel

**Tela:** nova aba **Admin → Exportar** (`/admin/exportar`), só perfil ADMIN (qualquer Admin, não só o supremo).
Campos: **De** (data), **Até** (data), **Situação**: Em Cross / Expedidas / Ambas. Botão **Baixar Excel**.

**Filtro (datas inclusivas, dia inteiro, horário local do servidor):**
**No Excel, nota "expedida" = nota de um carregamento que o motorista já assinou** (decisão do usuário).
A data de expedição é `carregamentos.assinado_em` (vale para assinatura no tablet e para o registro de recibo em
papel, que também deixam o carregamento ASSINADO). Uma nota bipada num carregamento ainda ABERTO ou
AGUARDANDO_ASSINATURA sai no Excel como **Em Cross**, porque o caminhão ainda não saiu. As telas do sistema
continuam mostrando Expedido desde a bipagem (sem mudança).

- **Em Cross:** notas ainda não expedidas nesse sentido (`status = EM_CROSS`, ou EXPEDIDO em carregamento não
  assinado) cuja **data de entrada** (`notas.entrada_em`) está no período.
- **Expedidas:** notas em carregamento ASSINADO cuja **data de expedição** (`carregamentos.assinado_em`) está no período.
- **Ambas** *(decisão do Claude)*: a união das duas listas acima, sem repetir nota ("movimento do período").
- Nota estornada volta a EM_CROSS e perde `bipada_em` (comportamento atual); ela conta como Em Cross.
- Validação: De e Até obrigatórios, De ≤ Até. Se nenhuma nota bater, mostrar aviso na tela
  ("Nenhuma nota encontrada no período.") em vez de baixar arquivo vazio *(decisão do Claude)*.

**Arquivo:** `Embalagens Man - DD-MM-AAAA a DD-MM-AAAA.xlsx` (período escolhido; hífen porque o Windows não aceita "/").
Uma aba, nome **"Planilha 3"** *(decisão do Claude, para o cliente reconhecer)*. **Uma linha por item da nota**
(tabela `itens`); nota sem itens (carga inicial, sem XML) sai em **uma linha** com DESCRIÇÃO e QTDE vazias.
Ordem: data de entrada, número da NF, ordem dos itens *(decisão do Claude)*.

Colunas, nesta ordem (mesma da Planilha 3, **sem DATA ATUAL**):

| Coluna | Conteúdo | Tipo no Excel |
|---|---|---|
| DATA ENTRADA | data de `entrada_em` | data (dd/mm/aaaa) |
| DATA EXPEDIÇÃO | data de `carregamentos.assinado_em`; vazio se Em Cross | data (dd/mm/aaaa) |
| DIAS ABERTO | Expedida: expedição − entrada, em dias. Em Cross: hoje − entrada | número inteiro |
| NF | `notas.numero` | número |
| DESCRIÇÃO | `itens.codigo` (na planilha atual a coluna traz o código da peça, ex. "KLT4314") | texto |
| VALOR NF | `notas.valor_total` (repete em cada item da mesma nota, como na planilha atual) | número, formato moeda R$ |
| CNPJ | `emit_cnpj` (emitente) | **texto** |
| FORNECEDOR | `emit_nome` (emitente; a planilha antiga pegava o destinatário por engano) | texto |
| QTDE | `itens.quantidade` | número |
| STATUS | `EM CROSS 🚨` ou `EXPEDIDA ✅` (mesmos textos da planilha atual) | texto |
| CHAVE | `notas.chave` (44 dígitos) | **texto** |

DIAS ABERTO conta dias de calendário entre as datas (sem horas): entrou e saiu no mesmo dia = 0.
Cabeçalho em negrito, congelado, com autofiltro; larguras de coluna ajustadas para caber chave e fornecedor.
Se a ideia de DESCRIÇÃO ser o código da peça estiver errada, o builder ajusta a coluna; os demais campos não mudam.

### 7.2 Admin supremo

- **Esquema:** `usuarios.principal INTEGER NOT NULL DEFAULT 0`. Na migração, se nenhum usuário tem `principal=1`,
  marca o **Admin de menor id, mesmo que esteja desativado, e o reativa** *(decisão do Claude: é o criado pelo
  Prompt na instalação; o usuário confirmou que o supremo é o "Administrador", login `admin`; no teste do usuário o principal pode ter ficado desativado por outro Admin, e escolher
  "o ativo" entregaria o título ao Admin errado)*. Em banco novo,
  o primeiro Admin criado (pelo `criar-usuario` da linha de comando) recebe `principal=1`. Sempre no máximo um.
- **Proteções (regra no módulo `app/usuarios.py`, não só na tela):**
  - Ninguém desativa o supremo, nem ele mesmo.
  - Ninguém redefine a senha do supremo pela lista de usuários; ele troca a própria em "Trocar minha senha".
  - Só o supremo: cria usuário com perfil ADMIN, desativa/reativa um ADMIN, redefine a senha de um ADMIN.
  - Os outros Admins fazem todo o resto (usuários não-Admin, carga inicial, estorno, exportar, fornecedores,
    atualização do sistema).
- **Tela Admin → Usuários:**
  - O supremo aparece com a etiqueta **"Principal"**; na linha dele não aparecem "Desativar" nem "Nova senha".
  - Para quem não é o supremo, a opção "Admin" some do campo Perfil e as linhas de outros Admins não mostram
    "Desativar"/"Nova senha".
  - Tentativa direta (POST forjado) é recusada com mensagem, ex.: "Só o Admin principal pode gerenciar Admins."
- **Senha esquecida do supremo:** novo comando no exe, `SistemaCross.exe redefinir-senha --login <login>`, pede a
  senha nova duas vezes (como `criar-usuario`). Só quem tem acesso à máquina usa. Funciona para qualquer usuário.
  *(decisão do Claude)*
- Não há transferência do título de supremo pela tela (fora do escopo).
- Não existe (nem será criada) edição do perfil de um usuário já cadastrado; mudar de perfil = criar outro usuário.
  Assim um Admin comum não consegue promover alguém a Admin por outro caminho.

### 7.3 Fornecedores

- **Esquema:** nova tabela `fornecedores (id, nome, nome_chave UNIQUE, ativo, criado_em, criado_por)`.
  `nome_chave` = nome normalizado para comparar: maiúsculas, sem acentos, sem espaços nem pontuação
  ("M M Beija-Flor" → "MMBEIJAFLOR"). `carregamentos.fornecedor_id INTEGER REFERENCES fornecedores(id)` (nulo nos antigos).
  O texto `carregamentos.fornecedor` continua sendo gravado com o nome do cadastro no momento da abertura, e é
  ele que aparece no recibo, nas consultas e no tablet (nada disso muda).
- **Migração inicial:** cada nome distinto já usado em `carregamentos.fornecedor` vira um fornecedor ativo
  (nomes que colidem pela `nome_chave` viram um só: fica a primeira grafia em ordem alfabética), e os
  carregamentos existentes recebem o `fornecedor_id` correspondente. O texto deles não muda.
- **Admin → Fornecedores** (`/admin/fornecedores`, qualquer Admin):
  - Lista com nome, situação, quem cadastrou e quando; busca por nome.
  - Cadastrar um nome; campo "colar vários" (um por linha) com resultado por linha (cadastrado / já existe como X).
  - Corrigir o nome (afeta só carregamentos novos) e Desativar/Reativar. Não apaga.
  - Nome que colide com outro pela `nome_chave` é recusado: "Já existe: M M BEIJA FLOR".
- **Expedição → Abrir carregamento:**
  - O campo Fornecedor vira uma pesquisa: digita parte do nome e escolhe numa lista dos **ativos**
    (busca ignorando maiúsculas, acentos e espaços). A abertura só aceita um fornecedor ativo do cadastro.
  - Fornecedor novo (opção 2 escolhida pelo usuário): se o texto digitado não corresponde a nenhum cadastrado,
    aparece **"Cadastrar novo fornecedor"**. Antes de cadastrar, o sistema mostra os nomes parecidos
    ("Você quis dizer: M M BEIJA FLOR?") e a pessoa confirma que é novo. Fica gravado quem cadastrou e quando,
    visível ao Admin na lista de fornecedores.
  - "Parecido" *(decisão do Claude)*: mesma `nome_chave`, uma contém a outra, ou similaridade alta
    (ex. `difflib` ≥ 0,8 sobre a `nome_chave`); até 5 sugestões.
  - Nome idêntico pela `nome_chave` nunca é cadastrado de novo: usa o existente. Se o existente estiver
    **desativado**, a Expedição o reativa ao confirmar ("Fornecedor estava desativado e foi reativado"), registrando
    quem reativou, para não travar a operação *(decisão do Claude)*.
- A tela continua funcionando com o leitor de código de barras: nada muda na bipagem.
- **Consulta de carregamentos:** a busca por texto passa a achar também pelo nome do cadastro (via `fornecedor_id`),
  então pesquisar um fornecedor traz todos os carregamentos dele, inclusive os antigos com grafias que a migração
  juntou e os de antes de uma correção de nome *(decisão do Claude)*.

## 8. Fica a cargo do builder

- Layout das telas novas, seguindo o padrão atual (cards, `_admin_abas.html`, classes de `app.css`).
- Como a pesquisa de fornecedor é feita na tela (JS simples com uma rota que devolve JSON, ou datalist filtrado),
  desde que só aceite fornecedor ativo do cadastro e funcione no navegador do computador da Expedição.
- Textos de mensagens, nomes de funções e arquivos.
- Testes: seguir o padrão `tests/` (pytest + `web` fixture), com dados fictícios.
- README: documentar Exportar, Fornecedores, o supremo e `redefinir-senha`.
- Versão: subir `app/versao.py` (ex. 0.3.0) junto com a troca de senha já feita e ainda não publicada.
