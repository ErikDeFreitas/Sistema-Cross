# Excluir nota Em Cross (Admin) — design curto

Aprovado pelo usuário em 09/12/2026.

## Intenção
O Admin precisa tirar do sistema uma nota que está **Em Cross**, pela tela da nota, com um botão
"Excluir". A exclusão fica registrada: quem, quando e por quê.

## Escopo
- Só perfil ADMIN; só nota com status `EM_CROSS`. Nota expedida: primeiro estorna (já funciona).
- Motivo obrigatório (igual ao estorno). Confirmação "Não tem volta." antes de enviar.
- Não-objetivos: desfazer exclusão; excluir nota expedida; apagar o XML do disco.

## Abordagens
- **A) Apagar de verdade + registro à parte (escolhida).** A nota e os itens saem do banco; a tabela
  `notas_excluidas` guarda chave, número, série, emitente (CNPJ e nome), entrada, origem, quem excluiu,
  quando, motivo e o histórico de estornos da nota em texto. A mesma chave pode ser lançada de novo.
- B) Marcar como excluída. Descartada: a chave continua ocupada (relançar exigiria "ressuscitar") e
  toda consulta teria que esconder as excluídas.

## Como fica
- `app/notas.py`: `excluir_nota(conn, nota_id, motivo, usuario_id, agora=None)` — valida motivo e status,
  grava o registro, apaga `estornos` da nota (copiados para o registro), apaga a nota (itens em cascata),
  tudo numa transação. `listar_exclusoes(conn)`.
- `app/db.py`: tabela `notas_excluidas` (criada por `CREATE TABLE IF NOT EXISTS`, serve banco existente).
- Web: `POST /notas/{nid}/excluir` (só Admin) → volta para Notas no Cross com "NF X excluída.";
  erro volta para a nota. `GET /admin/exclusoes` com a lista; aba "Exclusões" no Admin.
- `nota.html`: card "Excluir nota" só para Admin e só Em Cross.
- Log do servidor: uma linha `logging.info` por exclusão.

## Calls minhas (o usuário pode mudar)
- O arquivo XML continua na pasta de dados.
- O histórico de estornos da nota vai para o registro da exclusão (texto), porque a tabela de estornos
  aponta para a nota.
