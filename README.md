# Controle de Notas do Cross — TCM

Sistema web interno para controlar as notas de embalagem que passam pelo Cross:

1. **Lançar (Gate):** envia o XML das NF-e e as notas ficam **Em Cross**.
2. **Expedição:** abre um carregamento (fornecedor, motorista, placa), bipa as chaves das notas, que viram **Expedido**, e fecha.
3. **Tablet:** o motorista confere as NFs e assina com o dedo. O recibo em PDF fica salvo com a assinatura.
4. **Admin:** usuários, carga inicial por chave (notas sem XML) e estorno.

Design: [docs/2026-11-27-controle-cross-design.md](docs/2026-11-27-controle-cross-design.md) ·
Plano: [docs/superpowers/plans/2026-11-27-controle-cross.md](docs/superpowers/plans/2026-11-27-controle-cross.md)

## Requisitos

- Uma máquina Windows 10/11 da rede da TCM sempre ligada (o "servidor")
- Leitor de código de barras USB no computador da Expedição (modo teclado, com Enter no fim da leitura)
- Tablet no Wi-Fi da área da expedição

## Instalação com o executável (recomendado)

Na máquina que vai ser o servidor **não precisa de Python**: só do `SistemaCross.exe`.

1. Crie uma pasta local, por exemplo `C:\SistemaCross`, e copie o `SistemaCross.exe` para ela.
   Evite `Arquivos de Programas` (o sistema precisa gravar na própria pasta).
2. Dê dois cliques no `SistemaCross.exe` uma vez e feche a janela. Ele cria, ao lado do exe:
   - `cross.ini`: a configuração;
   - `dados\`: o banco (`cross.sqlite3`), os arquivos e os logs (`dados\logs\servidor.log`).
3. Abra o `cross.ini` no Bloco de Notas e ajuste:
   - `pasta_backup`: pasta que recebe as cópias (de preferência outro disco ou uma pasta que o backup
     da empresa já copia). O backup automático da empresa deve copiar **essa** pasta, não a `dados`.
   - `porta`: normalmente `8000`.
   - `pasta_dados` e `chave_secreta` podem ficar como estão.
4. Abra o **Prompt de Comando como administrador**, entre na pasta e rode:
   ```
   cd C:\SistemaCross
   SistemaCross.exe instalar
   SistemaCross.exe criar-usuario --login admin --nome "Administrador" --perfil ADMIN
   ```
   O `instalar` agenda o sistema para subir junto com o Windows (mesmo sem ninguém logado), agenda o
   backup uma vez por dia, às 02:00 (a máquina precisa estar ligada nesse horário), e libera a porta no
   firewall só para a rede local. Ele já inicia o sistema. Se uma versão antiga tinha agendado o backup às
   12:00 e às 19:00, rodar `instalar` de novo apaga essas tarefas.
5. Dê um **IP fixo** para a máquina e acesse `http://<ip-da-maquina>:8000` nos computadores e no tablet.
6. Na máquina: Energia → Suspender **Nunca**; Windows Update → **Horário ativo** no horário de trabalho.

Outros comandos: `SistemaCross.exe init` (só cria o banco), `SistemaCross.exe backup` (backup na hora),
`SistemaCross.exe desinstalar` (remove o agendamento e a regra do firewall; os dados ficam),
`SistemaCross.exe redefinir-senha --login admin` (senha nova para um usuário, ex.: o Admin principal esqueceu).

**Admin principal:** o primeiro Admin (o criado na instalação) é o principal. Ninguém o desativa nem troca a
senha dele pela lista de usuários; ele troca a própria em "Trocar minha senha" (ou, na máquina,
`redefinir-senha`). Só ele cria, desativa/reativa e redefine a senha de outros Admins. Os outros Admins fazem
todo o resto.

**Fornecedores (Admin → Fornecedores):** cadastro dos fornecedores do carregamento: cadastrar um, colar
vários (um por linha), corrigir nome (vale para os carregamentos novos) e desativar. Nomes que só diferem por
espaço, acento, pontuação ou maiúsculas são o mesmo fornecedor. Na Expedição, o fornecedor é escolhido da
lista; se não existe, o botão **Cadastrar novo fornecedor** mostra os nomes parecidos antes de cadastrar. Na
primeira vez que esta versão sobe, os fornecedores já usados nos carregamentos viram cadastro sozinhos.

**Exportar (Admin → Exportar):** baixa a "Planilha 3" em Excel, por período e situação: Em Cross (pela data
de entrada), Expedidas (pela data em que o motorista assinou) ou Ambas. Uma linha por item da nota. Nota
bipada em carregamento ainda não assinado sai como Em Cross. Notas excluídas pelo Admin não saem.

**Atualizar (pela tela):** entre como Admin → **Admin → Atualização**. Quando houver uma Release
nova no GitHub, aparece o botão **Atualizar agora**. O sistema:
1. copia o banco para `dados\antes-da-atualizacao\`;
2. baixa o `SistemaCross.exe` novo e confere o SHA-256 publicado na Release (se não conferir, nada muda);
3. reinicia na versão nova (cerca de 1 minuto fora do ar; prefira um horário sem carregamento);
4. se a versão nova não responder em 90 segundos, **volta sozinho** para a anterior.

Quem faz a troca é o supervisor: o processo que a tarefa agendada inicia e que mantém o sistema no ar
(se o sistema cair, ele sobe de novo em 5 segundos). O histórico fica em `dados\logs\supervisor.log`.
A máquina precisa acessar `api.github.com` e `github.com`; o repositório é público, sem senha nem token.

**Atualizar (manual, sem internet):** no Prompt como administrador, `schtasks /End /TN "Sistema Cross"`,
troque o exe e `schtasks /Run /TN "Sistema Cross"`. O banco e os arquivos não são tocados.

**Observação:** as tarefas rodam como SYSTEM. Se `pasta_backup` for uma pasta de rede, a conta do
computador precisa ter permissão de escrita nela; se não tiver, use um disco local.

**Publicar uma versão nova** (no computador de desenvolvimento):
1. Suba o número em `app\versao.py` (ex.: `0.2.0` → `0.2.1`).
2. `powershell -ExecutionPolicy Bypass -File scripts\gerar_exe.ps1`: roda os testes e grava
   `dist\SistemaCross.exe` e `dist\SistemaCross.exe.sha256`.
3. Crie a Release `v<versão>` no GitHub e **anexe os dois arquivos**. Sem eles, a tela de atualização
   não oferece a versão.

**Repositório público:** nunca versionar `cross.ini` (tem a chave secreta), XMLs ou PDFs de notas reais,
bancos, logs ou a pasta `dados`. O `.gitignore` já bloqueia esses arquivos.

## Instalação para desenvolvimento (com Python 3.13)

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

## Configuração (variáveis de ambiente)

| Variável | Obrigatória | O que é |
|---|---|---|
| `CROSS_DATA_DIR` | sim | Pasta **local** com o banco (`cross.sqlite3`) e os arquivos. **Não pode ser pasta do OneDrive.** |
| `CROSS_SECRET_KEY` | sim | Texto longo e aleatório que protege o login. Gere uma vez e guarde. |
| `CROSS_BACKUP_DIR` | para backup | Pasta do OneDrive que recebe as cópias. |

Exemplo, para definir de forma permanente **para a máquina inteira**. Use um PowerShell aberto como administrador:
o `/M` é necessário para que as tarefas agendadas, que podem rodar com outra conta, também enxerguem as variáveis.

```powershell
setx /M CROSS_DATA_DIR "C:\SistemaCross\dados"
setx /M CROSS_BACKUP_DIR "C:\Users\<usuario>\OneDrive - TCM\Backup Sistema Cross"
setx /M CROSS_SECRET_KEY "<cole aqui um texto aleatório de 40+ caracteres>"
```

As tarefas do Agendador (servidor e backup) devem rodar com o mesmo usuário que tem o OneDrive sincronizado,
senão a pasta de backup não sobe para a nuvem.

Para gerar a chave: `.venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(48))"`

## Primeiro uso

```powershell
.venv\Scripts\python -m app.cli init
.venv\Scripts\python -m app.cli criar-usuario --login admin --nome "Administrador" --perfil ADMIN
```

Depois, entre como Admin e crie os demais usuários pela tela **Admin → Usuários**.
Perfis: `LANCAR` (Gate), `EXPEDICAO`, `TABLET` (tablet do motorista) e `ADMIN`.

**Senhas:** a senha que o Admin define (ao criar ou ao redefinir pela tela) é provisória: no primeiro acesso
o usuário é levado à tela **Trocar minha senha** e só segue depois de definir uma senha nova (mínimo de 6
caracteres). O perfil Tablet, que é um login compartilhado, fica de fora dessa regra e não vê o botão
"Trocar minha senha"; a senha dele é trocada pelo Admin. Quem esquecer a senha pede ao Admin uma provisória.

**Carga inicial:** as notas que já estão no Cross no primeiro dia entram por **Lançar**, se houver XML,
ou por **Admin → Carga inicial**, colando as chaves.

## Rodar

```powershell
.venv\Scripts\python -m uvicorn app.web.main:app_factory --factory --host 0.0.0.0 --port 8000
```

- Nos computadores e no tablet, acesse `http://<ip-do-servidor>:8000`.
- Libere a porta no Firewall do Windows (uma vez, como administrador):
  `netsh advfirewall firewall add rule name="Sistema Cross" dir=in action=allow protocol=TCP localport=8000`
- Para subir junto com o Windows, crie uma tarefa no Agendador de Tarefas com o gatilho "Ao iniciar o computador",
  que rode o comando acima a partir da pasta do projeto.

## Backup

Rode uma vez por dia, às 02:00, pelo Agendador de Tarefas:

```powershell
schtasks /Create /TN "Sistema Cross - Backup 02h" /SC DAILY /ST 02:00 /TR "cmd /c cd /d C:\caminho\Sistema-Cross && .venv\Scripts\python -m app.cli backup"
```

Cada execução grava `banco\cross-AAAAMMDD-HHMMSS.sqlite3` e copia os arquivos (XMLs, assinaturas, recibos,
anexos) para `CROSS_BACKUP_DIR\arquivos`. A pasta de backup guarda **só os últimos 7 dias**: em 09/12 saem
as cópias do banco e os arquivos de 01/12. No sistema (pasta de dados) nada é apagado.

**Restaurar:** pare o sistema, copie o `.sqlite3` mais recente do backup para `CROSS_DATA_DIR\cross.sqlite3`
e a pasta `arquivos` do backup para dentro de `CROSS_DATA_DIR\arquivos`, sem apagar o que já está lá (o
backup só tem os arquivos da última semana). Depois, inicie o sistema de novo.

## Testes

```powershell
.venv\Scripts\python -m pytest
```

Para testar localmente com dados fictícios: `scripts\seed_dev.py`. Ele cria usuários de demonstração e XMLs de
exemplo, e as instruções estão no topo do arquivo. **Não use em produção.**
