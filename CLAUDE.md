## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- When graphify-out/graph.json exists, run `graphify query "<question>"` before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. Read raw files only for lines the graph or an earlier read already located. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
- A committed graphify-out/graph.json is rewritten whole on every build, so a large diff to it in a pull request is expected. Do not flag it as churn or suggest skipping the graph rebuild or its hooks.

## Trabalho pendente

Estado em 09/12/2026, versão v0.4.0 salva (tag `v0.4.0`). Inclui tudo da v0.3.0 (troca de senha, backup 1x/dia
às 02:00 com 7 dias, chave bipada na consulta, exclusão de nota) e: Admin principal + `redefinir-senha`,
cadastro de fornecedores (Admin e Expedição), Exportar Excel "Planilha 3", Notas no Cross com Destinatário e
ordenação por coluna.

1. **Release v0.4.0 no GitHub:** criar a partir da tag `v0.4.0`, anexar `dist\SistemaCross.exe` e
   `dist\SistemaCross.exe.sha256` e publicar (o `gh` não está instalado nesta máquina). Basta publicar a v0.4.0:
   o atualizador pega a última Release, e o exe 0.4.0 já tem tudo da v0.3.0. Rascunhos antigos (v0.2.0, v0.3.0)
   podem ser apagados.
2. **Na máquina da empresa:** depois de atualizar, rodar `SistemaCross.exe instalar` de novo como administrador,
   para trocar os backups das 12h/19h pelo das 02:00. Se ainda não está instalada: mover a pasta para
   `C:\SistemaCross` e rodar `instalar`. Na primeira subida da 0.4.0 os fornecedores já usados viram cadastro.
3. Ideias deixadas para depois: mostrar Destinatário também em "Buscar nota" e no Excel (hoje é o emitente).
   Atualização automática foi descartada: o Admin clica em Atualizar.

Regra do usuário: nada de commit/push/release sem ele dizer "Salvar versão".
