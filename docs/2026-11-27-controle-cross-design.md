# Controle de Notas do Cross — Design

Data: 27/11/2026 · Status: aguardando aprovação

Itens marcados *(decisão do Claude)* foram definidos sem consulta direta ao usuário e devem ser conferidos.

## 1. Intenção e porquê

Hoje as notas de embalagem que entram no Gate são controladas numa planilha (`IMPORT. EMBALAGEM.xlsx`),
importando o XML da NF-e por um Mapa XML do Excel. Não há um registro confiável de quais notas
estão fisicamente no Cross, quando cada uma saiu, em qual caminhão, nem um comprovante assinado
pelo motorista.

O sistema substitui essa planilha por um controle de ponta a ponta:

1. **Gate** envia os XMLs das notas que chegaram → as notas ficam **"Em Cross"**.
2. As notas ficam no Cross por tempo indeterminado (a nota que entra hoje não necessariamente sai hoje).
3. **Expedição** abre um carregamento, bipa as chaves de acesso das notas que sobem no caminhão
   → cada nota vira **"Expedido"**, com data e hora.
4. Ao fechar o carregamento, gera-se um **recibo** com as NFs carregadas, que o **motorista assina
   num tablet**.

O XML é obrigatório porque existem notas em que a TCM não é citada, então não dá para baixá-las da SEFAZ
pela chave.

## 2. Objetivos

- Cadastrar notas a partir do XML da NF-e (um ou vários arquivos por envio).
- Saber a qualquer momento quais notas estão no Cross e há quantos dias.
- Impedir que saia num carregamento uma nota que não está "Em Cross" (nunca entrou ou já saiu).
- Registrar cada saída: em qual carregamento, data/hora, quem bipou.
- Recibo por carregamento com fornecedor, motorista, placa e NFs, assinado pelo motorista.
- Histórico consultável de notas e carregamentos.

## 3. Não-objetivos

- Consulta ou download de XML na SEFAZ (sem certificado digital nem DistDFe).
- Várias unidades/Crosses. É um Cross só. (Se mudar, ver Abordagem B.)
- Integração com ERP/TMS ou envio do recibo por e-mail.
- Controle de estoque por item/peça (o controle é por nota).
- Nota dividida entre caminhões: **a nota sempre sai inteira** (confirmado pelo usuário). Cada nota pertence a no máximo
  um carregamento válido.
- Retorno de nota ao Cross como fluxo próprio. Se acontecer, o Admin usa o estorno (7.7) *(decisão do Claude)*.
- Acesso de fora da rede da TCM.
- Tela de Admin completa: nesta versão ela tem só usuários, carga inicial e estorno. As demais funcionalidades do Admin serão desenhadas depois com o usuário.

## 4. Anti-objetivos (seria fracasso mesmo funcionando)

- Bipagem lenta ou que exija clicar entre uma leitura e outra: a Expedição tem que conseguir bipar em sequência.
- Deixar passar, sem aviso claro, uma nota que não está "Em Cross".
- Duplicar nota quando o mesmo XML for enviado duas vezes.
- Perder dados por falta de backup.
- Chave de acesso ou CNPJ armazenados como número (perde dígitos/zeros, como acontecia na planilha).

## 5. Restrições

- Volume: cerca de 20 carregamentos/dia; entradas no Gate um pouco acima disso em notas/dia.
- Uso só dentro da rede da TCM (cabo/Wi-Fi). O tablet acessa pelo Wi-Fi da área da expedição.
- A Expedição bipa num **computador fixo**, com leitor de código de barras USB (modo teclado).
- O motorista assina num **tablet**, separado do computador da Expedição.
- Backup em uma pasta do OneDrive.
- Seguir a identidade visual dos softwares da TCM (há um guia interno "design-tcm").

## 6. Abordagens consideradas

| | Abordagem | Prós | Contras |
|---|---|---|---|
| **A (escolhida)** | Sistema web em Python, rodando num servidor/PC da rede da TCM, banco SQLite | Sem custo de hospedagem, simples, dados dentro da TCM, controle total do código | Só funciona na rede interna; depende da máquina estar ligada; backup por conta da TCM |
| B | O mesmo sistema web hospedado na nuvem (Azure/VPS) | Acesso de qualquer lugar, não depende de máquina local | Custo mensal, depende de internet na doca, exige segurança mais forte |
| C | Microsoft 365: SharePoint + Power Apps + Power Automate | Sem servidor, login Microsoft | Ler XML com vários itens e gerar PDF é trabalhoso; lista do SharePoint fica lenta; depende de licença e limites |

**Escolha do usuário: A.** É um Cross só e o uso é interno, então A é a opção mais simples e barata.
O mesmo código pode migrar para B depois, se aparecer outra unidade.

## 7. O que foi decidido

### 7.1 Entrada pelo Gate

- Tela de envio de XML: aceita um ou vários arquivos `.xml` de uma vez (arrastar ou selecionar).
- Para cada arquivo, o sistema lê o XML da NF-e (`nfeProc`, ou `NFe` sem protocolo) e cadastra a nota com status **"Em Cross"**.
- Dados extraídos:
  - **Chave de acesso**: `protNFe/infProt/chNFe` ou, se não houver, o atributo `Id` de `infNFe` sem o prefixo "NFe". Sempre como **texto** de 44 dígitos.
  - Número (`ide/nNF`) e série (`ide/serie`) da NF, data de emissão (`ide/dhEmi`).
  - Data/hora de autorização (`protNFe/infProt/dhRecbto`), quando existir.
  - **Fornecedor = emitente** (`emit/CNPJ` e `emit/xNome`), sem repetir o erro da planilha, que pegava o destinatário.
  - Destinatário (`dest/CNPJ`/`CPF` e `dest/xNome`), guardado para consulta.
  - Valor total da nota (`total/ICMSTot/vNF`), guardado uma vez por nota.
  - Itens (`det/prod`): código (`cProd`), descrição (`xProd`), quantidade (`qCom`) e unidade (`uCom`).
  - CNPJs sempre como **texto**.
- O XML original é guardado (arquivo) junto com a nota.
- Data/hora da entrada e usuário que enviou ficam registrados.
- **Duplicidade:** se a chave já existe, o arquivo é ignorado e aparece como "já cadastrada" no resultado do envio.
- Arquivo que não é NF-e válida é rejeitado com mensagem clara. Os demais arquivos do mesmo envio continuam.
- Ao final do envio, o sistema mostra um resumo: cadastradas, duplicadas e com erro (com o nome do arquivo).

### 7.1.1 Carga inicial (primeiro dia de uso)

As notas que já estão fisicamente no Cross no dia em que o sistema entra em uso precisam ser lançadas
de uma vez. O usuário tem as chaves de acesso delas.

- Se houver XML: o Gate envia todos em bloco pela tela normal de envio (7.1).
- Para notas sem XML *(decisão do Claude)*: uma tela de **carga inicial por chave**, só para o Admin, onde se cola
  uma lista de chaves (uma por linha) ou se bipa em sequência. Cada chave válida (44 dígitos e dígito verificador)
  vira uma nota "Em Cross", marcada como **"Carga inicial — sem XML"**, com os dados que a própria chave traz:
  UF, ano/mês, CNPJ do emitente, modelo, série e número da NF. O nome do fornecedor fica em branco
  e o recibo mostra o CNPJ no lugar dele.
- Se depois o XML dessa nota for enviado pelo Gate, o sistema completa os dados da nota existente
  em vez de tratar como duplicada.

### 7.2 Status da nota

```
Em Cross ──(bipada num carregamento)──► Expedido
    ▲                                       │
    └──(removida do carregamento aberto)────┘
```

- Ao ser bipada, a nota vira **"Expedido"** na hora, com data/hora da bipagem e o carregamento ligado a ela.
- Enquanto o carregamento estiver aberto, a nota pode ser removida e volta para "Em Cross".
- Depois que o carregamento é fechado, as notas não podem mais ser alteradas pela Expedição.

### 7.3 Carregamento (Expedição, computador fixo)

- **Abrir carregamento:** a Expedição informa **fornecedor, nome do motorista e placa** (todos obrigatórios).
  O sistema dá um número sequencial ao carregamento. Não há campo de transportadora.
- **Fornecedor do carregamento:** é **digitado à mão**, porque pode ser qualquer fornecedor e não tem relação
  com o emitente das notas (confirmado pelo usuário). O campo sugere os fornecedores já digitados antes,
  mas aceita qualquer texto *(decisão do Claude)*.
- Para não confundir, nas listas de notas e no recibo o fornecedor que vem do XML de cada nota aparece
  com o nome **"Emitente"** *(decisão do Claude)*.
- **Bipar:** um campo de leitura sempre focado. O leitor USB digita a chave e dá Enter, e o campo limpa e volta
  ao foco para a próxima leitura, sem clique.
  - Valida formato: 44 dígitos e dígito verificador da chave.
  - Nota "Em Cross" → entra na lista do carregamento, com confirmação visual e sonora.
  - Nota inexistente, já "Expedido" ou já em outro carregamento → **aviso claro na tela (e som de erro)**, e a nota não entra.
    A mensagem diz o motivo (ex.: "Nota 12345 já expedida no carregamento 0042 em 26/11 14:10").
  - Mesma chave bipada duas vezes no mesmo carregamento → aviso "já está neste carregamento", sem duplicar.
- A tela mostra a lista que vai se formando (NF, fornecedor, horário da bipagem) e o total de notas.
  Cada linha tem a opção de remover.
- **Fechar carregamento:** exige pelo menos 1 nota. Ao fechar, o carregamento vai para **"Aguardando assinatura"**.
- Pode haver mais de um carregamento aberto ao mesmo tempo (vários caminhões na doca).
- **Reabrir** *(decisão do Claude)*: um carregamento "Aguardando assinatura" pode ser reaberto pela Expedição
  para incluir ou remover notas, por exemplo quando o motorista aponta um erro na lista do tablet. Ele sai da fila do tablet
  até ser fechado de novo. Depois de assinado, não reabre mais.
- **Cancelar** *(decisão do Claude)*: um carregamento aberto ou aguardando assinatura pode ser cancelado (com motivo).
  Todas as notas voltam para "Em Cross" e o carregamento fica no histórico como "Cancelado".

Estados do carregamento:

```
Aberto ──fechar──► Aguardando assinatura ──assinar (tablet ou papel)──► Assinado
  ▲                       │
  └──────reabrir──────────┘
Aberto / Aguardando assinatura ──cancelar──► Cancelado
```

### 7.4 Assinatura no tablet

- O tablet abre no navegador uma tela **"Aguardando assinatura"** que lista só os carregamentos fechados e ainda não assinados,
  identificados por **placa, motorista e fornecedor**.
- O motorista toca no seu carregamento, confere a lista de NFs e assina com o dedo num quadro de assinatura
  (com botão "limpar").
- Ao confirmar, a assinatura é salva como imagem, o carregamento passa a **"Assinado"** com data/hora,
  e o recibo em PDF é gerado com a assinatura.
- A tela volta para a lista. Carregamentos assinados somem do tablet.
- O tablet usa um usuário próprio, que só vê essa tela.

### 7.5 Recibo

```
RECIBO DE CARREGAMENTO Nº 0001          27/11/2026 14:32
Fornecedor: ____________   Motorista: ____________   Placa: _______
-----------------------------------------------------------------------
NF       Emitente                        Chave de acesso
12345    ACME EMBALAGENS LTDA            3526 1112 3456 ... 0001
12346    ...
-----------------------------------------------------------------------
Total de notas: 2
Assinatura do motorista: [assinatura]           Assinado em: 27/11/2026 14:35
```

- PDF, com cabeçalho na identidade visual da TCM.
- **Contingência em papel:** de um carregamento fechado ainda não assinado dá para imprimir o recibo com uma linha
  em branco para assinatura à mão. Isso cobre o tablet sem bateria ou fora da rede. O carregamento pode então
  ser marcado como "Assinado em papel" por um usuário da Expedição, e para isso **é obrigatório anexar a foto ou o scan
  do recibo assinado** *(decisão do Claude)*. O anexo é guardado e entra no backup como os demais arquivos,
  e o histórico mostra o anexo no lugar do PDF assinado.
- O recibo assinado nunca é alterado depois de gerado.
- O recibo pode ser reaberto e reimpresso a qualquer momento pelo histórico.

### 7.6 Consultas

- **Notas no Cross:** lista das notas "Em Cross" com NF, fornecedor, data de entrada e **dias parada**,
  com busca e ordenação (as mais antigas primeiro).
- **Busca de nota:** por chave (pode bipar), número da NF ou fornecedor. Mostra os dados, os itens, o status,
  a entrada e, se expedida, o carregamento.
- **Carregamentos:** histórico por data, placa, motorista e fornecedor, com acesso ao recibo.

### 7.7 Usuários

- Ao abrir o sistema, a primeira tela é sempre o **login** (usuário e senha locais do sistema). Cada ação registra o usuário.
- Cada usuário tem **um perfil**, e o perfil define o que ele vê e pode fazer. Um setor não vê nem mexe nas telas do outro (pedido do usuário):
  - **Lançar** (usado pelo Gate): enviar XML e consultar.
  - **Expedição:** carregamentos e consultas.
  - **Admin:** todas as permissões, mais a **tela de criar e gerenciar usuários** e a correção de exceções.
  - **Tablet** *(decisão do Claude)*: perfil técnico para o tablet do motorista, que só vê a fila de assinatura.
- O menu mostra só as telas do perfil. Acessar outra tela pelo endereço dá "Sem permissão".
- As consultas são só de leitura e ficam disponíveis para Lançar e Expedição *(decisão do Claude)*.
- **Estorno** *(decisão do Claude)*: antes da assinatura, a correção é reabrir o carregamento (7.3).
  Depois da assinatura, só o Admin pode estornar uma nota de um carregamento, informando o motivo. A nota volta
  para "Em Cross". O recibo assinado original fica intacto, e o carregamento mostra o estorno ao lado dele
  (nota, quem estornou, quando e por quê).

### 7.8 Infraestrutura e backup

- Aplicação web em **Python (FastAPI)**, com páginas geradas no servidor e o mínimo de JavaScript
  (leitura do bip e quadro de assinatura).
- Banco **SQLite**, em pasta local do servidor (**não** dentro do OneDrive, porque a sincronização pode
  corromper um banco em uso).
- XMLs originais, assinaturas e PDFs ficam em pasta local organizada por ano/mês.
- **Backup:** uma rotina agendada copia para uma pasta do OneDrive:
  - um retrato consistente do banco (cópia segura do SQLite, não cópia simples do arquivo em uso);
  - os arquivos novos (XMLs, PDFs, assinaturas).
  - Frequência: diária, e mais uma após o expediente. Retenção: 30 cópias do banco.
- Roda numa máquina da rede da TCM sempre ligada, acessada por `http://<servidor>:<porta>` pelos
  computadores e pelo tablet.

## 8. Deixado para quem construir

- Bibliotecas (leitura de XML, geração de PDF, quadro de assinatura). Preferir as que instalam fácil no Windows.
- Estrutura das tabelas e das pastas do projeto.
- Como o sistema roda como serviço no Windows e reinicia sozinho.
- Layout das telas, seguindo o guia visual da TCM.
- Testes: obrigatoriamente com XMLs de NF-e de exemplo (com e sem protocolo, vários itens, arquivo inválido),
  sem dados reais de clientes no repositório.
