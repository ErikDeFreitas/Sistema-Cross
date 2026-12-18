# Sistema Cross — Manual completo (TCM)

Sistema web interno para controlar as notas de embalagem que passam pelo Cross: a nota **entra** (Lançar),
fica **Em Cross**, sai num **carregamento** (Expedição) e o motorista **assina** o recibo (Tablet).

Este manual é para quem vai **usar**, **administrar** ou **manter** o sistema. Cada parte pode ser lida sozinha.

**Índice**

1. [Como o sistema funciona](#1-como-o-sistema-funciona)
2. [Uso no dia a dia (por perfil)](#2-uso-no-dia-a-dia-por-perfil)
3. [Administração (perfil Admin)](#3-administração-perfil-admin)
4. [Servidor: instalar, iniciar, parar, conferir](#4-servidor-instalar-iniciar-parar-conferir)
5. [Senhas: definir e recuperar](#5-senhas-definir-e-recuperar)
6. [Backup e restauração](#6-backup-e-restauração)
7. [Atualizar o sistema](#7-atualizar-o-sistema)
8. [Desinstalar, reinstalar, mudar de máquina, começar do zero](#8-desinstalar-reinstalar-mudar-de-máquina-começar-do-zero)
9. [Problemas comuns](#9-problemas-comuns)
10. [Para desenvolvedores](#10-para-desenvolvedores)

> Os comandos deste manual são para o **PowerShell**. "Como administrador" = clique com o botão direito no
> PowerShell → **Executar como administrador**. No PowerShell, o exe é chamado com `.\` na frente:
> `.\SistemaCross.exe`.

---

## 1. Como o sistema funciona

```
  Lançar (XML)        Expedição (bipa)        Tablet (assina)
  ───────────▶ EM CROSS ───────────▶ EXPEDIDO ───────────▶ recibo assinado (PDF)
```

- **Um computador da empresa é o servidor.** Nele roda o `SistemaCross.exe`. Os outros computadores e o
  tablet só usam o navegador: `http://<ip-do-servidor>:8000`.
- **Tudo fica numa pasta** ao lado do exe:

  | Item | O que é |
  |---|---|
  | `SistemaCross.exe` | O programa (servidor web, banco e telas num arquivo só; não precisa de Python). |
  | `cross.ini` | A configuração: pasta de dados, pasta de backup, porta e a chave do login. |
  | `dados\cross.sqlite3` | O banco: notas, carregamentos, usuários, fornecedores. |
  | `dados\arquivos\` | XMLs, assinaturas, recibos em PDF e anexos. |
  | `dados\logs\` | `servidor.log` (o sistema) e `supervisor.log` (reinícios e atualizações). |
  | `dados\antes-da-atualizacao\` | Cópia do banco feita antes de cada atualização. |

- **Nada é apagado sozinho** da pasta `dados`. Só o Admin pode excluir uma nota (fica registrado).
- **Perfis de usuário:**

  | Perfil | O que faz |
  |---|---|
  | **Lançar** (Gate) | Envia os XMLs das notas que chegam e exporta o Excel. Vê as Consultas. |
  | **Expedição** | Abre carregamentos, bipa as notas, fecha. Vê as Consultas. |
  | **Tablet** | Login compartilhado do tablet: o motorista confere e assina. |
  | **Admin** | Tudo acima, mais a aba Admin. O primeiro Admin é o **Admin principal** (ver 3.1). |

---

## 2. Uso no dia a dia (por perfil)

### 2.1 Lançar (chegada das notas)

1. Entre com um usuário **Lançar** → aba **Lançar**.
2. Clique na área indicada ou **arraste os arquivos XML** (pode vários de uma vez; até 5 MB cada).
3. Clique em **Enviar**. Para cada arquivo aparece o resultado:
   - **cadastrada**: a nota entrou e está Em Cross;
   - **duplicada**: essa chave já estava no sistema (nada muda);
   - **completada**: a nota tinha entrado sem XML (carga inicial) e agora ganhou emitente, itens e valor;
   - **erro**: o arquivo não é uma NF-e válida (a mensagem diz o motivo).
4. Na aba **Exportar Excel** (ao lado de Enviar XML) o Lançar baixa a mesma planilha do Admin (ver 3.6).

### 2.2 Expedição (saída das notas)

1. Entre com um usuário **Expedição** → aba **Expedição**.
2. **Abrir carregamento:** escolha o **Fornecedor** na lista (digite parte do nome), preencha **Motorista** e
   **Placa** e clique em **Abrir e começar a bipar**.
   - O fornecedor tem que estar cadastrado. Se não está na lista, clique em **Cadastrar novo fornecedor**.
     O sistema mostra nomes parecidos ("Você quis dizer: …?"): clique no certo ou em **É um fornecedor novo**.
3. **Bipar:** com o cursor no campo "Aguardando leitura…", bipe a chave de cada nota com o leitor. Cada nota
   aparece na lista e passa a **Expedido**. Bipou errado? **Remover** na linha da nota.
4. **Fechar carregamento:** quando terminar, clique em **Fechar carregamento**. Ele vai para o tablet
   ("Aguardando assinatura").
   - Precisa corrigir depois de fechar? **Reabrir** (só enquanto o motorista não assinou).
   - Desistiu? **Cancelar** com o motivo: as notas voltam para Em Cross.
5. **Imprimir recibo** mostra o PDF para conferência antes de assinar.
6. **Sem tablet?** Imprima o recibo, o motorista assina no papel, tire uma foto ou escaneie e use
   **Registrar assinatura em papel** (JPG, PNG ou PDF, até 20 MB).

### 2.3 Tablet (assinatura do motorista)

1. O tablet fica logado com o usuário **Tablet**, na tela de carregamentos aguardando assinatura.
2. O motorista **toca no carregamento dele**, confere a lista de notas e **assina com o dedo**.
3. **Limpar** apaga o rabisco; **Confirmar assinatura** grava. O carregamento vira **Assinado** e o recibo em
   PDF, com a assinatura, fica salvo (não muda mais).

### 2.4 Consultas (Lançar, Expedição e Admin)

- **Notas no Cross:** tudo que está no Cross, com o destinatário e há quantos dias está parado (azul a partir
  de 7 dias, vermelho a partir de 15). **Clique no título de uma coluna para ordenar** (de novo inverte).
  A busca aceita número da NF, chave (pode bipar), emitente ou destinatário.
- **Buscar nota:** qualquer nota, Em Cross ou expedida. Clique no número para ver tudo dela: itens, entrada,
  carregamento em que saiu e estornos.
- **Carregamentos:** lista com filtro por texto, situação e data. O status tem cor: Aberto azul, Aguardando
  assinatura amarelo, Assinado verde, Assinado em papel roxo, Cancelado vermelho. Abra um para ver as notas e o recibo.

---

## 3. Administração (perfil Admin)

A aba **Admin** tem: Usuários, Carga inicial, Exportar, Fornecedores, Exclusões e Atualização.

### 3.1 Usuários e Admin principal

- **Criar usuário:** Admin → **Usuários** → preencha login, nome, senha provisória e perfil → **Criar usuário**.
  No primeiro acesso a pessoa é obrigada a criar uma senha própria (o Tablet não, por ser compartilhado).
- **Desativar/Reativar:** botão na linha do usuário. Usuário desativado não entra, mas o histórico fica.
- **Nova senha:** campo "Nova senha" na linha → **Alterar**. Vira senha provisória (troca no próximo acesso).
- **Mudar o perfil de alguém:** não existe; crie outro usuário e desative o antigo.
- **Admin principal** (etiqueta "Principal"): é o primeiro Admin, criado na instalação.
  - Ninguém o desativa nem troca a senha dele pela lista; ele troca a própria em **Trocar minha senha**.
  - **Só ele** cria Admins, desativa/reativa Admins e redefine senha de Admins.
  - Os outros Admins fazem todo o resto (usuários não-Admin, fornecedores, exportar, estorno, atualização…).
  - Esqueceu a senha do principal? Ver [5.3](#53-esqueceu-a-senha-qualquer-usuário-inclusive-o-admin-principal).

### 3.2 Fornecedores

Admin → **Fornecedores**:

- **Cadastrar** um nome, ou **Colar vários** (um por linha; o resultado mostra o que entrou e o que já existia).
- **Corrigir nome:** vale para os carregamentos **novos**; os antigos e seus recibos mantêm o nome do dia.
- **Desativar/Reativar:** desativado some da lista da Expedição (não dá para apagar).
- Nomes que só diferem por espaço, acento, pontuação ou maiúsculas são o **mesmo** fornecedor
  ("M M Beija-Flor" = "MMBEIJAFLOR"): o sistema recusa o segundo com "Já existe: …".
- A coluna "Cadastrado por" mostra quem criou (inclusive pela Expedição); "Sistema" = veio dos
  carregamentos antigos, na primeira vez que a versão 0.4.0 subiu.

### 3.3 Carga inicial (notas sem XML)

Para as notas que **já estão fisicamente no Cross** e não têm XML (ex.: no dia da implantação):
Admin → **Carga inicial** → cole ou bipe as **chaves** (uma por linha) → enviar. Cada uma entra Em Cross com a
etiqueta "sem XML" (número, série e CNPJ do emitente vêm da chave). Se depois alguém lançar o XML dela, a
nota é **completada**, sem duplicar. No dia a dia, use a aba Lançar.

### 3.4 Estornar uma nota de um carregamento já assinado

Quando uma nota saiu num carregamento assinado mas precisa voltar (ex.: devolvida):
Consultas → **Carregamentos** → abra o carregamento → na linha da nota, informe o **Motivo** → **Estornar**.
A nota volta para **Em Cross**; o recibo assinado original não muda; o estorno fica registrado no carregamento
e na nota. (Antes da assinatura não precisa estornar: use **Reabrir** e **Remover** na Expedição.)

### 3.5 Excluir uma nota

Para tirar do sistema uma nota **Em Cross** lançada por engano: Consultas → abra a nota → **Excluir nota** →
informe o motivo → **Excluir** (pede confirmação; **não tem volta**).

- Só Admin e só nota Em Cross. Nota expedida: primeiro estorne (3.4).
- Fica registrada em Admin → **Exclusões** (data, NF, chave, emitente, quem excluiu, motivo).
- O mesmo XML pode ser lançado de novo depois.

### 3.6 Exportar Excel ("Planilha 3")

Admin → **Exportar** (ou Lançar → **Exportar Excel**) → escolha **De**, **Até** e a **Situação** → **Baixar Excel**. Arquivo:
`Embalagens Man - DD-MM-AAAA a DD-MM-AAAA.xlsx`, aba "Planilha 3", uma linha por item da nota.

| Situação | Quais notas |
|---|---|
| Em Cross | ainda não expedidas, que **entraram** no período |
| Expedidas | de carregamentos **assinados** no período (data da assinatura) |
| Ambas | o que entrou ou saiu no período |

Nota bipada em carregamento que o motorista ainda não assinou sai como **Em Cross** (o caminhão não saiu).
Notas excluídas não aparecem. Sem nenhuma nota no período, a tela avisa em vez de baixar arquivo vazio.

As colunas **FORNECEDOR** e **CNPJ** trazem o **destinatário** da nota (quem recebe), não o emitente.
O botão **Tudo em Cross** preenche o filtro sozinho: De = entrada da nota mais antiga ainda em Cross,
Até = hoje, Situação = Em Cross. Depois é só clicar em **Baixar Excel**.

---

## 4. Servidor: instalar, iniciar, parar, conferir

### 4.1 O que o servidor precisa

- Windows 10/11 na rede da empresa, **sempre ligado** (inclusive às 02:00, horário do backup).
- **IP fixo** (peça à TI ou reserve no roteador), para o endereço não mudar.
- Energia → Suspender: **Nunca**. Windows Update → **Horário ativo** cobrindo o expediente.
- Leitor de código de barras USB no computador da Expedição (modo teclado, com Enter no fim).
- Para atualizar pela tela: acesso a `github.com` e `api.github.com`.

### 4.2 Instalar pela primeira vez

1. Crie a pasta `C:\SistemaCross` (evite "Arquivos de Programas": o sistema grava na própria pasta) e copie
   o `SistemaCross.exe` para ela. O exe fica na Release do GitHub
   (https://github.com/ErikDeFreitas/Sistema-Cross/releases) ou na pasta `dist\` de quem gerou.
2. Abra o **PowerShell como administrador** e entre na pasta:
   ```powershell
   cd C:\SistemaCross
   ```
3. Crie o banco e o `cross.ini`:
   ```powershell
   .\SistemaCross.exe init
   ```
4. Abra o `cross.ini` no Bloco de Notas e ajuste:
   - `pasta_backup` = pasta que recebe as cópias. **De preferência outro disco** ou uma pasta que o backup da
     empresa já copia. Sem isso, **não há backup**.
   - `porta` = `8000` (só troque se essa porta já estiver em uso).
   - `pasta_dados` e `chave_secreta`: deixe como estão. **Não compartilhe a `chave_secreta`.**
5. Crie o **Admin principal** (ele pede a senha duas vezes; a senha não aparece enquanto digita):
   ```powershell
   .\SistemaCross.exe criar-usuario --login admin --nome "Administrador" --perfil ADMIN
   ```
6. Instale (agenda o sistema para subir com o Windows, agenda o backup das 02:00 e libera a porta no firewall
   só para a rede local). Ele já inicia o sistema:
   ```powershell
   .\SistemaCross.exe instalar
   ```
   Tem que aparecer `Instalado. O sistema sobe junto com o Windows na porta 8000.` Se aparecer
   `Backup NÃO agendado`, preencha `pasta_backup` no `cross.ini` e rode `instalar` de novo.
7. Confira (4.5), entre como `admin` em `http://localhost:8000` e crie os outros usuários (3.1).
8. Se houver notas já no Cross: lance os XMLs (2.1) ou faça a carga inicial (3.3). Cadastre os fornecedores (3.2).

### 4.3 Iniciar, parar e reiniciar

Depois do `instalar`, o sistema sobe sozinho com o Windows (mesmo sem ninguém logado) e, se cair, um
supervisor o reinicia em 5 segundos. Para fazer na mão, no **PowerShell como administrador**:

```powershell
schtasks /End /TN "Sistema Cross"
```

```powershell
schtasks /Run /TN "Sistema Cross"
```

O primeiro **para**, o segundo **inicia**; para **reiniciar**, rode os dois.

**Sem instalar** (teste rápido): dois cliques no `SistemaCross.exe`. Ele fica no ar enquanto a janela estiver
aberta; fechar a janela para o sistema.

**Só um sistema por vez:** se o Sistema Cross já estiver rodando (pela tarefa agendada ou por outra janela),
uma segunda cópia não sobe: avisa "O Sistema Cross já está rodando nesta máquina" e fecha. Se outro
programa estiver usando a porta, o `supervisor.log` avisa e o sistema tenta de novo a cada minuto.

### 4.4 Endereço de acesso

- No próprio servidor: `http://localhost:8000`
- Nos outros computadores e no tablet: `http://<ip-do-servidor>:8000`. Para descobrir o IP, no servidor:
  ```powershell
  ipconfig
  ```
  Use o "Endereço IPv4" da placa de rede ligada à rede da empresa.

### 4.5 Conferir se está tudo funcionando

| O que conferir | Como |
|---|---|
| Sistema no ar e qual versão | Abra `http://localhost:8000/saude`: mostra `{"versao": "..."}`. |
| Tarefas agendadas | `schtasks /Query /TN "Sistema Cross"` e `schtasks /Query /TN "Sistema Cross - Backup 02h"` |
| Processo rodando | `Get-Process SistemaCross` (aparece mais de um: o supervisor e o sistema) |
| Backup de hoje | Na `pasta_backup`, em `banco\`, um arquivo `cross-AAAAMMDD-020000.sqlite3` com a data de hoje. |
| Erros recentes | `dados\logs\servidor.log` e `dados\logs\supervisor.log` (abra no Bloco de Notas). |
| Acesso pela rede | De outro computador, abra `http://<ip-do-servidor>:8000`. |

### 4.6 Comandos do `SistemaCross.exe` (resumo)

| Comando | O que faz | Precisa de administrador? |
|---|---|---|
| (sem nada) / dois cliques | Sobe o sistema nesta janela | Não |
| `init` | Cria o `cross.ini` e o banco, se faltarem | Não |
| `criar-usuario --login L --nome "N" --perfil P` | Cria usuário (P = `LANCAR`, `EXPEDICAO`, `TABLET` ou `ADMIN`) | Não |
| `redefinir-senha --login L` | Define senha nova para qualquer usuário | Não |
| `backup` | Faz um backup agora | Não |
| `instalar` | Agenda o sistema e o backup, libera o firewall e inicia | **Sim** |
| `desinstalar` | Remove agendamentos e regra do firewall (os dados ficam) | **Sim** |

Todos rodam na pasta do exe (`cd C:\SistemaCross` antes).

---

## 5. Senhas: definir e recuperar

### 5.1 Senha do primeiro Admin

É definida na instalação, pelo `criar-usuario` (4.2, passo 5). Depois, troque quando quiser em
**Trocar minha senha** (canto de cima da tela).

### 5.2 Senha dos outros usuários

O Admin define uma **senha provisória** (ao criar ou em "Nova senha"); no primeiro acesso a pessoa cria a
dela (mínimo 6 caracteres). Cada um pode trocar a própria em **Trocar minha senha**. A senha do Tablet só o
Admin troca. A senha de um Admin comum só o Admin principal troca.

### 5.3 Esqueceu a senha (qualquer usuário, inclusive o Admin principal)

- Usuário comum: peça ao Admin uma senha provisória (5.2).
- Admin principal, ou ninguém consegue entrar: no **servidor**, no PowerShell:
  ```powershell
  cd C:\SistemaCross
  ```
  ```powershell
  .\SistemaCross.exe redefinir-senha --login admin
  ```
  Ele pede a senha nova duas vezes. Funciona com o sistema rodando. Troque `admin` pelo login certo.
  Esqueceu também o login? Em Admin → Usuários (com outro Admin) ou pergunte a quem instalou.

---

## 6. Backup e restauração

### 6.1 Como o backup funciona

- Roda **todo dia às 02:00** (tarefa "Sistema Cross - Backup 02h"), se `pasta_backup` estiver preenchida.
- Na `pasta_backup` ficam:
  - `banco\cross-AAAAMMDD-HHMMSS.sqlite3`: cada arquivo é uma **cópia completa** do sistema naquele momento
    (todas as notas, carregamentos, usuários, desde o começo). Ficam as cópias dos **últimos 7 dias**.
  - `arquivos\`: XMLs, recibos, assinaturas e anexos **dos últimos 7 dias**.
- No sistema (`dados\`) **nada é apagado**: o limite de 7 dias vale só para a pasta de backup.
- Atenção: se o disco do servidor se perder, o banco volta inteiro pelo backup, mas os **arquivos** (XML,
  recibos) com mais de 7 dias só existiam no servidor. Por isso a `pasta_backup` deve ficar em outro disco e,
  se possível, a pasta `dados\arquivos` também entrar no backup da empresa.
- Backup na hora (ex.: antes de mexer em algo):
  ```powershell
  .\SistemaCross.exe backup
  ```

### 6.2 Voltar um backup (restaurar)

1. **Pare o sistema** (como administrador):
   ```powershell
   schtasks /End /TN "Sistema Cross"
   ```
   Se estiver rodando pela janela, feche a janela. Confira com `Get-Process SistemaCross` (não pode aparecer nada).
2. **Guarde o estado atual:** copie a pasta `dados\` inteira para outro lugar (ex.: `dados-antes-restaurar`).
3. **Troque o banco:**
   1. Na `pasta_backup\banco\`, escolha a cópia do dia/horário desejado.
   2. Copie para `dados\` e renomeie para `cross.sqlite3`, substituindo o atual.
   3. **Apague `dados\cross.sqlite3-wal` e `dados\cross.sqlite3-shm`**, se existirem. (São do banco atual e
      bagunçam a cópia restaurada.)
4. **Arquivos** (só se sumiram): copie `pasta_backup\arquivos\` para **dentro** de `dados\arquivos\`, sem
   apagar o que já está lá.
5. **Inicie o sistema:**
   ```powershell
   schtasks /Run /TN "Sistema Cross"
   ```
6. Confira (4.5). Tudo que foi feito **depois** do horário da cópia escolhida se perde e precisa ser refeito.

Também dá para restaurar a cópia de `dados\antes-da-atualizacao\` (feita antes de cada atualização) do mesmo jeito.

---

## 7. Atualizar o sistema

### 7.1 Pela tela (recomendado)

Admin → **Atualização**. Quando há versão nova publicada no GitHub, aparece **Atualizar agora**. O sistema:
1. copia o banco para `dados\antes-da-atualizacao\`;
2. baixa o exe novo e confere o SHA-256 (se não conferir, nada muda);
3. termina os acessos que estão em andamento (até 20 segundos) e reinicia na versão nova (alguns segundos
   fora do ar; quem bipar nesse momento vê "Falha de comunicação" e bipa de novo; prefira um horário sem carregamento);
4. se a versão nova não responder em 90 segundos, **volta sozinho** para a anterior.

O histórico fica em `dados\logs\supervisor.log`.

**Depois de atualizar para a 0.3.0 ou mais nova vindo de uma versão antiga**, rode uma vez, como
administrador, `.\SistemaCross.exe instalar` na pasta do sistema (troca os backups antigos de 12h/19h pelo das 02:00).

### 7.2 Manual (sem internet)

1. Baixe o `SistemaCross.exe` da Release em outro computador e leve para o servidor.
2. Pare o sistema: `schtasks /End /TN "Sistema Cross"` (como administrador).
3. Faça um backup (6.1) e troque o `SistemaCross.exe` da pasta pelo novo (mantenha `cross.ini` e `dados\`).
4. Inicie: `schtasks /Run /TN "Sistema Cross"` e confira a versão em `http://localhost:8000/saude`.

---

## 8. Desinstalar, reinstalar, mudar de máquina, começar do zero

### 8.1 Desinstalar (os dados ficam)

```powershell
cd C:\SistemaCross
```

```powershell
.\SistemaCross.exe desinstalar
```

Como administrador. Remove os agendamentos (sistema e backup) e a regra do firewall, e para o sistema. A pasta
com `cross.ini` e `dados\` continua; para apagar tudo, depois apague a pasta.

### 8.2 Reinstalar na mesma máquina

Rode `.\SistemaCross.exe instalar` de novo como administrador. Pode ser feito por cima de uma instalação
existente (recria os agendamentos e a regra do firewall); os dados não são tocados.

### 8.3 Mudar para outra máquina

1. Na máquina antiga: `.\SistemaCross.exe backup` e depois `.\SistemaCross.exe desinstalar` (como administrador).
2. Copie a pasta **inteira** (`SistemaCross.exe`, `cross.ini`, `dados\`) para `C:\SistemaCross` na nova.
3. Na nova: ajuste `pasta_backup` no `cross.ini`, se o caminho mudou, e rode `.\SistemaCross.exe instalar`
   como administrador.
4. Dê IP fixo à nova máquina e passe o endereço novo para os computadores e o tablet.

### 8.4 Começar do zero (apagar todos os dados)

**Não tem volta:** apaga notas, carregamentos, recibos e usuários. Faça uma cópia da pasta `dados\` antes,
se ela tiver algo de valor.

1. Pare o sistema (`schtasks /End /TN "Sistema Cross"` ou feche a janela).
2. Apague a pasta `dados\`. Opcional: apague o `cross.ini` (será recriado; preencha a `pasta_backup` de novo)
   e o conteúdo da `pasta_backup`.
3. Rode `.\SistemaCross.exe init` e crie o Admin principal (4.2, passo 5).
4. Inicie (`schtasks /Run /TN "Sistema Cross"` ou dois cliques no exe).

---

## 9. Problemas comuns

| Sintoma | O que fazer |
|---|---|
| Ninguém acessa pela rede, mas no servidor `localhost:8000` abre | Firewall: rode `instalar` de novo como administrador. Confira o IP (4.4) e se o computador está na mesma rede. |
| Nem no servidor abre | Veja `Get-Process SistemaCross`. Se não houver nada, `schtasks /Run /TN "Sistema Cross"`. Leia `dados\logs\servidor.log`. |
| "Execute como administrador" | Abra o PowerShell com botão direito → Executar como administrador. |
| Esqueci a senha do admin | 5.3 (`redefinir-senha`). |
| Expedição: "Fornecedor não cadastrado" | Escolha da lista ou use **Cadastrar novo fornecedor** (2.2). Se estiver desativado, ao cadastrar ele é reativado. |
| Bipou e "Nota não cadastrada no Cross." | A nota não foi lançada: lance o XML (2.1) ou faça a carga inicial (3.3). |
| "NF … já expedida no carregamento …" | A nota já saiu em outro carregamento; confira em Buscar nota. |
| Tablet não mostra o carregamento | O carregamento precisa estar **fechado** (Aguardando assinatura). |
| Backup não aparece | Confira `pasta_backup` no `cross.ini`, a tarefa "Sistema Cross - Backup 02h" (4.5) e se o servidor estava ligado às 02:00. Pasta de rede: a conta do computador (SYSTEM) precisa poder gravar nela; se não puder, use um disco local. |
| Tela antiga depois de atualizar | No navegador, Ctrl+F5. |
| Atualização não oferece a versão nova | A Release no GitHub precisa estar **publicada** (não rascunho) e ter o `SistemaCross.exe` e o `SistemaCross.exe.sha256` anexados. |

---

## 10. Para desenvolvedores

Código: Python 3.13, FastAPI, Jinja2, SQLite. Design original:
[docs/2026-11-27-controle-cross-design.md](docs/2026-11-27-controle-cross-design.md); designs e planos das
entregas em `docs/superpowers/`.

### 10.1 Ambiente

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\pip install -r requirements.txt
```

Rodar pelo Python (desenvolvimento) usa variáveis de ambiente em vez do `cross.ini`:

| Variável | O que é |
|---|---|
| `CROSS_DATA_DIR` | Pasta local com o banco e os arquivos (não pode ser do OneDrive). |
| `CROSS_SECRET_KEY` | Texto aleatório que protege o login. |
| `CROSS_BACKUP_DIR` | (opcional) Pasta de backup. |

```powershell
$env:CROSS_DATA_DIR = "$PWD\dados-dev"; $env:CROSS_SECRET_KEY = "dev"
```

```powershell
.venv\Scripts\python scripts\seed_dev.py
```

```powershell
.venv\Scripts\python -m uvicorn app.web.main:app_factory --factory --host 0.0.0.0 --port 8000
```

O `seed_dev.py` cria usuários de demonstração (logins e senha no topo do arquivo) e XMLs fictícios em
`dados-dev\xml-exemplo\`. **Não use em produção.** A linha de comando também existe pelo Python:
`.venv\Scripts\python -m app.cli {init|criar-usuario|redefinir-senha|backup}`.

### 10.2 Testes

```powershell
.venv\Scripts\python -m pytest -q
```

### 10.3 Gerar o exe e publicar uma versão

1. Suba o número em `app\versao.py` (ex.: `0.4.0` → `0.4.1`).
2. Gere o exe (roda os testes antes; só gera se passarem):
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\gerar_exe.ps1
   ```
   Resultado: `dist\SistemaCross.exe` e `dist\SistemaCross.exe.sha256`.
3. Faça o commit e crie a tag `v<versão>` (ex.: `v0.4.1`) e envie para o GitHub.
4. No GitHub → Releases → **Draft a new release** → escolha a tag → anexe **os dois arquivos** do `dist\` →
   **Publish release**. Sem os dois arquivos, ou como rascunho, a tela de atualização não oferece a versão.

### 10.4 Repositório público

Nunca versionar `cross.ini` (tem a chave secreta), XMLs ou PDFs de notas reais, bancos, logs ou as pastas
`dados*`. O `.gitignore` já bloqueia esses arquivos. Testes e exemplos só com dados fictícios.
