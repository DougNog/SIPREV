# SIPREV — Sistema Inteligente de Previsão de Falhas

Plataforma de Inteligência de Manutenção: um pipeline de Machine Learning
que estima o **risco de falha** de equipamentos industriais a partir do
histórico de manutenção, calcula indicadores (KPIs), gera alertas
priorizados e disponibiliza tudo em um **dashboard administrativo**
(Streamlit) e em um **banco de dados** (SQLite) pronto para evoluir para
PostgreSQL e Power BI.

## Arquitetura

```
DADOS (data/raw/manutencao.csv)
        │
        ▼
PREPROCESSAMENTO (src/preprocessing) — limpeza, validação, relatório de qualidade
        │
        ▼
FEATURE ENGINEERING (src/features) — variáveis derivadas, sem data leakage
        │
        ├──► KPIs (src/indicators) — MTBF, MTTR, disponibilidade, custos...
        │
        ▼
MACHINE LEARNING (src/model) — baseline + Random Forest + XGBoost, seleção automática
        │
        ▼
PREVISÕES (src/prediction) — risco de falha (%) + classificação + alertas
        │
        ▼
BANCO DE DADOS (src/database) — SQLite (data/maintenance_ai.db)
        │
        ▼
DASHBOARD (src/dashboard/app.py) — Streamlit, 6 páginas administrativas
```

Cada etapa é um módulo independente em `src/`, que pode ser executado
isoladamente (`python -m src.pacote.arquivo`) ou em sequência via
`main.py`.

## Estrutura de diretórios

```
maintenance-ai/
├── data/
│   ├── raw/              # dados brutos (manutencao.csv)
│   ├── processed/         # dados tratados, features, KPIs, previsões, alertas
│   │   └── powerbi/        # exportações prontas para o Power BI
│   └── sample/             # reservado para amostras de dados reais futuros
├── notebooks/               # espaço para análises exploratórias ad-hoc
├── src/
│   ├── data/                 # geração da base sintética
│   ├── preprocessing/         # limpeza e validação de qualidade dos dados
│   ├── features/               # feature engineering (sem leakage)
│   ├── indicators/              # cálculo de KPIs de manutenção
│   ├── model/                    # treino, avaliação e seleção do modelo
│   ├── prediction/                # previsão de risco e geração de alertas
│   ├── database/                   # camada de acesso ao banco (SQLite)
│   ├── dashboard/                   # dashboard Streamlit + exportação Power BI
│   └── utils/                        # utilitários (logging)
├── models/                              # modelos treinados (.pkl) + metadados (.json)
├── reports/
│   ├── figures/                          # gráficos gerados (matriz de confusão, feature importance)
│   └── metrics/                           # métricas comparativas dos modelos
├── tests/                                  # testes automatizados (pytest)
├── config/settings.py                       # configuração central (caminhos, RANDOM_STATE, limites de risco)
├── main.py                                   # pipeline principal
├── requirements.txt
├── .gitignore
├── README.md
├── PROJECT_STATUS.md
└── CHANGELOG.md
```

## Como instalar

Pré-requisito: Python 3.10+ no Windows.

```powershell
# 1. Crie o ambiente virtual
python -m venv .venv

# 2. Ative o ambiente
.venv\Scripts\Activate.ps1
# Se der erro de permissão de script, rode uma vez:
# Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned

# 3. Instale as dependências
pip install -r requirements.txt
```

## Como executar

### Pipeline completo (dados → modelo → previsões → banco → Power BI)

```powershell
python main.py
```

Na primeira execução, como ainda não existe uma base real, o pipeline
**gera automaticamente uma base sintética** de ~7.000 registros em
`data/raw/manutencao.csv` (relações plausíveis entre vibração,
temperatura, horas de operação, histórico de falhas e a ocorrência de
falha — não são valores aleatórios independentes).

Opções:

```powershell
python main.py --retrain        # força retreinar o modelo, mesmo se já existir um
python main.py --skip-generate  # não gera dados sintéticos (use com uma base real já colocada em data/raw/manutencao.csv)
```

### Abrir o dashboard administrativo

```powershell
streamlit run src/dashboard/app.py
```

Abre no navegador em `http://localhost:8501`. Páginas disponíveis:
Visão Executiva, Saúde dos Equipamentos, Manutenção Preditiva,
Confiabilidade, Custos, Modelo e **Assistente** (chatbot).

### Assistente (chatbot)

A página "Assistente" responde perguntas em português sobre os dados
já calculados pelo pipeline (`src/assistant/`), em dois modos:

- **Modo local** (padrão): baseado em regras, offline e sem custo.
- **Modo IA** (opcional): usa a API da Groq (modelo GPT-OSS) quando a
  variável `GROQ_API_KEY` está definida. O `iniciar.bat`, na raiz do
  repositório, pede a chave uma vez por computador e a salva no Windows.
  A IA decide quais consultas fazer, mas os números vêm sempre do pipeline.

Exemplos:

- "Quais máquinas precisam de atenção?"
- "Qual o risco do P-101?"
- "Quando devo agendar a manutenção do M-201?"
- "Qual o MTBF do C-301?"
- "Quanto custou a manutenção no total?"
- "Me dê um relatório geral" (também disponível como botão de
  download de um relatório executivo em `.txt`)

Se a pergunta não for reconhecida, o assistente explica o que sabe
responder — ele nunca inventa uma resposta que não pode calcular a
partir dos dados reais do banco.

### Rodar cada etapa isoladamente

```powershell
python -m src.data.generate_synthetic_data   # gera data/raw/manutencao.csv
python -m src.preprocessing.clean_data        # gera data/processed/manutencao_processada.csv
python -m src.features.build_features          # gera data/processed/manutencao_features.csv
python -m src.indicators.calculate_kpis          # gera data/processed/indicadores_equipamentos.csv
python -m src.model.train_model                   # treina e salva o modelo em models/
python -m src.prediction.predict_risk               # gera data/processed/previsoes_equipamentos.csv
python -m src.prediction.alerts                      # gera data/processed/alertas.csv
python -m src.database.load_to_db                     # carrega tudo no SQLite (data/maintenance_ai.db)
python -m src.dashboard.export_powerbi                 # exporta CSVs para data/processed/powerbi/
```

### Rodar os testes

```powershell
pytest
```

## Usando seus próprios dados (substituindo a base sintética)

Quando tiver uma base real, substitua o conteúdo de
`data/raw/manutencao.csv` mantendo as mesmas colunas (o preprocessing
valida o schema automaticamente e avisa se alguma coluna obrigatória
estiver faltando):

```
equipamento, data, area, tipo_equipamento, criticidade, temperatura,
vibracao, corrente, pressao, horas_operacao,
dias_desde_ultima_manutencao, numero_falhas_anteriores,
tipo_manutencao, componente, tempo_parada, custo_manutencao, falhou
```

Depois rode `python main.py --skip-generate --retrain`.

## Modelo de Machine Learning

- **Target:** `falhou` (0 = não falhou, 1 = falhou).
- **Modelos comparados:** DummyClassifier (baseline obrigatório),
  Random Forest e XGBoost.
- **Variáveis do modelo** (`MODEL_FEATURES` em `config/settings.py`):
  vibração e temperatura comparadas à faixa normal do **tipo** de
  equipamento (`vibracao_vs_tipo`, `temperatura_vs_tipo`), horas de
  operação, dias desde a última manutenção e número de falhas
  anteriores. A faixa normal de cada tipo vem dos 6 primeiros meses de
  dados (`MESES_REFERENCIA_TIPO`), usando só leituras anteriores.
- **Divisão temporal:** os 20% de registros mais recentes formam o
  **teste**, usado uma única vez para medir o modelo escolhido.
- **Seleção automática:** validação cruzada temporal (3 janelas
  sucessivas nos 80% anteriores: treina no passado, valida no período
  seguinte). Elimina modelos com recall da falha pior que o baseline;
  entre os aprovados, escolhe o maior PR-AUC médio (com margem de 0.02
  para preferir o modelo mais simples). As métricas de teste ficam em
  `reports/metrics/metricas_modelos.json`.
- **Anti data leakage:** `tempo_parada`, `custo_manutencao`,
  `componente` e `tipo_manutencao` NUNCA são usados como features,
  porque só existem depois que a falha já ocorreu. As features
  derivadas usam apenas leituras **anteriores** a cada registro (há um
  teste automatizado que altera o futuro e confere que o passado não
  muda).
- **Saída:** `predict_proba` convertido em um **índice de risco de 0 a
  100**, classificado como Normal (0-29), Atenção (30-59), Alto risco
  (60-79) ou Crítico (80-100). O índice é uma **nota de prioridade**,
  não a probabilidade real de falha (o modelo usa pesos de classe); a
  taxa real de falha por faixa é salva nos metadados do modelo e
  mostrada na aba Modelo do dashboard.
- **Corte de alerta:** as métricas (recall, precision, matriz de
  confusão) contam como alerta todo índice a partir de 60
  (`LIMIAR_ALERTA`), o mesmo ponto em que o painel passa a dar prazo de
  manutenção.
- **Interpretabilidade:** `feature_importances_` da Random Forest,
  usada para explicar quais variáveis mais pesam no risco de cada
  equipamento.

Métricas atuais: ver [`PROJECT_STATUS.md`](PROJECT_STATUS.md).

## Banco de dados

SQLite (`data/maintenance_ai.db`) para o MVP local, com uma camada de
acesso única em `src/database/db.py` — o resto do código nunca fala
com o SQLite diretamente. Isso permite trocar por PostgreSQL +
SQLAlchemy no futuro alterando só esse arquivo. Tabelas: `equipamentos`,
`historico_manutencao`, `indicadores`, `previsoes`, `alertas`,
`modelos`, `feedback_engenheiro` (preparada para uso futuro).

## Integrações futuras (preparadas, não implementadas)

- **Power BI:** `data/processed/powerbi/*.csv` já ficam prontos a cada
  execução do pipeline para conexão direta. Nenhum `.pbix` é criado por
  aqui.
- **PostgreSQL:** a camada `src/database/db.py` isola o SQLite do resto
  do código propositalmente, para facilitar a migração.
- **Feedback de engenheiros:** tabela `feedback_engenheiro` já existe
  no banco, mas sem formulário nem retreinamento automático — feedback
  não validado nunca deve retreinar o modelo sozinho.
- **Retreinamento:** `src/model/train_model.py` já versiona os modelos
  (`modelo_falha_v1.pkl`, `v2`, `v3`, ...) e nunca sobrescreve uma
  versão anterior.
- **SAP, sensores, APIs:** fora do escopo do MVP local; a validação de
  schema em `src/preprocessing/clean_data.py` é o ponto de entrada para
  plugar uma fonte de dados real no lugar da sintética.

## Estágio atual

Ver [`PROJECT_STATUS.md`](PROJECT_STATUS.md).
