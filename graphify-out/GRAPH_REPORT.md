# Graph Report - Sistema-Cross  (2026-11-27)

## Corpus Check
- Corpus is ~22,455 words - fits in a single context window. You may not need a graph.

## Summary
- 486 nodes · 1322 edges · 16 communities (13 shown, 3 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 117 edges (avg confidence: 0.92)
- Token cost: 200,629 input · 0 output

## Community Hubs (Navigation)
- Banco e Camada Web
- Leitura XML e Notas
- Testes de Assinatura
- Chave de Acesso e Formatos
- Design e Decisões
- Backup, CLI e Config
- Usuários e Senhas
- Testes Web
- Fixtures de Teste
- Templates das Telas
- Ciclo do Carregamento
- Armazém de Arquivos
- Script de Bipagem

## God Nodes (most connected - your core abstractions)
1. `ErroNegocio` - 71 edges
2. `fazer_xml_nfe()` - 29 edges
3. `render()` - 27 edges
4. `cadastrar_xmls()` - 26 edges
5. `png_assinatura()` - 22 edges
6. `parse_nfe()` - 21 edges
7. `create_app()` - 21 edges
8. `criar_usuario()` - 19 edges
9. `conectar()` - 17 edges
10. `Config` - 16 edges

## Surprising Connections (you probably didn't know these)
- `armazem()` --uses--> `Armazem`  [INFERRED]
  tests/conftest.py → app/armazem.py
- `web()` --uses--> `Config`  [INFERRED]
  tests/conftest.py → app/config.py
- `main()` --uses--> `ErroNegocio`  [INFERRED]
  scripts/seed_dev.py → app/erros.py
- `test_login_duplicado()` --uses--> `ErroNegocio`  [INFERRED]
  tests/test_usuarios.py → app/erros.py
- `test_perfil_invalido()` --uses--> `ErroNegocio`  [INFERRED]
  tests/test_usuarios.py → app/erros.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Ciclo de vida da nota: Gate -> Em Cross -> carregamento -> assinatura -> recibo** — docs_2026_11_27_controle_cross_design_entrada_gate, docs_2026_11_27_controle_cross_design_status_nota, docs_2026_11_27_controle_cross_design_carregamento, docs_2026_11_27_controle_cross_design_assinatura_tablet, docs_2026_11_27_controle_cross_design_recibo [EXTRACTED 1.00]
- **Camada web (Tasks 8-11) sobre os modulos de negocio** — docs_superpowers_plans_2026_11_27_controle_cross_task8_web_auth, docs_superpowers_plans_2026_11_27_controle_cross_task9_web_lancar_consulta, docs_superpowers_plans_2026_11_27_controle_cross_task10_web_expedicao, docs_superpowers_plans_2026_11_27_controle_cross_task11_web_tablet [EXTRACTED 1.00]
- **Backup e configuracao do servidor** — readme_variaveis_de_ambiente, readme_agendamento_backup, readme_restaurar_backup, docs_2026_11_27_controle_cross_design_infraestrutura_backup, docs_superpowers_plans_2026_11_27_controle_cross_task7_backup_config_cli [INFERRED 0.85]
- **Fluxo do carregamento: abrir, bipar, fechar, assinar no tablet, recibo/consulta** — app_web_templates_expedicao_template, app_web_templates_carregamento_bipagem_template, app_web_templates_tablet_fila_template, app_web_templates_tablet_assinar_template, app_web_templates_carregamento_template [INFERRED 0.85]
- **Telas da secao Consultas que compartilham _consulta_abas** — app_web_templates__consulta_abas_template, app_web_templates_em_cross_template, app_web_templates_notas_template, app_web_templates_nota_template, app_web_templates_carregamentos_template, app_web_templates_carregamento_template [EXTRACTED 1.00]
- **Entrada de notas no Cross (XML via Lancar ou chave via Carga inicial) com resumo _resultado** — app_web_templates_lancar_template, app_web_templates_carga_inicial_template, app_web_templates__resultado_template, app_web_templates_carga_inicial_carga_inicial_por_chave [INFERRED 0.85]

## Communities (16 total, 3 thin omitted)

### Community 0 - "Banco e Camada Web"
Cohesion: 0.05
Nodes (44): conectar(), exigir(), dep(), menu_para(), Redirecionar, SemPermissao, usuario_atual(), get_armazem() (+36 more)

### Community 1 - "Leitura XML e Notas"
Cohesion: 0.10
Nodes (36): XMLInvalido, ItemNota, NotaXML, _num(), parse_nfe(), _txt(), buscar_notas(), _cadastrar_um() (+28 more)

### Community 2 - "Testes de Assinatura"
Cohesion: 0.11
Nodes (35): ErroNegocio, fechado(), test_assinar_aberto_falha(), test_assinar_duas_vezes(), test_assinar_papel_exige_anexo(), test_assinatura_quadro_em_branco(), test_assinatura_vazia(), test_estorno_antes_de_assinar() (+27 more)

### Community 3 - "Chave de Acesso e Formatos"
Cohesion: 0.11
Nodes (29): calcular_dv(), dados_da_chave(), DadosChave, formatar_chave(), validar_chave(), ChaveInvalida, cnpj(), data_hora() (+21 more)

### Community 4 - "Design e Decisões"
Cohesion: 0.06
Nodes (31): Abordagem B: hospedagem na nuvem (Azure/VPS), Abordagem C: SharePoint + Power Apps + Power Automate, Assinatura do motorista no tablet, Carregamento (Expedicao): abrir, bipar, fechar, reabrir, cancelar, Consultas (Notas no Cross, busca de nota, historico de carregamentos), Controle de Notas do Cross - Design, Guia de identidade visual design-tcm, Estados do carregamento (Aberto/Aguardando assinatura/Assinado/Cancelado) (+23 more)

### Community 5 - "Backup, CLI e Config"
Cohesion: 0.11
Nodes (13): fazer_backup(), _conn(), main(), Config, _no_onedrive(), criar_schema(), main(), preparar() (+5 more)

### Community 6 - "Usuários e Senhas"
Cohesion: 0.11
Nodes (17): alterar_senha(), autenticar(), conferir_senha(), criar_usuario(), definir_ativo(), hash_senha(), listar_usuarios(), obter_usuario() (+9 more)

### Community 7 - "Testes Web"
Cohesion: 0.12
Nodes (19): assinar(), png_assinatura(), cadastrar(), carregamento_fechado(), test_carregamentos_filtro_data(), test_detalhe_nota(), test_em_cross_lista_dias(), test_envio_varios_xml() (+11 more)

### Community 8 - "Fixtures de Teste"
Cohesion: 0.13
Nodes (18): armazem(), conn(), ids(), montar_chave(), nota(), _f(), web(), test_carga_inicial() (+10 more)

### Community 9 - "Templates das Telas"
Cohesion: 0.13
Nodes (24): _admin_abas.html (abas Admin: Usuarios / Carga inicial), _consulta_abas.html (abas Consultas: Notas no Cross / Buscar nota / Carregamentos), _resultado.html (resumo de importacao: cadastrada/duplicada/completada/erro), botao_tema() macro (alternar tema claro/escuro), base.html (layout com sidebar por perfil, topo, avisos), carga_inicial.html (cadastro de notas por chave de acesso), Registro de assinatura em papel (upload de anexo jpg/png/pdf), Ciclo de status do carregamento (ABERTO -> AGUARDANDO_ASSINATURA -> ASSINADO / CANCELADO) (+16 more)

### Community 10 - "Ciclo do Carregamento"
Cohesion: 0.21
Nodes (18): abrir(), assinar_papel(), assinar_tablet(), bipar(), cancelar(), _carregamento(), estornar(), _exigir_status() (+10 more)

### Community 11 - "Armazém de Arquivos"
Cohesion: 0.17
Nodes (5): Armazem, test_assinar_tablet(), test_cadastra_xml(), test_armazem_nome_repetido(), test_armazem_sanitiza()

### Community 12 - "Script de Bipagem"
Cohesion: 0.83
Nodes (3): mostrar(), proxima(), som()

## Knowledge Gaps
- **15 isolated node(s):** `Procedimento de restauracao do backup`, `scripts/seed_dev.py (dados ficticios)`, `Status da nota (Em Cross / Expedido)`, `Estados do carregamento (Aberto/Aguardando assinatura/Assinado/Cancelado)`, `Consultas (Notas no Cross, busca de nota, historico de carregamentos)` (+10 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 104 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ErroNegocio` connect `Testes de Assinatura` to `Banco e Camada Web`, `Leitura XML e Notas`, `Chave de Acesso e Formatos`, `Backup, CLI e Config`, `Usuários e Senhas`, `Testes Web`, `Ciclo do Carregamento`?**
  _High betweenness centrality (0.153) - this node is a cross-community bridge._
- **Are the 39 inferred relationships involving `ErroNegocio` (e.g. with `main()` and `cadastrar_xmls()`) actually correct?**
  _`ErroNegocio` has 39 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Procedimento de restauracao do backup`, `scripts/seed_dev.py (dados ficticios)`, `Status da nota (Em Cross / Expedido)` to the rest of the system?**
  _15 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Banco e Camada Web` be split into smaller, more focused modules?**
  _Cohesion score 0.05307017543859649 - nodes in this community are weakly interconnected._
- **Why does `cadastrar_xmls()` connect `Leitura XML e Notas` to `Banco e Camada Web`, `Testes de Assinatura`, `Testes Web`, `Fixtures de Teste`, `Armazém de Arquivos`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `cadastrar_xmls()` (e.g. with `Armazem` and `ErroNegocio`) actually correct?**
  _`cadastrar_xmls()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `Leitura XML e Notas` be split into smaller, more focused modules?**
  _Cohesion score 0.1003921568627451 - nodes in this community are weakly interconnected._