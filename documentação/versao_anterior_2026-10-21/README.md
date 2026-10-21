# Maintenance AI — Inteligência de Manutenção Industrial

Sistema que usa **Machine Learning** para prever quais equipamentos de uma fábrica têm mais chance de falhar. Assim, a manutenção pode ser planejada **antes** da quebra.

A partir do histórico de manutenção, ele:

- calcula o **risco de falha (0–100%)** de cada máquina e explica o que está puxando esse risco;
- gera **alertas priorizados** e um **plano de manutenção** com prazos;
- calcula os **indicadores de manutenção** (MTBF, MTTR, disponibilidade, custos, paradas);
- mostra tudo em um **painel web** com um **assistente** que responde perguntas em português.

![Visão geral do painel](maintenance-ai/docs/img/visao_geral.png)

> ⚠️ **Status:** MVP concluído (Sprint 1). Por enquanto, os dados são **sintéticos**: 7.000 registros simulados de 12 equipamentos. Eles servem para validar o sistema de ponta a ponta. A troca por dados reais da planta está prevista na Sprint 2.

---

## Sumário

- [Funcionalidades](#funcionalidades)
- [Telas](#telas)
- [Como rodar](#como-rodar)
- [Assistente de manutenção](#assistente-de-manutenção)
- [Como funciona](#como-funciona)
- [Resultados do modelo](#resultados-do-modelo)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Usando dados reais](#usando-dados-reais)
- [Testes](#testes)
- [Roadmap](#roadmap)
- [Tecnologias](#tecnologias)

---

## Funcionalidades

| | |
|---|---|
| **Previsão de falhas** | Risco de 0 a 100% por equipamento: Normal (0–30), Atenção (30–60), Alto risco (60–80) ou Crítico (80–100) |
| **Motivo do risco** | Mostra quais sensores e fatores mais pesam na previsão (vibração, temperatura, falhas anteriores…) e compara com a média da planta |
| **O que fazer** | Recomendações de ação por equipamento e plano de manutenção com prazos: Crítico imediato, Alto risco 7 dias, Atenção 21 dias, Normal 60 dias |
| **Indicadores** | MTBF, MTTR, disponibilidade, downtime, custos e corretiva × preventiva, por equipamento e por área |
| **Painel web** | 7 telas, filtros por área, tipo e criticidade, e gráficos interativos |
| **Assistente** | Chat em português que responde sobre risco, causas, ações, KPIs, custos e tendências, com tabelas e gráficos |
| **Power BI** | Dados exportados em CSV, prontos para relatórios |

---

## Telas

O painel segue o princípio das telas de sala de controle (ISA-101): a interface é neutra e **a cor só aparece onde há problema**. Assim, o olho vai direto para a máquina que precisa de ação.

| Tela | O que mostra |
|---|---|
| **Visão geral** | Quadro da planta com todos os equipamentos por área, indicadores e "onde agir primeiro" |
| **Equipamentos** | Ficha completa: medidor de risco, motivo, ações, histórico dos sensores com as falhas marcadas e componentes que mais falham |
| **Manutenção preditiva** | Plano de manutenção priorizado e matriz risco × criticidade |
| **Confiabilidade** | Pareto de falhas, MTBF × MTTR e disponibilidade por equipamento |
| **Custos** | Custo mensal (corretiva × preventiva), por equipamento e por área |
| **Modelo** | Como o modelo acerta, explicado em linguagem simples, matriz de confusão e comparação entre modelos |
| **Assistente** | Chat com o assistente de manutenção |

<details>
<summary><b>Ver mais telas</b></summary>

**Ficha do equipamento**

![Ficha do equipamento](maintenance-ai/docs/img/ficha_equipamento.png)

**Manutenção preditiva**

![Manutenção preditiva](maintenance-ai/docs/img/manutencao_preditiva.png)

**Assistente**

![Assistente](maintenance-ai/docs/img/assistente.png)

</details>

---

## Como rodar

Pré-requisito: **Python 3.10+** (testado no Windows com PowerShell).

```powershell
# 1. Clonar o repositório
git clone https://github.com/DougNog/ML-Industrial.git
cd ML-Industrial\maintenance-ai

# 2. Criar e ativar o ambiente virtual
python -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Instalar as dependências
pip install -r requirements.txt

# 4. Rodar o pipeline (gera os dados, treina o modelo, calcula previsões e alertas)
python main.py

# 5. Abrir o painel
streamlit run src/dashboard/app.py
```

O painel abre em **http://localhost:8501**.

**Opções do pipeline**

```powershell
python main.py --retrain        # força um novo treino do modelo
python main.py --skip-generate  # não gera dados sintéticos (use com dados reais)
```

<details>
<summary><b>Problemas comuns</b></summary>

- **`Activate.ps1` bloqueado por permissão:** rode uma vez `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`.
- **`Fatal error in launcher: Unable to create process`:** a pasta `.venv` foi copiada ou movida de outro lugar. Rode `deactivate`, apague com `Remove-Item -Recurse -Force .venv` e crie de novo (passo 2).
- **Aviso `InconsistentVersionWarning` do scikit-learn:** o modelo foi salvo com outra versão da biblioteca. Rode `python main.py --retrain`.
- **Atalho:** se o comando `streamlit` não for encontrado, use `python -m streamlit run src/dashboard/app.py`.

</details>

---

## Assistente de manutenção

O assistente funciona em **dois modos**:

| Modo | Quando é usado | Características |
|---|---|---|
| **Local** | Padrão, sem configuração | Offline e sem custo. Os dados não saem do computador |
| **IA (Groq)** | Quando há uma chave de API configurada | Entende qualquer pergunta e combina várias consultas. Os números continuam vindo dos dados do sistema |

Nos dois modos, **nenhum número é inventado**: toda resposta vem de consultas aos dados do pipeline. Se a IA falhar, o sistema responde automaticamente pelo modo local.

**Exemplos de perguntas**

```
Quais máquinas precisam de atenção?
Qual o risco do M-201 e por quê?
O que devo fazer com o AG-401?
Compare P-101 e P-102
Top 3 equipamentos com mais falhas em 2025
Qual o pior MTBF por área?
Quais bombas estão em alto risco?
Como evoluiu a vibração do M-201?
Quanto gastamos com corretiva nos últimos 6 meses?
Monte o plano de manutenção
```

O modo local também entende continuações da conversa ("e a temperatura dele?") e pequenos erros de digitação.

**Ativar o modo IA (opcional)**

Crie o arquivo `maintenance-ai/.streamlit/secrets.toml`, que já está no `.gitignore` e nunca vai para o repositório:

```toml
GROQ_API_KEY = "gsk_sua-chave-aqui"
```

Ou defina a variável de ambiente `GROQ_API_KEY`. A chave é criada em [console.groq.com/keys](https://console.groq.com/keys) e aparece só uma vez, no momento da criação.

No painel dá para escolher o modelo. Todos suportam chamada de ferramentas:

| Modelo | Quando usar |
|---|---|
| `llama-3.3-70b-versatile` (padrão) | Equilíbrio entre qualidade e velocidade |
| `openai/gpt-oss-120b` | Respostas mais elaboradas |
| `openai/gpt-oss-20b` | O mais rápido |
| `llama-3.1-8b-instant` | Leve, para perguntas simples |

---

## Como funciona

```
Histórico de manutenção (data/raw/manutencao.csv)
        │
        ▼
Limpeza e validação ── duplicados, nulos, datas e valores impossíveis
        │
        ▼
Preparação das variáveis ── só informações conhecidas ANTES da falha
        │
        ├──► Indicadores (MTBF, MTTR, disponibilidade, custos)
        │
        ▼
Modelo de ML ── compara Baseline, Random Forest e XGBoost e escolhe o melhor
        │
        ▼
Risco de falha (%) + motivo + alertas priorizados
        │
        ▼
Banco de dados (SQLite) ──► Painel (Streamlit) · Assistente · Power BI (CSV)
```

**Cuidados de Machine Learning**

- **Separação por tempo:** o modelo é treinado com dados antigos e testado com dados recentes, para não usar o futuro para prever o passado.
- **Sem vazamento de informação (data leakage):** custo, tempo de parada, componente e tipo de manutenção **não** entram no modelo, porque só são conhecidos depois da falha.
- **Baseline obrigatório:** o modelo só é aceito se detectar mais falhas que um palpite aleatório.
- **Foco em não deixar falha passar:** a escolha prioriza recall e PR-AUC, não acurácia.

---

## Resultados do modelo

Modelo em uso: **Random Forest**. Teste com 1.400 registros recentes, em dados sintéticos.

| Modelo | Falhas detectadas (recall) | Alertas corretos (precision) | ROC-AUC | Falhas não detectadas |
|---|---|---|---|---|
| Baseline (palpite) | 8% | 16% | 0,50 | 186 |
| **Random Forest** ✅ | **78%** | **21%** | **0,68** | **44** |
| XGBoost | 70% | 22% | 0,68 | 61 |

Em palavras simples: **de cada 100 falhas reais, o modelo antecipa 78**. O lado ruim é que, de cada 5 alertas, cerca de 1 vira falha de fato. Reduzir esses alarmes falsos é o primeiro item da Sprint 2.

> Os números vêm de dados simulados. Eles mostram que o sistema funciona, não o desempenho em equipamentos reais. Com dados reais, tudo é recalculado.

---

## Estrutura do repositório

```
ML-Industrial/
├── documentação/                  # documentação do projeto (Word)
└── maintenance-ai/
    ├── main.py                    # pipeline completo
    ├── requirements.txt
    ├── config/settings.py         # caminhos, faixas de risco e parâmetros
    ├── data/
    │   ├── raw/                   # dados brutos (manutencao.csv)
    │   └── processed/             # dados tratados, previsões, alertas e CSVs do Power BI
    ├── models/                    # modelos treinados (.pkl) + metadados (.json)
    ├── reports/                   # métricas e gráficos do treino
    ├── docs/                      # documentos das sprints e imagens do README
    ├── src/
    │   ├── data/                  # geração dos dados sintéticos
    │   ├── preprocessing/         # limpeza e validação
    │   ├── features/              # preparação das variáveis do modelo
    │   ├── indicators/            # cálculo dos indicadores (KPIs)
    │   ├── model/                 # treino, avaliação e escolha do modelo
    │   ├── prediction/            # risco de falha e alertas
    │   ├── database/              # acesso ao banco (SQLite, pronto para PostgreSQL)
    │   ├── assistant/             # assistente: modo local e modo IA
    │   └── dashboard/             # painel Streamlit (páginas, gráficos, tema)
    └── tests/                     # testes automáticos (pytest)
```

Cada etapa também roda sozinha, por exemplo `python -m src.model.train_model`.

---

## Usando dados reais

Substitua `maintenance-ai/data/raw/manutencao.csv` por uma base com estas colunas:

```
equipamento, data, area, tipo_equipamento, criticidade, temperatura,
vibracao, corrente, pressao, horas_operacao, dias_desde_ultima_manutencao,
numero_falhas_anteriores, tipo_manutencao, componente, tempo_parada,
custo_manutencao, falhou
```

Depois rode:

```powershell
python main.py --skip-generate --retrain
```

O pipeline valida as colunas automaticamente e avisa se faltar alguma.

---

## Testes

```powershell
cd maintenance-ai
pytest
```

São 78 testes automáticos. Eles cobrem geração e limpeza dos dados, variáveis, indicadores, treino do modelo, alertas, banco de dados, o assistente (modo local e modo IA simulado) e a abertura de todas as telas do painel.

---

## Roadmap

| Sprint | Entrega | Foco |
|---|---|---|
| 1 ✅ | 29/09/2026 | MVP completo: dados, modelo, alertas, painel e assistente |
| 2 | 13/10/2026 | Dados reais do SAP PM e redução de alarmes falsos |
| 3 | 27/10/2026 | Modelo treinado com dados reais e explicação de cada alerta (SHAP) |
| 4 | 10/11/2026 | Banco em servidor (PostgreSQL), avaliação dos alertas pelos engenheiros, Power BI conectado, login e teste em uma área |
| 5 | 24/11/2026 | Previsão para 7/15/30 dias, API, aprendizado com as avaliações e apresentação final |

---

## Tecnologias

**Python** · Pandas · NumPy · Scikit-learn · XGBoost · Streamlit · Plotly · SQLite · Pytest · Groq API (opcional) · Power BI

---

## Autor

**Douglas Penido** — [@DougNog](https://github.com/DougNog)
