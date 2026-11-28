# PROJECT_STATUS.md

Status do MVP do **SIPREV** (Sistema Inteligente de Previsão de Falhas, antes chamado Maintenance AI). Atualizado a cada mudança relevante.

## Funcionalidades concluídas

- [x] Ambiente configurado (estrutura de pastas, `requirements.txt`, `.gitignore`)
- [x] Geração de dados sintéticos realistas (7.000 registros, 12 equipamentos, relações plausíveis com ruído)
- [x] Pipeline de limpeza e validação de qualidade dos dados (schema, nulos, duplicados, tipos, datas, valores impossíveis — tudo reportado, nada corrigido silenciosamente)
- [x] Feature engineering sem data leakage (documentado explicitamente em `LEAKAGE_COLUMNS`)
- [x] Cálculo de indicadores de manutenção (MTBF, MTTR, disponibilidade, downtime, custos, corretiva x preventiva) por equipamento
- [x] Preparação do dataset para ML (checagem de nulos, tipos, balanceamento, leakage)
- [x] Baseline (DummyClassifier) executado e usado como referência mínima
- [x] Modelo treinado: Random Forest e XGBoost comparados, com seleção automática documentada
- [x] Métricas calculadas além de accuracy: precision, recall, F1, ROC-AUC, PR-AUC, matriz de confusão, falsos negativos em destaque
- [x] Probabilidade de falha (`predict_proba`) convertida em risco 0-100% e classificação (Normal/Atenção/Alto risco/Crítico)
- [x] Modelo salvo com versionamento (`modelo_falha_v1.pkl` + metadados completos em `.json`)
- [x] Banco de dados SQLite funcionando, com camada de acesso isolada (`src/database/db.py`)
- [x] Previsões e indicadores armazenados no banco
- [x] Sistema de alertas funcionando (nível por risco + prioridade combinando risco e criticidade, documentados como conceitos separados)
- [x] Dashboard administrativo funcionando (Streamlit, 7 páginas), testado com `streamlit.testing.v1.AppTest` sem exceções
- [x] Assistente (chatbot baseado em regras, sem IA generativa/custo) respondendo perguntas sobre risco, agendamento de manutenção, KPIs e relatórios — página "Assistente" do dashboard
- [x] Pipeline principal funcionando (`python main.py`, incluindo `--retrain` e `--skip-generate`)
- [x] 44 testes essenciais passando (`pytest`) cobrindo geração de dados, limpeza, features, indicadores, treino, seleção de modelo, alertas, banco e o assistente
- [x] README completo (instalação, execução, arquitetura, como usar dados reais)
- [x] CHANGELOG criado
- [x] Dados exportados prontos para Power BI (`data/processed/powerbi/*.csv`)

## Métricas do modelo atual (v1 — Random Forest)

Dataset sintético, 7.000 registros, split temporal (treino até 2025-05-27, teste a partir daí).

| Modelo | Precision | Recall (falha) | F1 | ROC-AUC | PR-AUC | Falsos Negativos |
|---|---|---|---|---|---|---|
| Baseline (Dummy) | 0.155 | 0.079 | 0.105 | 0.503 | 0.145 | 186 |
| Random Forest ✅ | 0.254 | 0.609 | 0.359 | 0.682 | 0.256 | 79 |
| XGBoost | 0.223 | 0.733 | 0.342 | 0.683 | 0.249 | 54 |

Random Forest foi selecionado automaticamente: recall muito acima do
baseline e o maior PR-AUC dentro da margem de simplicidade definida.
XGBoost tem recall ainda maior (menos falsos negativos) e é uma
alternativa válida caso a prioridade do negócio seja minimizar ao
máximo falhas não detectadas, mesmo com mais falsos alarmes — essa é
uma decisão de negócio que pode ser ajustada no critério de
`select_best_model` em `src/model/train_model.py`.

**Nota:** estas métricas são de um dataset **sintético**. Servem para
validar que o pipeline funciona de ponta a ponta, não para tirar
conclusões sobre equipamentos reais. Ao trocar por dados reais, todas
as métricas devem ser recalculadas.

## Pendências / não implementado neste MVP

- O Assistente entende perguntas por padrões conhecidos (risco, KPIs,
  agendamento, relatório), não linguagem totalmente livre. Se quiser
  uma IA generativa de fato (mais flexível, mas com custo e
  necessidade de chave de API), isso pode ser adicionado depois.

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

- Ajustar o limiar de decisão (threshold) do modelo além do padrão de
  0.5, otimizando para o custo real de um falso negativo vs. falso
  positivo na planta.
- Adicionar mais tipos de equipamento e componentes à base sintética à
  medida que dados reais forem chegando.
- Adicionar autenticação simples ao dashboard, se ele for exposto além
  do uso local.
