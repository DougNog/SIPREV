# Graph Report - ML-Industrial  (2026-11-28)

## Corpus Check
- 60 files · ~41,707 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 8 file(s) not represented in the graph (top: (none) 6, .bat 1, .toml 1)

## Summary
- 683 nodes · 1710 edges · 31 communities (18 shown, 13 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 101 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a59ecfae`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- paginas.py
- train_model.py
- BaseConhecimento
- test_assistente.py
- graficos.py
- test_chatbot.py
- AssistenteLocal
- clean_dataset
- app.py
- Maintenance AI
- pandas
- ia.py
- Maintenance AI — Inteligência de Manutenção Industrial
- Primeira vez
- Maintenance AI — Resumo Geral do Projeto
- test_dashboard.py
- Sprint 1 — MVP do Maintenance AI
- [0.2.0] — Assistente (chatbot) — 2026-09-17
- CLAUDE.md

## God Nodes (most connected - your core abstractions)
1. `BaseConhecimento` - 52 edges
2. `AssistenteLocal` - 34 edges
3. `num()` - 32 edges
4. `Resposta` - 29 edges
5. `_vazio()` - 23 edges
6. `indice()` - 20 edges
7. `pagina_equipamentos()` - 19 edges
8. `Assistente` - 17 edges
9. `Entendimento` - 17 edges
10. `generate_synthetic_dataset()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `Métricas do modelo atual (v1 — Random Forest)` --references--> `select_best_model()`  [INFERRED]
  maintenance-ai/PROJECT_STATUS.md → maintenance-ai/src/model/train_model.py
- `Assistente` --uses--> `AssistenteIA`  [INFERRED]
  maintenance-ai/src/assistant/__init__.py → maintenance-ai/src/assistant/ia.py
- `Assistente` --uses--> `AssistenteLocal`  [INFERRED]
  maintenance-ai/src/assistant/__init__.py → maintenance-ai/src/assistant/local.py
- `de_especificacao()` --uses--> `Grafico`  [INFERRED]
  maintenance-ai/src/dashboard/graficos.py → maintenance-ai/src/assistant/resposta.py
- `test_entender_extrai_varias_tags_filtros_e_periodo()` --calls--> `entender()`  [EXTRACTED]
  maintenance-ai/tests/test_assistente.py → maintenance-ai/src/assistant/nlu.py

## Import Cycles
- None detected.

## Communities (31 total, 13 thin omitted)

### Community 0 - "paginas.py"
Cohesion: 0.06
Nodes (56): nome_fator(), brl(), brl_compacto(), horas(), num(), _ok(), pct(), pct_100() (+48 more)

### Community 1 - "train_model.py"
Cohesion: 0.07
Nodes (27): _equipment_type(), generate_equipment_metadata(), generate_synthetic_dataset(), main(), _sigmoid(), _standardize(), check_dataset_health(), evaluate_model() (+19 more)

### Community 2 - "BaseConhecimento"
Cohesion: 0.09
Nodes (12): BaseConhecimento, juntar(), _vazio(), plural(), sugestoes_iniciais(), dados(), test_barras_por_equipamento_somam_o_total_da_ficha(), test_custos_incluem_todos_os_tipos_e_somam_100() (+4 more)

### Community 4 - "test_assistente.py"
Cohesion: 0.07
Nodes (35): Assistente, _chave_api(), pagina_assistente(), assistente(), ClienteArgumentoInvalido, ClienteFalso, ClienteModeloDesligado, ClienteQuebrado (+27 more)

### Community 5 - "graficos.py"
Cohesion: 0.09
Nodes (25): _altura(), barras_simples(), custo_mensal_por_tipo(), custo_por_equipamento(), de_especificacao(), disponibilidade_meta(), eixo_mensal(), eixo_moeda() (+17 more)

### Community 6 - "test_chatbot.py"
Cohesion: 0.11
Nodes (25): _contem(), corrigir_digitacao(), entender(), _extrair_periodo(), extrair_tags(), normalizar(), _extrair_equipamento(), gerar_relatorio_executivo() (+17 more)

### Community 7 - "AssistenteLocal"
Cohesion: 0.17
Nodes (10): indice(), AssistenteLocal, cap(), _descrever_filtros(), formatar_valor(), Entendimento, Grafico, Resposta (+2 more)

### Community 8 - "clean_dataset"
Cohesion: 0.13
Nodes (13): check_schema(), clean_dataset(), load_raw_data(), main(), print_report(), test_check_schema_detects_missing_column(), test_check_schema_ok_when_complete(), test_clean_dataset_falhou_is_int() (+5 more)

### Community 9 - "app.py"
Cohesion: 0.07
Nodes (27): carregar_dados(), carregar_metadados_modelo(), criar_paginas(), data_referencia(), filtrar(), filtros_laterais(), _limpar_filtros(), main() (+19 more)

### Community 11 - "Maintenance AI"
Cohesion: 0.09
Nodes (19): Funcionalidades concluídas, Melhorias futuras sugeridas, Métricas do modelo atual (v1 — Random Forest), Pendências / não implementado neste MVP, Abrir o dashboard administrativo, Arquitetura, Assistente (chatbot), Banco de dados (+11 more)

### Community 12 - "pandas"
Cohesion: 0.06
Nodes (28): existe_modelo_treinado(), main(), run_step(), classificar_risco(), Metrica, main(), build_features(), main() (+20 more)

### Community 13 - "ia.py"
Cohesion: 0.14
Nodes (6): AssistenteIA, chave_api_configurada(), _df_para_json(), _ferramentas_openai(), _limpar(), _modelo_indisponivel()

### Community 14 - "Maintenance AI — Inteligência de Manutenção Industrial"
Cohesion: 0.12
Nodes (16): Assistente de manutenção, Autor, Como funciona, Como rodar, Estrutura do repositório, Funcionalidades, Jeito mais fácil: `iniciar.bat`, Passo a passo manual (+8 more)

### Community 15 - "Primeira vez"
Cohesion: 0.13
Nodes (14): 1. Ir para a pasta e ver quais versões de Python existem, 2. Criar o ambiente virtual, 3. Ativar o ambiente, 4. Instalar as bibliotecas, 5. Rodar o pipeline, 6. Abrir o painel, 7. Rodar os testes (opcional), Assistente com IA (opcional) (+6 more)

### Community 17 - "Maintenance AI — Resumo Geral do Projeto"
Cohesion: 0.15
Nodes (12): Como funciona, Escopo atual, O que mudou em outubro de 2026, O que é, Principais resultados (base sintética), Problema que resolve, Repositório, Riscos e limitações (+4 more)

### Community 18 - "test_dashboard.py"
Cohesion: 0.22
Nodes (6): _data_referencia(), test_data_de_referencia_nao_muda_com_filtro(), test_pagina_abre_sem_erro(), test_paginas_com_filtros(), test_selecionar_todas_as_opcoes_equivale_a_sem_filtro(), _texto()

### Community 19 - "Sprint 1 — MVP do Maintenance AI"
Cohesion: 0.20
Nodes (9): 1. Objetivo da Sprint, 2. Backlog da Sprint, 3. Entregas, 4. Resultados do modelo (teste: 1.400 registros a partir de 27/05/2025), 5. Resultados operacionais (base sintética), 6. Definition of Done — conferência, 7. Retrospectiva, 8. Proposta de backlog — Sprint 2 (+1 more)

### Community 21 - "[0.2.0] — Assistente (chatbot) — 2026-09-17"
Cohesion: 0.29
Nodes (6): [0.1.0] — MVP inicial — 2026-09-17, [0.2.0] — Assistente (chatbot) — 2026-09-17, Adicionado, Adicionado, CHANGELOG, Corrigido

## Knowledge Gaps
- **13 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `BaseConhecimento` connect `BaseConhecimento` to `paginas.py`, `test_assistente.py`, `test_chatbot.py`, `AssistenteLocal`, `app.py`, `pandas`, `ia.py`?**
  _High betweenness centrality (0.078) - this node is a cross-community bridge._
- **Should `paginas.py` be split into smaller, more focused modules?**
  _Cohesion score 0.057623762376237626 - nodes in this community are weakly interconnected._
- **Why does `select_best_model()` connect `train_model.py` to `Maintenance AI`?**
  _High betweenness centrality (0.058) - this node is a cross-community bridge._
- **Should `train_model.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06894049346879536 - nodes in this community are weakly interconnected._
- **Why does `Métricas do modelo atual (v1 — Random Forest)` connect `Maintenance AI` to `train_model.py`?**
  _High betweenness centrality (0.053) - this node is a cross-community bridge._
- **Should `BaseConhecimento` be split into smaller, more focused modules?**
  _Cohesion score 0.08552188552188553 - nodes in this community are weakly interconnected._
- **Should `test_assistente.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06638714185883997 - nodes in this community are weakly interconnected._