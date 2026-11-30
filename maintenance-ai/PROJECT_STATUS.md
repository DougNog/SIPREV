# PROJECT_STATUS.md

Status do MVP do **SIPREV** (Sistema Inteligente de Previsão de Falhas, antes chamado Maintenance AI). Atualizado a cada mudança relevante.

## Funcionalidades concluídas

- [x] Ambiente configurado (estrutura de pastas, `requirements.txt`, `.gitignore`)
- [x] Geração de dados sintéticos realistas (7.000 registros, 12 equipamentos, relações plausíveis com ruído)
- [x] Pipeline de limpeza e validação de qualidade dos dados (schema, nulos, duplicados, tipos, datas, valores impossíveis — tudo reportado, nada corrigido silenciosamente)
- [x] Feature engineering sem data leakage: colunas de consequência listadas em `LEAKAGE_COLUMNS` e features derivadas calculadas só com leituras anteriores (com teste automatizado)
- [x] Cálculo de indicadores de manutenção (MTBF, MTTR, disponibilidade, downtime, custos, corretiva x preventiva) por equipamento
- [x] Preparação do dataset para ML (checagem de nulos, tipos, balanceamento, leakage)
- [x] Baseline (DummyClassifier) executado e usado como referência mínima
- [x] Modelo treinado: Random Forest e XGBoost comparados, com seleção automática por validação cruzada temporal e teste usado uma única vez
- [x] Métricas calculadas além de accuracy: precision, recall, F1, ROC-AUC, PR-AUC, matriz de confusão, falsos negativos em destaque
- [x] `predict_proba` convertido em índice de risco 0-100 e classificação (Normal/Atenção/Alto risco/Crítico), com a taxa real de falha por faixa medida e exibida no dashboard
- [x] Modelo salvo com versionamento (`modelo_falha_v{N}.pkl` + metadados completos em `.json`; versão atual: v3)
- [x] Banco de dados SQLite funcionando, com camada de acesso isolada (`src/database/db.py`)
- [x] Previsões e indicadores armazenados no banco
- [x] Sistema de alertas funcionando (nível por risco + prioridade combinando risco e criticidade, documentados como conceitos separados)
- [x] Dashboard administrativo funcionando (Streamlit, 7 páginas), testado com `streamlit.testing.v1.AppTest` sem exceções
- [x] Assistente híbrido na página "Assistente" do dashboard: modo IA (Groq, quando há `GROQ_API_KEY`) para perguntas livres e modo local (regras, offline e sem custo) como alternativa e fallback automático. Responde sobre risco, agendamento de manutenção, KPIs e relatórios
- [x] Pipeline principal funcionando (`python main.py`, incluindo `--retrain` e `--skip-generate`)
- [x] 120 testes passando (`pytest`) cobrindo geração de dados, limpeza, features (incluindo ausência de leakage), indicadores, treino, seleção de modelo, alertas, banco, dashboard, assistente e a verificação da chave da Groq
- [x] README completo (instalação, execução, arquitetura, como usar dados reais)
- [x] CHANGELOG criado
- [x] Dados exportados prontos para Power BI (`data/processed/powerbi/*.csv`)

## Métricas do modelo atual (v3 — Random Forest)

Dataset sintético, 7.000 registros. Teste = 20% mais recentes (a partir
de 2025-05-27, 1.400 registros), usado só para medir o modelo já
escolhido. Alerta = índice de risco a partir de 60 (Alto risco).

| Modelo | Precision | Recall (falha) | F1 | ROC-AUC | PR-AUC | Falhas não detectadas | Alarmes falsos |
|---|---|---|---|---|---|---|---|
| Baseline (Dummy) | 0.155 | 0.079 | 0.105 | 0.503 | 0.145 | 186 | 87 |
| Random Forest ✅ | 0.202 | 0.832 | 0.325 | 0.706 | 0.264 | 34 | 665 |
| XGBoost | 0.226 | 0.579 | 0.325 | 0.654 | 0.226 | 85 | 400 |

Random Forest foi selecionado pela validação cruzada temporal: recall
médio de 0,85 contra 0,38 do XGBoost, e o maior PR-AUC médio. No teste
ele detecta **83% das falhas**; em troca, **cerca de 1 em cada 5
alertas** vira falha de fato. Em manutenção, deixar uma falha passar
costuma custar mais que uma inspeção extra.

**O que o índice significa na prática** (taxa real de falha no teste):

| Status | Índice | Falharam de verdade |
|---|---|---|
| Normal | 0 a 29 | 2,7% |
| Atenção | 30 a 59 | 6,8% |
| Alto risco | 60 a 79 | 12,8% |
| Crítico | 80 a 100 | 26,8% |

O índice ordena bem o risco (Crítico falha ~10× mais que Normal), mas
não é uma probabilidade: um índice 80 não significa 80% de chance de
falha.

**Limite dos dados:** a fórmula que gerou os dados sintéticos sorteia a
falha (mesmo um equipamento muito desgastado falha no máximo ~39% das
vezes). Aplicada aos próprios dados, ela atinge ROC-AUC de ~0,72 no
teste — o teto que nenhum modelo pode superar nesta base. O v3 chega a
0,71.

**Evolução:** v1 (ROC-AUC 0,68) → v2 corrigiu vazamento de dados do
futuro nas features e separou validação de teste → v3 passou a comparar
sensores com a faixa normal do tipo de equipamento, reduziu as
variáveis para 5 e regularizou o Random Forest.

**Nota:** estas métricas são de um dataset **sintético**. Servem para
validar que o pipeline funciona de ponta a ponta, não para tirar
conclusões sobre equipamentos reais. Ao trocar por dados reais, todas
as métricas devem ser recalculadas.

## Pendências / não implementado neste MVP

- Comparação com SHAP (mantido como evolução futura, para não
  complicar a primeira versão — `feature_importances_` já cobre a
  necessidade atual de interpretabilidade).
- Formulário de feedback de engenheiros no dashboard (a tabela
  `feedback_engenheiro` já existe no banco, mas sem UI).
- Retreinamento automático a partir de feedback validado (arquitetura
  de versionamento de modelo já preparada, mas o gatilho de
  retreinamento continua manual: `python main.py --retrain`).
- Migração para PostgreSQL (a camada `src/database/db.py` já isola o
  SQLite propositalmente para facilitar essa troca).
- Conexão real com Power BI, SAP, sensores ou APIs externas (fora do
  escopo local; os dados já ficam exportados prontos em
  `data/processed/powerbi/`).

Nenhuma dessas pendências bloqueou a entrega do MVP — todas dependem de
decisões ou acessos que só você pode definir (ex.: credenciais de um
PostgreSQL real, acesso a um sistema SAP, ou uma base de dados real da
fábrica).

## Melhorias futuras sugeridas

- Ajustar o corte de alerta (hoje no índice 60) com base no custo real
  de um falso negativo vs. falso positivo na planta.
- Comparar os sensores com o histórico do próprio tipo de equipamento
  também na ficha do dashboard (hoje a comparação é com a média da
  planta, que mistura tipos com faixas normais diferentes).
- Adicionar mais tipos de equipamento e componentes à base sintética à
  medida que dados reais forem chegando.
- Adicionar autenticação simples ao dashboard, se ele for exposto além
  do uso local.
