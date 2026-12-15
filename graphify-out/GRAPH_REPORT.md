# Graph Report - Sistema-Cross  (2026-12-15)

## Corpus Check
- 69 files · ~43,439 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .css 1, .ini 1)

## Summary
- 854 nodes · 2171 edges · 48 communities (30 shown, 18 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 135 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0cfc9482`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- main.py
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
- test_executavel.py
- pytest
- erros.py
- rotas_admin.py
- criar_schema
- executavel.py
- Excluir nota Em Cross (Admin) — design curto
- Exportar Excel, Admin supremo e cadastro de fornecedores — Design
- rotas_expedicao.py
- config.py
- rotas_lancar.py
- Config
- rotas_tablet.py
- rotas_consulta.py
- cli.py
- auth.py
- test_supremo.py

## God Nodes (most connected - your core abstractions)
1. `ErroNegocio` - 67 edges
2. `Config` - 36 edges
3. `render()` - 34 edges
4. `fazer_xml_nfe()` - 33 edges
5. `create_app()` - 30 edges
6. `cadastrar_xmls()` - 30 edges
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

## Communities (48 total, 18 thin omitted)

### Community 0 - "main.py"
Cohesion: 0.13
Nodes (11): destino_apos_login(), menu_para(), app_factory(), create_app(), login(), login_form(), minha_senha(), minha_senha_form() (+3 more)

### Community 1 - "notas.py"
Cohesion: 0.06
Nodes (60): buscar_notas(), cadastrar_xmls(), carga_inicial(), excluir_nota(), listar_em_cross(), listar_exclusoes(), obter_nota(), Excluir nota Em Cross — plano de implementação (+52 more)

### Community 2 - "Testes de Assinatura"
Cohesion: 0.12
Nodes (33): abrir(), assinar_papel(), assinar_tablet(), bipar(), cancelar(), _carregamento(), estornar(), _exigir_status() (+25 more)

### Community 3 - "atualizacao.py"
Cohesion: 0.08
Nodes (17): baixar(), buscar_ultima(), desfazer(), e_mais_nova(), _encerrar_para_atualizar(), limpar_antigos(), Release, supervisionar() (+9 more)

### Community 4 - "Design e Decisões"
Cohesion: 0.06
Nodes (31): Abordagem B: hospedagem na nuvem (Azure/VPS), Abordagem C: SharePoint + Power Apps + Power Automate, Assinatura do motorista no tablet, Carregamento (Expedicao): abrir, bipar, fechar, reabrir, cancelar, Consultas (Notas no Cross, busca de nota, historico de carregamentos), Controle de Notas do Cross - Design, Guia de identidade visual design-tcm, Estados do carregamento (Aberto/Aguardando assinatura/Assinado/Cancelado) (+23 more)

### Community 5 - "datetime"
Cohesion: 0.25
Nodes (10): _data_da_copia(), fazer_backup(), _limite(), _limpar_arquivos_antigos(), _idade(), preparar(), test_backup_copia_arquivos_novos(), test_backup_copia_banco_consistente() (+2 more)

### Community 6 - "criar_usuario"
Cohesion: 0.07
Nodes (37): alterar_senha(), autenticar(), _conferir_gestao(), conferir_senha(), criar_usuario(), definir_ativo(), hash_senha(), listar_usuarios() (+29 more)

### Community 8 - "rotas_expedicao.py"
Cohesion: 0.16
Nodes (20): formatar_chave(), cnpj(), data_hora(), destinatario(), emitente(), gerar_recibo_pdf(), _t(), de_iso() (+12 more)

### Community 9 - "Templates das Telas"
Cohesion: 0.13
Nodes (24): _admin_abas.html (abas Admin: Usuarios / Carga inicial), _consulta_abas.html (abas Consultas: Notas no Cross / Buscar nota / Carregamentos), _resultado.html (resumo de importacao: cadastrada/duplicada/completada/erro), botao_tema() macro (alternar tema claro/escuro), base.html (layout com sidebar por perfil, topo, avisos), carga_inicial.html (cadastro de notas por chave de acesso), Registro de assinatura em papel (upload de anexo jpg/png/pdf), Ciclo de status do carregamento (ABERTO -> AGUARDANDO_ASSINATURA -> ASSINADO / CANCELADO) (+16 more)

### Community 10 - "test_atualizacao.py"
Cohesion: 0.10
Nodes (22): _cliente(), responder(), Proc, _release_json(), _supervisor(), iniciar(), test_baixar_confere_sha(), test_baixar_recusa_arquivo_que_nao_e_programa() (+14 more)

### Community 11 - "fornecedores.py"
Cohesion: 0.13
Nodes (16): buscar(), cadastrar(), cadastrar_varios(), chave_nome(), definir_ativo(), _limpar(), listar(), migrar_carregamentos() (+8 more)

### Community 12 - "Script de Bipagem"
Cohesion: 0.83
Nodes (3): mostrar(), proxima(), som()

### Community 16 - "test_exportar.py"
Cohesion: 0.14
Nodes (17): linhas(), nome_arquivo(), assinar(), carregar(), entrar(), nfs(), test_ambas_sem_repetir(), test_bipada_em_carregamento_nao_assinado_sai_como_em_cross() (+9 more)

### Community 17 - "test_executavel.py"
Cohesion: 0.08
Nodes (19): caminho(), fechado(), _como_exe(), _ini(), pasta(), _porta_livre(), servidor_falso(), test_abrir_porta_impede_segundo_sistema_na_mesma_porta() (+11 more)

### Community 18 - "pytest"
Cohesion: 0.09
Nodes (37): assinar(), png_assinatura(), test_assinar_aberto_falha(), test_assinar_duas_vezes(), test_assinar_papel_exige_anexo(), test_assinar_tablet(), test_assinatura_quadro_em_branco(), test_assinatura_vazia() (+29 more)

### Community 19 - "erros.py"
Cohesion: 0.08
Nodes (35): Armazem, calcular_dv(), dados_da_chave(), DadosChave, normalizar_chave(), validar_chave(), ChaveInvalida, XMLInvalido (+27 more)

### Community 27 - "rotas_admin.py"
Cohesion: 0.21
Nodes (20): ativo(), ativo_fornecedor(), atualizacao(), atualizar(), cadastrar_fornecedores(), carga(), carga_form(), criar() (+12 more)

### Community 28 - "criar_schema"
Cohesion: 0.12
Nodes (12): copiar_banco(), conectar(), criar_schema(), Exportar Excel, Admin supremo e Fornecedores — Implementation Plan, Global Constraints, test_criar_usuario(), test_cadastrar_recusa_variacao(), test_migracao_junta_grafias() (+4 more)

### Community 29 - "executavel.py"
Cohesion: 0.08
Nodes (18): Atualizador, abrir_porta(), comandos_desinstalar(), comandos_instalar(), _configurar_log(), _e_admin(), EncerramentoSuave, _executar() (+10 more)

### Community 31 - "Excluir nota Em Cross (Admin) — design curto"
Cohesion: 0.29
Nodes (6): Abordagens, Calls minhas (o usuário pode mudar), Como fica, Escopo, Excluir nota Em Cross (Admin) — design curto, Intenção

### Community 32 - "Exportar Excel, Admin supremo e cadastro de fornecedores — Design"
Cohesion: 0.15
Nodes (12): 1. Intenção e porquê, 2. Objetivos, 3. Não-objetivos, 4. Anti-objetivos, 5. Restrições, 6. Abordagens consideradas, 7.1 Exportar Excel, 7.2 Admin supremo (+4 more)

### Community 33 - "rotas_expedicao.py"
Cohesion: 0.25
Nodes (13): abrir(), _acao(), assinar_papel(), cadastrar_fornecedor(), cancelar(), carregamento(), fechar(), pagina() (+5 more)

### Community 34 - "config.py"
Cohesion: 0.16
Nodes (4): _no_onedrive(), _nova_chave(), main(), test_config_recusa_onedrive()

### Community 36 - "rotas_lancar.py"
Cohesion: 0.24
Nodes (8): ResultadoArquivo, baixar_excel(), enviar(), exportar(), exportar_arquivo(), pagina(), resumo(), tela_exportar()

### Community 43 - "Config"
Cohesion: 0.34
Nodes (10): Config, test_caminho_relativo_e_resolvido_na_pasta_do_ini(), test_chave_gerada_fica_gravada(), test_chave_vazia_e_gerada_e_gravada_sem_perder_comentarios(), test_cria_ini_com_padroes(), test_ini_rejeita_pasta_de_dados_no_onedrive(), test_ini_salvo_pelo_bloco_de_notas_com_bom(), test_le_valores_do_ini() (+2 more)

### Community 44 - "rotas_tablet.py"
Cohesion: 0.20
Nodes (4): get_armazem(), get_conn(), assinar_pagina(), fila()

### Community 47 - "rotas_consulta.py"
Cohesion: 0.36
Nodes (6): carregamento(), carregamentos(), em_cross(), nota(), notas(), recibo()

### Community 48 - "cli.py"
Cohesion: 0.31
Nodes (3): _conn(), main(), test_cli_redefinir_senha()

### Community 49 - "auth.py"
Cohesion: 0.27
Nodes (5): exigir(), dep(), Redirecionar, SemPermissao, usuario_atual()

### Community 50 - "test_supremo.py"
Cohesion: 0.31
Nodes (6): admins(), _row(), test_admin_comum_nao_gerencia_admins(), test_ninguem_desativa_o_principal(), test_primeiro_admin_vira_principal(), test_principal_gerencia_admins()

## Knowledge Gaps
- **15 isolated node(s):** `Abordagem B: hospedagem na nuvem (Azure/VPS)`, `Abordagem C: SharePoint + Power Apps + Power Automate`, `Consultas (Notas no Cross, busca de nota, historico de carregamentos)`, `Estados do carregamento (Aberto/Aguardando assinatura/Assinado/Cancelado)`, `Status da nota (Em Cross / Expedido)` (+10 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 227 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **18 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ErroNegocio` connect `Testes de Assinatura` to `main.py`, `notas.py`, `rotas_expedicao.py`, `atualizacao.py`, `rotas_lancar.py`, `config.py`, `criar_usuario`, `test_atualizacao.py`, `fornecedores.py`, `rotas_tablet.py`, `cli.py`, `test_exportar.py`, `pytest`, `erros.py`, `test_supremo.py`, `rotas_admin.py`, `criar_schema`?**
  _High betweenness centrality (0.116) - this node is a cross-community bridge._
- **Are the 16 inferred relationships involving `ErroNegocio` (e.g. with `assinar()` and `Exportar Excel, Admin supremo e Fornecedores — Implementation Plan`) actually correct?**
  _`ErroNegocio` has 16 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Abordagem B: hospedagem na nuvem (Azure/VPS)`, `Abordagem C: SharePoint + Power Apps + Power Automate`, `Consultas (Notas no Cross, busca de nota, historico de carregamentos)` to the rest of the system?**
  _15 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13230769230769232 - nodes in this community are weakly interconnected._
- **Why does `criar_schema()` connect `criar_schema` to `main.py`, `Exportar Excel, Admin supremo e cadastro de fornecedores — Design`, `config.py`, `Testes de Assinatura`, `notas.py`, `datetime`, `criar_usuario`, `fornecedores.py`, `cli.py`, `test_supremo.py`?**
  _High betweenness centrality (0.038) - this node is a cross-community bridge._
- **Are the 10 inferred relationships involving `Config` (e.g. with `main()` and `test_caminho_relativo_e_resolvido_na_pasta_do_ini()`) actually correct?**
  _`Config` has 10 INFERRED edges - model-reasoned connections that need verification._
- **Should `notas.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06134371957156767 - nodes in this community are weakly interconnected._