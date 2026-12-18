## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- When graphify-out/graph.json exists, run `graphify query "<question>"` before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. Read raw files only for lines the graph or an earlier read already located. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
- A committed graphify-out/graph.json is rewritten whole on every build, so a large diff to it in a pull request is expected. Do not flag it as churn or suggest skipping the graph rebuild or its hooks.

## Trabalho pendente

Estado em 18/12/2026, versão v0.4.2 salva (tag `v0.4.2`). Inclui tudo da v0.4.1 e: trava de porta exclusiva
(`abrir_porta`, SO_EXCLUSIVEADDRUSE), um supervisor por máquina (`supervisor.trava` em dados\logs),
encerramento suave na atualização (`EncerramentoSuave`, até 20 s), Excel com FORNECEDOR e CNPJ do
**destinatário** (antes era o emitente) e botão "Tudo em Cross" na exportação (`?prefiltro=cross`: De = entrada
da nota mais antiga ainda em Cross, Até = hoje, Situação = Em Cross).

1. **Release v0.4.2** no GitHub em 18/12/2026 (exe + .sha256). A troca 0.4.1 -> 0.4.2 ainda usa o
   encerramento brusco da 0.4.1 (atualizar fora do horário de carregamento); da 0.4.2 em diante é suave.
   Suspeita aberta: no servidor da empresa pode ter sobrado uma cópia 0.4.0 rodando junto (novidades da 0.4.1
   não apareciam); conferir com `Get-CimInstance Win32_Process` + `netstat` e encerrar a sobra.
2. **Na máquina da empresa:** depois de atualizar, rodar `SistemaCross.exe instalar` de novo como administrador,
   para trocar os backups das 12h/19h pelo das 02:00. Se ainda não está instalada: mover a pasta para
   `C:\SistemaCross` e rodar `instalar`. Na primeira subida da 0.4.0 os fornecedores já usados viram cadastro.
3. Ideias deixadas para depois: mostrar Destinatário também em "Buscar nota" (o Excel já usa o destinatário);
   botão "Reiniciar sistema" em Admin > Atualização.
   Atualização automática foi descartada: o Admin clica em Atualizar.

Regra do usuário: nada de commit/push/release sem ele dizer "Salvar versão".
