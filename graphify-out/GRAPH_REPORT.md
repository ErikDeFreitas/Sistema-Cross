# Graph Report - Sistema-Cross  (2026-11-27)

## Corpus Check
- 53 files · ~24,498 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .css 1, .ini 1)

## Summary
- 539 nodes · 1439 edges · 24 communities (18 shown, 6 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 130 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `e382dc78`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Banco e Camada Web
- Leitura XML e Notas
- Testes de Assinatura
- parse_nfe
- Design e Decisões
- conectar
- Usuários e Senhas
- Testes Web
- rotas_expedicao.py
- Templates das Telas
- Ciclo do Carregamento
- Armazém de Arquivos
- Script de Bipagem
- executavel.py
- Config
- gerar_recibo_pdf
- test_executavel.py
- test_backup.py
- config.py
- CLAUDE.md

## God Nodes (most connected - your core abstractions)
1. `ErroNegocio` - 70 edges
2. `Config` - 36 edges
3. `fazer_xml_nfe()` - 29 edges
4. `render()` - 27 edges
5. `cadastrar_xmls()` - 26 edges
6. `create_app()` - 23 edges
7. `png_assinatura()` - 22 edges
8. `parse_nfe()` - 21 edges
9. `conectar()` - 19 edges
10. `criar_usuario()` - 19 edges

## Surprising Connections (you probably didn't know these)
- `main()` --uses--> `Config`  [INFERRED]
  scripts/seed_dev.py → app/config.py
- `web()` --uses--> `Config`  [INFERRED]
  tests/conftest.py → app/config.py
- `test_config_recusa_onedrive()` --uses--> `Config`  [INFERRED]
  tests/test_backup.py → app/config.py
- `test_comandos_instalar_com_backup()` --calls--> `Config`  [EXTRACTED]
  tests/test_executavel.py → app/config.py
- `test_comandos_instalar_sem_backup_nao_agenda_backup()` --calls--> `Config`  [EXTRACTED]
  tests/test_executavel.py → app/config.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Camada web (Tasks 8-11) sobre os modulos de negocio** — docs_superpowers_plans_2026_11_27_controle_cross_task8_web_auth, docs_superpowers_plans_2026_11_27_controle_cross_task9_web_lancar_consulta, docs_superpowers_plans_2026_11_27_controle_cross_task10_web_expedicao, docs_superpowers_plans_2026_11_27_controle_cross_task11_web_tablet [EXTRACTED 1.00]
- **Ciclo de vida da nota: Gate -> Em Cross -> carregamento -> assinatura -> recibo** — docs_2026_11_27_controle_cross_design_entrada_gate, docs_2026_11_27_controle_cross_design_status_nota, docs_2026_11_27_controle_cross_design_carregamento, docs_2026_11_27_controle_cross_design_assinatura_tablet, docs_2026_11_27_controle_cross_design_recibo [EXTRACTED 1.00]
- **Telas da secao Consultas que compartilham _consulta_abas** — app_web_templates__consulta_abas_template, app_web_templates_em_cross_template, app_web_templates_notas_template, app_web_templates_nota_template, app_web_templates_carregamentos_template, app_web_templates_carregamento_template [EXTRACTED 1.00]
- **Backup e configuracao do servidor** — readme_variaveis_de_ambiente, readme_agendamento_backup, readme_restaurar_backup, docs_2026_11_27_controle_cross_design_infraestrutura_backup, docs_superpowers_plans_2026_11_27_controle_cross_task7_backup_config_cli [INFERRED 0.85]
- **Entrada de notas no Cross (XML via Lancar ou chave via Carga inicial) com resumo _resultado** — app_web_templates_lancar_template, app_web_templates_carga_inicial_template, app_web_templates__resultado_template, app_web_templates_carga_inicial_carga_inicial_por_chave [INFERRED 0.85]
- **Fluxo do carregamento: abrir, bipar, fechar, assinar no tablet, recibo/consulta** — app_web_templates_expedicao_template, app_web_templates_carregamento_bipagem_template, app_web_templates_tablet_fila_template, app_web_templates_tablet_assinar_template, app_web_templates_carregamento_template [INFERRED 0.85]

## Communities (24 total, 6 thin omitted)

### Community 0 - "Banco e Camada Web"
Cohesion: 0.07
Nodes (29): exigir(), dep(), menu_para(), Redirecionar, SemPermissao, usuario_atual(), get_armazem(), get_conn() (+21 more)

### Community 1 - "Leitura XML e Notas"
Cohesion: 0.10
Nodes (32): buscar_notas(), _cadastrar_um(), cadastrar_xmls(), carga_inicial(), _filtro(), _gravar_itens(), listar_em_cross(), obter_nota() (+24 more)

### Community 2 - "Testes de Assinatura"
Cohesion: 0.10
Nodes (35): ErroNegocio, fechado(), test_assinar_aberto_falha(), test_assinar_duas_vezes(), test_assinar_papel_exige_anexo(), test_assinatura_quadro_em_branco(), test_assinatura_vazia(), test_estorno_antes_de_assinar() (+27 more)

### Community 3 - "parse_nfe"
Cohesion: 0.11
Nodes (30): calcular_dv(), dados_da_chave(), DadosChave, formatar_chave(), normalizar_chave(), validar_chave(), ChaveInvalida, XMLInvalido (+22 more)

### Community 4 - "Design e Decisões"
Cohesion: 0.06
Nodes (31): Abordagem B: hospedagem na nuvem (Azure/VPS), Abordagem C: SharePoint + Power Apps + Power Automate, Assinatura do motorista no tablet, Carregamento (Expedicao): abrir, bipar, fechar, reabrir, cancelar, Consultas (Notas no Cross, busca de nota, historico de carregamentos), Controle de Notas do Cross - Design, Guia de identidade visual design-tcm, Estados do carregamento (Aberto/Aguardando assinatura/Assinado/Cancelado) (+23 more)

### Community 5 - "conectar"
Cohesion: 0.14
Nodes (9): _conn(), main(), conectar(), criar_schema(), app_factory(), main(), test_config_recusa_onedrive(), test_criar_usuario() (+1 more)

### Community 6 - "Usuários e Senhas"
Cohesion: 0.11
Nodes (17): alterar_senha(), autenticar(), conferir_senha(), criar_usuario(), definir_ativo(), hash_senha(), listar_usuarios(), obter_usuario() (+9 more)

### Community 7 - "Testes Web"
Cohesion: 0.11
Nodes (20): assinar(), png_assinatura(), cadastrar(), carregamento_fechado(), test_carga_inicial_somente_admin(), test_carregamentos_filtro_data(), test_detalhe_nota(), test_em_cross_lista_dias() (+12 more)

### Community 8 - "rotas_expedicao.py"
Cohesion: 0.17
Nodes (20): cnpj(), data_hora(), emitente(), de_iso(), hora(), registrar(), status_carregamento(), avisar() (+12 more)

### Community 9 - "Templates das Telas"
Cohesion: 0.13
Nodes (24): _admin_abas.html (abas Admin: Usuarios / Carga inicial), _consulta_abas.html (abas Consultas: Notas no Cross / Buscar nota / Carregamentos), _resultado.html (resumo de importacao: cadastrada/duplicada/completada/erro), botao_tema() macro (alternar tema claro/escuro), base.html (layout com sidebar por perfil, topo, avisos), carga_inicial.html (cadastro de notas por chave de acesso), Registro de assinatura em papel (upload de anexo jpg/png/pdf), Ciclo de status do carregamento (ABERTO -> AGUARDANDO_ASSINATURA -> ASSINADO / CANCELADO) (+16 more)

### Community 10 - "Ciclo do Carregamento"
Cohesion: 0.23
Nodes (17): abrir(), assinar_papel(), assinar_tablet(), bipar(), cancelar(), _carregamento(), estornar(), _exigir_status() (+9 more)

### Community 11 - "Armazém de Arquivos"
Cohesion: 0.11
Nodes (10): Armazem, armazem(), conn(), ids(), nota(), _f(), web(), test_assinar_tablet() (+2 more)

### Community 12 - "Script de Bipagem"
Cohesion: 0.83
Nodes (3): mostrar(), proxima(), som()

### Community 16 - "executavel.py"
Cohesion: 0.21
Nodes (9): comandos_desinstalar(), comandos_instalar(), _configurar_log(), _e_admin(), _executar(), _instalar(), main(), pasta_do_programa() (+1 more)

### Community 17 - "Config"
Cohesion: 0.30
Nodes (10): Config, test_caminho_relativo_e_resolvido_na_pasta_do_ini(), test_chave_gerada_fica_gravada(), test_chave_vazia_e_gerada_e_gravada_sem_perder_comentarios(), test_cria_ini_com_padroes(), test_ini_rejeita_pasta_de_dados_no_onedrive(), test_ini_salvo_pelo_bloco_de_notas_com_bom(), test_le_valores_do_ini() (+2 more)

### Community 18 - "gerar_recibo_pdf"
Cohesion: 0.33
Nodes (9): gerar_recibo_pdf(), _t(), carregamento(), test_acentos(), test_recibo_com_assinatura(), test_recibo_contem_cabecalho_e_notas(), test_recibo_emitente_vazio_mostra_cnpj(), test_recibo_sem_assinatura_tem_linha() (+1 more)

### Community 19 - "test_executavel.py"
Cohesion: 0.16
Nodes (7): _ini(), pasta(), test_backup_sem_pasta_configurada_falha(), test_backup_usa_pasta_do_ini(), test_comandos_instalar_com_backup(), test_comandos_instalar_sem_backup_nao_agenda_backup(), test_servir_usa_a_porta_do_ini()

### Community 20 - "test_backup.py"
Cohesion: 0.32
Nodes (5): fazer_backup(), preparar(), test_backup_copia_arquivos_novos(), test_backup_copia_banco_consistente(), test_backup_retencao()

## Knowledge Gaps
- **15 isolated node(s):** `Abordagem B: hospedagem na nuvem (Azure/VPS)`, `Abordagem C: SharePoint + Power Apps + Power Automate`, `Consultas (Notas no Cross, busca de nota, historico de carregamentos)`, `Estados do carregamento (Aberto/Aguardando assinatura/Assinado/Cancelado)`, `Status da nota (Em Cross / Expedido)` (+10 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 120 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ErroNegocio` connect `Testes de Assinatura` to `Banco e Camada Web`, `Leitura XML e Notas`, `parse_nfe`, `conectar`, `Usuários e Senhas`, `Testes Web`, `rotas_expedicao.py`, `Ciclo do Carregamento`?**
  _High betweenness centrality (0.131) - this node is a cross-community bridge._
- **Are the 38 inferred relationships involving `ErroNegocio` (e.g. with `cadastrar_xmls()` and `carga_inicial()`) actually correct?**
  _`ErroNegocio` has 38 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Abordagem B: hospedagem na nuvem (Azure/VPS)`, `Abordagem C: SharePoint + Power Apps + Power Automate`, `Consultas (Notas no Cross, busca de nota, historico de carregamentos)` to the rest of the system?**
  _15 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Banco e Camada Web` be split into smaller, more focused modules?**
  _Cohesion score 0.07211538461538461 - nodes in this community are weakly interconnected._
- **Why does `Config` connect `Config` to `Banco e Camada Web`, `conectar`, `Armazém de Arquivos`, `executavel.py`, `test_executavel.py`, `test_backup.py`, `config.py`?**
  _High betweenness centrality (0.062) - this node is a cross-community bridge._
- **Are the 21 inferred relationships involving `Config` (e.g. with `_conn()` and `main()`) actually correct?**
  _`Config` has 21 INFERRED edges - model-reasoned connections that need verification._
- **Should `Leitura XML e Notas` be split into smaller, more focused modules?**
  _Cohesion score 0.0977891156462585 - nodes in this community are weakly interconnected._