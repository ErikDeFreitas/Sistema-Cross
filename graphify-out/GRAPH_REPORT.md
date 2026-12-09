# Graph Report - Sistema-Cross  (2026-12-09)

## Corpus Check
- 69 files · ~40,154 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .css 1, .ini 1)

## Summary
- 824 nodes · 2108 edges · 39 communities (21 shown, 18 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 129 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `669f2675`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- rotas_admin.py
- notas.py
- Testes de Assinatura
- atualizacao.py
- Design e Decisões
- datetime
- criar_usuario
- rotas_expedicao.py
- Templates das Telas
- test_atualizacao.py
- fornecedores.py
- Script de Bipagem
- test_exportar.py
- Config
- pytest
- erros.py
- app/__init__.py
- CLAUDE.md
- conftest.py
- rotas_expedicao.py
- Excluir nota Em Cross (Admin) — design curto
- Exportar Excel, Admin supremo e cadastro de fornecedores — Design

## God Nodes (most connected - your core abstractions)
1. `ErroNegocio` - 66 edges
2. `Config` - 36 edges
3. `render()` - 34 edges
4. `fazer_xml_nfe()` - 33 edges
5. `cadastrar_xmls()` - 30 edges
6. `create_app()` - 30 edges
7. `criar_usuario()` - 30 edges
8. `criar_schema()` - 26 edges
9. `conectar()` - 25 edges
10. `png_assinatura()` - 23 edges

## Surprising Connections (you probably didn't know these)
- `Exportar Excel, Admin supremo e Fornecedores — Implementation Plan` --references--> `ErroNegocio`  [INFERRED]
  docs/superpowers/plans/2026-11-27-exportar-supremo-fornecedores.md → app/erros.py
- `Task 1: Admin supremo` --references--> `ErroNegocio`  [INFERRED]
  docs/superpowers/plans/2026-11-27-exportar-supremo-fornecedores.md → app/erros.py
- `Task 4: Exportar Excel` --references--> `ErroNegocio`  [INFERRED]
  docs/superpowers/plans/2026-11-27-exportar-supremo-fornecedores.md → app/erros.py
- `Task 1: Admin supremo` --references--> `conn()`  [INFERRED]
  docs/superpowers/plans/2026-11-27-exportar-supremo-fornecedores.md → tests/conftest.py
- `Task 1: Regra de exclusão e tabela` --references--> `fechado()`  [INFERRED]
  docs/superpowers/plans/2026-12-09-excluir-nota.md → tests/test_assinatura.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Camada web (Tasks 8-11) sobre os modulos de negocio** — docs_superpowers_plans_2026_11_27_controle_cross_task8_web_auth, docs_superpowers_plans_2026_11_27_controle_cross_task9_web_lancar_consulta, docs_superpowers_plans_2026_11_27_controle_cross_task10_web_expedicao, docs_superpowers_plans_2026_11_27_controle_cross_task11_web_tablet [EXTRACTED 1.00]
- **Ciclo de vida da nota: Gate -> Em Cross -> carregamento -> assinatura -> recibo** — docs_2026_11_27_controle_cross_design_entrada_gate, docs_2026_11_27_controle_cross_design_status_nota, docs_2026_11_27_controle_cross_design_carregamento, docs_2026_11_27_controle_cross_design_assinatura_tablet, docs_2026_11_27_controle_cross_design_recibo [EXTRACTED 1.00]
- **Telas da secao Consultas que compartilham _consulta_abas** — app_web_templates__consulta_abas_template, app_web_templates_em_cross_template, app_web_templates_notas_template, app_web_templates_nota_template, app_web_templates_carregamentos_template, app_web_templates_carregamento_template [EXTRACTED 1.00]
- **Backup e configuracao do servidor** — readme_variaveis_de_ambiente, readme_agendamento_backup, readme_restaurar_backup, docs_2026_11_27_controle_cross_design_infraestrutura_backup, docs_superpowers_plans_2026_11_27_controle_cross_task7_backup_config_cli [INFERRED 0.85]
- **Entrada de notas no Cross (XML via Lancar ou chave via Carga inicial) com resumo _resultado** — app_web_templates_lancar_template, app_web_templates_carga_inicial_template, app_web_templates__resultado_template, app_web_templates_carga_inicial_carga_inicial_por_chave [INFERRED 0.85]
- **Fluxo do carregamento: abrir, bipar, fechar, assinar no tablet, recibo/consulta** — app_web_templates_expedicao_template, app_web_templates_carregamento_bipagem_template, app_web_templates_tablet_fila_template, app_web_templates_tablet_assinar_template, app_web_templates_carregamento_template [INFERRED 0.85]

## Communities (39 total, 18 thin omitted)

### Community 0 - "rotas_admin.py"
Cohesion: 0.05
Nodes (50): Atualizador, destino_apos_login(), exigir(), dep(), menu_para(), Redirecionar, SemPermissao, usuario_atual() (+42 more)

### Community 1 - "notas.py"
Cohesion: 0.07
Nodes (59): NotaXML, buscar_notas(), _cadastrar_um(), cadastrar_xmls(), carga_inicial(), excluir_nota(), _filtro(), _gravar_itens() (+51 more)

### Community 2 - "Testes de Assinatura"
Cohesion: 0.12
Nodes (34): abrir(), assinar_papel(), assinar_tablet(), bipar(), cancelar(), _carregamento(), estornar(), _exigir_status() (+26 more)

### Community 3 - "atualizacao.py"
Cohesion: 0.13
Nodes (12): baixar(), buscar_ultima(), copiar_banco(), desfazer(), e_mais_nova(), _encerrar_para_atualizar(), limpar_antigos(), Release (+4 more)

### Community 4 - "Design e Decisões"
Cohesion: 0.06
Nodes (31): Abordagem B: hospedagem na nuvem (Azure/VPS), Abordagem C: SharePoint + Power Apps + Power Automate, Assinatura do motorista no tablet, Carregamento (Expedicao): abrir, bipar, fechar, reabrir, cancelar, Consultas (Notas no Cross, busca de nota, historico de carregamentos), Controle de Notas do Cross - Design, Guia de identidade visual design-tcm, Estados do carregamento (Aberto/Aguardando assinatura/Assinado/Cancelado) (+23 more)

### Community 5 - "datetime"
Cohesion: 0.06
Nodes (30): _data_da_copia(), fazer_backup(), _limite(), _limpar_arquivos_antigos(), main(), conectar(), criar_schema(), Exportar Excel, Admin supremo e Fornecedores — Implementation Plan (+22 more)

### Community 6 - "criar_usuario"
Cohesion: 0.07
Nodes (36): alterar_senha(), autenticar(), _conferir_gestao(), conferir_senha(), criar_usuario(), definir_ativo(), hash_senha(), listar_usuarios() (+28 more)

### Community 8 - "rotas_expedicao.py"
Cohesion: 0.13
Nodes (21): formatar_chave(), linhas(), nome_arquivo(), cnpj(), data_hora(), destinatario(), emitente(), gerar_recibo_pdf() (+13 more)

### Community 9 - "Templates das Telas"
Cohesion: 0.13
Nodes (24): _admin_abas.html (abas Admin: Usuarios / Carga inicial), _consulta_abas.html (abas Consultas: Notas no Cross / Buscar nota / Carregamentos), _resultado.html (resumo de importacao: cadastrada/duplicada/completada/erro), botao_tema() macro (alternar tema claro/escuro), base.html (layout com sidebar por perfil, topo, avisos), carga_inicial.html (cadastro de notas por chave de acesso), Registro de assinatura em papel (upload de anexo jpg/png/pdf), Ciclo de status do carregamento (ABERTO -> AGUARDANDO_ASSINATURA -> ASSINADO / CANCELADO) (+16 more)

### Community 10 - "test_atualizacao.py"
Cohesion: 0.09
Nodes (22): _cliente(), responder(), Proc, _release_json(), _supervisor(), iniciar(), test_baixar_confere_sha(), test_baixar_recusa_arquivo_que_nao_e_programa() (+14 more)

### Community 11 - "fornecedores.py"
Cohesion: 0.22
Nodes (12): buscar(), cadastrar(), cadastrar_varios(), chave_nome(), definir_ativo(), _limpar(), listar(), migrar_carregamentos() (+4 more)

### Community 12 - "Script de Bipagem"
Cohesion: 0.83
Nodes (3): mostrar(), proxima(), som()

### Community 16 - "test_exportar.py"
Cohesion: 0.23
Nodes (14): assinar(), carregar(), entrar(), nfs(), test_ambas_sem_repetir(), test_bipada_em_carregamento_nao_assinado_sai_como_em_cross(), test_cancelado_volta_a_ser_em_cross(), test_em_cross_dias_ate_hoje() (+6 more)

### Community 17 - "Config"
Cohesion: 0.05
Nodes (38): _conn(), Config, caminho(), _no_onedrive(), _nova_chave(), comandos_desinstalar(), comandos_instalar(), _configurar_log() (+30 more)

### Community 18 - "pytest"
Cohesion: 0.08
Nodes (38): assinar(), png_assinatura(), test_assinar_aberto_falha(), test_assinar_duas_vezes(), test_assinar_papel_exige_anexo(), test_assinar_tablet(), test_assinatura_quadro_em_branco(), test_assinatura_vazia() (+30 more)

### Community 19 - "erros.py"
Cohesion: 0.12
Nodes (27): calcular_dv(), dados_da_chave(), DadosChave, validar_chave(), ChaveInvalida, XMLInvalido, ItemNota, _num() (+19 more)

### Community 20 - "app/__init__.py"
Cohesion: 0.12
Nodes (10): _cliente_factory(), _ligar(), test_atualizar_copia_banco_baixa_e_pede_reinicio(), test_atualizar_quando_ja_esta_na_ultima(), test_tela_mostra_versao_nova_com_notas_escapadas(), test_tela_sem_versao_nova(), _form(), test_expedicao_cadastra_novo_com_aviso_de_parecido() (+2 more)

### Community 28 - "conftest.py"
Cohesion: 0.12
Nodes (9): Armazem, armazem(), cadastrar_fornecedores_teste(), conn(), ids(), nota(), _f(), web() (+1 more)

### Community 29 - "rotas_expedicao.py"
Cohesion: 0.25
Nodes (13): abrir(), _acao(), assinar_papel(), cadastrar_fornecedor(), cancelar(), carregamento(), fechar(), pagina() (+5 more)

### Community 31 - "Excluir nota Em Cross (Admin) — design curto"
Cohesion: 0.29
Nodes (6): Abordagens, Calls minhas (o usuário pode mudar), Como fica, Escopo, Excluir nota Em Cross (Admin) — design curto, Intenção

### Community 32 - "Exportar Excel, Admin supremo e cadastro de fornecedores — Design"
Cohesion: 0.15
Nodes (12): 1. Intenção e porquê, 2. Objetivos, 3. Não-objetivos, 4. Anti-objetivos, 5. Restrições, 6. Abordagens consideradas, 7.1 Exportar Excel, 7.2 Admin supremo (+4 more)

## Knowledge Gaps
- **15 isolated node(s):** `Abordagem B: hospedagem na nuvem (Azure/VPS)`, `Abordagem C: SharePoint + Power Apps + Power Automate`, `Consultas (Notas no Cross, busca de nota, historico de carregamentos)`, `Estados do carregamento (Aberto/Aguardando assinatura/Assinado/Cancelado)`, `Status da nota (Em Cross / Expedido)` (+10 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 216 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **18 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ErroNegocio` connect `Testes de Assinatura` to `rotas_admin.py`, `notas.py`, `atualizacao.py`, `datetime`, `criar_usuario`, `rotas_expedicao.py`, `test_atualizacao.py`, `fornecedores.py`, `test_exportar.py`, `pytest`, `erros.py`, `rotas_expedicao.py`?**
  _High betweenness centrality (0.121) - this node is a cross-community bridge._
- **Are the 16 inferred relationships involving `ErroNegocio` (e.g. with `assinar()` and `Exportar Excel, Admin supremo e Fornecedores — Implementation Plan`) actually correct?**
  _`ErroNegocio` has 16 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Abordagem B: hospedagem na nuvem (Azure/VPS)`, `Abordagem C: SharePoint + Power Apps + Power Automate`, `Consultas (Notas no Cross, busca de nota, historico de carregamentos)` to the rest of the system?**
  _15 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `rotas_admin.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05307017543859649 - nodes in this community are weakly interconnected._
- **Why does `criar_schema()` connect `datetime` to `rotas_admin.py`, `Exportar Excel, Admin supremo e cadastro de fornecedores — Design`, `Testes de Assinatura`, `criar_usuario`, `fornecedores.py`, `Config`, `conftest.py`?**
  _High betweenness centrality (0.039) - this node is a cross-community bridge._
- **Are the 10 inferred relationships involving `Config` (e.g. with `main()` and `test_caminho_relativo_e_resolvido_na_pasta_do_ini()`) actually correct?**
  _`Config` has 10 INFERRED edges - model-reasoned connections that need verification._
- **Should `notas.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06596491228070175 - nodes in this community are weakly interconnected._