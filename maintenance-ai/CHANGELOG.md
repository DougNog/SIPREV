# CHANGELOG

Todas as mudanças relevantes do projeto são registradas aqui.

## [0.3.0] — Modelo v3 e melhorias do painel — 2026-11-30

### Adicionado
- Setinha (▾) em todos os cards de indicador do dashboard, que abre a explicação do que o card significa (`kpi_card` em `src/dashboard/componentes.py`, textos em `src/dashboard/paginas.py`). Feita com `<details>`, sem JavaScript e acessível pelo teclado.
- Verificação da chave da Groq (`src/assistant/checar_chave.py`): o `iniciar.bat` agora testa a chave na Groq e pede uma nova quando ela é recusada (antes só verificava se havia alguma chave). A chave recusada no `secrets.toml` é comentada para não ter prioridade sobre a nova.
- Aba Modelo: tabela "O que o índice de risco significa na prática", com a taxa real de falha em cada faixa (Normal, Atenção, Alto risco, Crítico), calculada no teste e salva nos metadados do modelo (`taxa_falha_por_faixa`).
- Novas variáveis `vibracao_vs_tipo` e `temperatura_vs_tipo`: o sensor comparado à faixa normal do tipo de equipamento, estimada nos 6 primeiros meses de dados (`MESES_REFERENCIA_TIPO`).
- `LIMIAR_ALERTA` em `config/settings.py`: as métricas do modelo contam como alerta todo índice a partir de 60 (início do Alto risco), o mesmo ponto em que o painel dá prazo de manutenção.
- Testes: verificação da chave da Groq, ausência de leakage nas features (altera o futuro e confere que o passado não muda) e taxa de falha por faixa. Total: 120 testes.

### Alterado
- Modelo v3 (Random Forest): conjunto enxuto de 5 variáveis (`vibracao_vs_tipo`, `temperatura_vs_tipo`, `horas_operacao`, `dias_desde_ultima_manutencao`, `numero_falhas_anteriores`) e árvores regularizadas (`max_depth=8`, `min_samples_leaf=40`). No teste: ROC-AUC 0,684 → 0,706, recall 74% → 83% e precision 21% → 20% (com corte em 60). O teto desta base sintética é ~0,72 de ROC-AUC.
- Seleção do modelo por validação cruzada temporal (3 janelas sucessivas nos 80% de dados mais antigos). O teste (20% mais recentes) passou a ser usado uma única vez, só para medir o modelo já escolhido.
- Fatores de risco exibidos com o nome do sensor (`vibracao`, `temperatura`), para manter as ações recomendadas e os textos do painel.
- README e PROJECT_STATUS atualizados para o modelo v3 (métricas, taxa real por faixa, teto dos dados, assistente híbrido, número de testes).

### Corrigido
- Vazamento de dados do futuro nas features: os desvios por equipamento usavam média e desvio-padrão de todo o histórico, e `uso_acumulado_normalizado` dividia pelo total de horas que o equipamento ainda iria acumular. Agora os desvios usam só leituras anteriores e o uso é dividido por uma vida útil fixa (`HORAS_REFERENCIA_USO = 30.000 h`).
- Métricas otimistas: o mesmo bloco de teste era usado para escolher o modelo e para medir o resultado.
- Faixas do índice na aba Modelo exibidas sem sobreposição (0-29, 30-59, 60-79, 80-100).

### Atenção ao atualizar
- O modelo treinado não vai para o Git. Em cada computador, rode `iniciar.bat retrain` (ou `python main.py --retrain`) uma vez: as variáveis mudaram e um modelo antigo não funciona com elas.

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
