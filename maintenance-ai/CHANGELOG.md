# CHANGELOG

Todas as mudanças relevantes do projeto são registradas aqui.

## [0.2.0] — Assistente (chatbot) — 2026-09-17

### Adicionado
- Assistente de manutenção baseado em regras (`src/dashboard/chatbot.py`), sem IA generativa nem chave de API — responde perguntas sobre risco de equipamentos, agendamento de manutenção preditiva, KPIs e gera relatório executivo em texto.
- Nova página "Assistente" no dashboard (`src/dashboard/app.py`), com interface de chat (`st.chat_input`/`st.chat_message`) e botão de download do relatório executivo em `.txt`.
- 11 novos testes (`tests/test_chatbot.py`) cobrindo reconhecimento de equipamento na pergunta, listagem de máquinas em atenção, status de equipamento, agendamento por faixa de risco, KPIs (gerais e por equipamento) e relatório executivo.

### Corrigido
- `_previsoes_enriquecidas` no chatbot: a tabela `previsoes` do banco guarda só risco/classificação/fatores — área, temperatura, vibração etc. não estavam lá. Corrigido enriquecendo com `equipamentos` e a leitura mais recente de `historico_manutencao`, evitando `KeyError` ao perguntar sobre esses campos.

## [0.1.0] — MVP inicial — 2026-09-17

### Adicionado
- Estrutura completa do projeto (`data/`, `src/`, `models/`, `reports/`, `tests/`, `config/`).
- Gerador de dados sintéticos de manutenção industrial (`src/data/generate_synthetic_data.py`), com relações plausíveis (vibração, temperatura, horas de operação, tempo desde manutenção e histórico de falhas aumentando o risco), seed fixa (`RANDOM_STATE = 42`) e taxa de falha calibrada entre 5% e 15%.
- Pipeline de limpeza e validação de qualidade dos dados (`src/preprocessing/clean_data.py`), com relatório detalhado de duplicados, nulos, tipos, datas e valores impossíveis.
- Feature engineering sem data leakage (`src/features/build_features.py`), com colunas de leakage documentadas e nunca usadas como entrada do modelo.
- Cálculo de indicadores de manutenção por equipamento (`src/indicators/calculate_kpis.py`): MTBF, MTTR, disponibilidade, downtime, custos, corretiva x preventiva.
- Treinamento de modelo (`src/model/train_model.py`): baseline (DummyClassifier), Random Forest e XGBoost, com split temporal, métricas completas (incluindo PR-AUC e falsos negativos) e seleção automática documentada. Modelo salvo com versionamento e metadados completos.
- Geração de previsões de risco de falha em % e classificação administrativa (`src/prediction/predict_risk.py`), com explicação dos principais fatores por equipamento.
- Sistema de alertas (`src/prediction/alerts.py`), com nível baseado no risco e prioridade combinando risco + criticidade operacional (conceitos mantidos separados).
- Camada de banco de dados SQLite isolada (`src/database/db.py`) e carga dos dados processados (`src/database/load_to_db.py`).
- Exportação de dados prontos para Power BI (`src/dashboard/export_powerbi.py`).
- Dashboard administrativo em Streamlit com 6 páginas (`src/dashboard/app.py`): Visão Executiva, Saúde dos Equipamentos, Manutenção Preditiva, Confiabilidade, Custos e Modelo.
- Pipeline principal (`main.py`) orquestrando todas as etapas, com flags `--retrain` e `--skip-generate`.
- Suíte de 33 testes automatizados (`pytest`) cobrindo geração de dados, limpeza, features, indicadores, treino/seleção de modelo, alertas e banco de dados.
- Documentação completa (`README.md`, `PROJECT_STATUS.md`, este `CHANGELOG.md`).
