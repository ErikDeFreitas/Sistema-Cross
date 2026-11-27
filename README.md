# Controle de Notas do Cross — TCM

Sistema web interno para controlar as notas de embalagem que passam pelo Cross:

1. **Lançar (Gate):** envia o XML das NF-e e as notas ficam **Em Cross**.
2. **Expedição:** abre um carregamento (fornecedor, motorista, placa), bipa as chaves das notas, que viram **Expedido**, e fecha.
3. **Tablet:** o motorista confere as NFs e assina com o dedo. O recibo em PDF fica salvo com a assinatura.
4. **Admin:** usuários, carga inicial por chave (notas sem XML) e estorno.

Design: [docs/2026-11-27-controle-cross-design.md](docs/2026-11-27-controle-cross-design.md) ·
Plano: [docs/superpowers/plans/2026-11-27-controle-cross.md](docs/superpowers/plans/2026-11-27-controle-cross.md)

## Requisitos

- Windows com Python 3.13
- Uma máquina da rede da TCM sempre ligada (o "servidor")
- Leitor de código de barras USB no computador da Expedição (modo teclado, com Enter no fim da leitura)
- Tablet no Wi-Fi da área da expedição

## Instalação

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

Rode duas vezes por dia, às 12:00 e às 19:00, pelo Agendador de Tarefas:

```powershell
schtasks /Create /TN "Sistema Cross - Backup 12h" /SC DAILY /ST 12:00 /TR "cmd /c cd /d C:\caminho\Sistema-Cross && .venv\Scripts\python -m app.cli backup"
schtasks /Create /TN "Sistema Cross - Backup 19h" /SC DAILY /ST 19:00 /TR "cmd /c cd /d C:\caminho\Sistema-Cross && .venv\Scripts\python -m app.cli backup"
```

Cada execução grava `banco\cross-AAAAMMDD-HHMMSS.sqlite3`, mantendo as 30 cópias mais novas, e copia
os arquivos novos (XMLs, assinaturas, recibos, anexos) para `CROSS_BACKUP_DIR\arquivos`.

**Restaurar:** pare o sistema, copie o `.sqlite3` mais recente do backup para `CROSS_DATA_DIR\cross.sqlite3`
e a pasta `arquivos` do backup para `CROSS_DATA_DIR\arquivos`. Depois, inicie o sistema de novo.

## Testes

```powershell
.venv\Scripts\python -m pytest
```

Para testar localmente com dados fictícios: `scripts\seed_dev.py`. Ele cria usuários de demonstração e XMLs de
exemplo, e as instruções estão no topo do arquivo. **Não use em produção.**
