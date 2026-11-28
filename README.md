# SIPREV — Sistema Inteligente de Previsão de Falhas

> Antes chamado **Maintenance AI**. O código continua na pasta `maintenance-ai/`.

Sistema que usa **Machine Learning** para prever quais equipamentos de uma fábrica têm mais chance de falhar. Assim, a manutenção pode ser planejada **antes** da quebra.

A partir do histórico de manutenção, ele:

- calcula um **índice de risco de 0 a 100** para cada máquina e explica o que está puxando esse índice;
- monta uma **ordem única de prioridade** (risco + criticidade) e um **plano de manutenção** com prazos;
- calcula os **indicadores de manutenção** (MTBF, MTTR, disponibilidade, custos, paradas);
- mostra tudo em um **painel web** com um **assistente** que responde perguntas em português.

![Visão geral do painel](maintenance-ai/docs/img/visao_geral.png)

> **Status:** MVP concluído na Sprint 1. Em outubro de 2026 o painel passou por uma revisão completa: cálculos corrigidos, novo visual e assistente com IA atualizado. Os dados ainda são **sintéticos**: 7.000 registros simulados de 12 equipamentos, que servem para validar o sistema de ponta a ponta. A troca por dados reais da planta está no roadmap.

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
| **Índice de risco** | De 0 a 100 por equipamento: Normal (0–30), Atenção (30–60), Alto risco (60–80) ou Crítico (80–100). É um índice do modelo para ordenar quem olhar primeiro, **não** a probabilidade real de falha |
| **Motivo do risco** | Mostra quais sensores e fatores mais pesam na previsão (vibração, temperatura, falhas anteriores…) e compara com a média da planta |
| **Prioridade única** | Prioridade = índice de risco + peso da criticidade (Alta 30, Média 15, Baixa 5). A mesma ordem aparece na Visão geral, no Plano de manutenção, na barra lateral e no assistente |
| **O que fazer** | Recomendações por equipamento e plano com prazos: Crítico imediato, Alto risco 7 dias, Atenção 21 dias, Normal 60 dias |
| **Indicadores** | MTBF, MTTR e disponibilidade da planta calculados pelos totais (tempo total ÷ falhas), downtime e custos de **todos** os tipos de manutenção (preventiva, corretiva e inspeção) |
| **Painel web** | 7 telas, filtros por área, tipo e criticidade e números sempre no formato brasileiro (1.234,5 · R$ 1,2 mi) |
| **Assistente** | Chat em português que responde sobre risco, causas, ações, KPIs, custos e tendências, com tabelas e gráficos |
| **Power BI** | Dados exportados em CSV, prontos para relatórios |

---

## Telas

O visual segue uma regra simples: o fundo é neutro e **a cor forte fica reservada ao status do equipamento**. Crítico é vermelho, Alto risco é laranja, Atenção é amarelo e Normal é verde. O status sempre aparece escrito ao lado da cor, sem emojis. As mesmas cores valem no quadro da planta, nas tabelas, na barra lateral e nos gráficos.

| Tela | O que mostra |
|---|---|
| **Visão geral** | 5 indicadores da planta, "Onde agir primeiro" (os 3 primeiros da fila de prioridade), quadro da planta por área e gráficos de risco × criticidade e falhas por mês |
| **Equipamentos** | Ficha completa: índice de risco com a barra de faixas, indicadores, motivo do risco, ações, histórico dos sensores num mesmo eixo de tempo (com as falhas marcadas) e últimas falhas |
| **Manutenção preditiva** | Plano de manutenção na ordem de prioridade e linha do tempo dos prazos dos próximos 60 dias |
| **Confiabilidade** | Pareto de falhas, MTBF × MTTR (com o quadrante "quebra muito e demora a voltar") e disponibilidade por equipamento com a meta de 97% |
| **Custos** | Custo mensal por tipo de manutenção, custo por equipamento (a barra soma o total) e por área |
| **Modelo** | Como o modelo acerta, em linguagem simples, matriz de confusão (acertos × erros), peso de cada variável e comparação entre modelos |
| **Assistente** | Chat com o assistente de manutenção, com sugestões de perguntas e escolha da IA em "Configurações" |

Clicar em um equipamento no quadro da planta ou na barra lateral abre a ficha dele.

<details>
<summary><b>Ver mais telas</b></summary>

**Ficha do equipamento**

![Ficha do equipamento](maintenance-ai/docs/img/ficha_equipamento.png)

**Manutenção preditiva**

![Manutenção preditiva](maintenance-ai/docs/img/manutencao_preditiva.png)

**Confiabilidade**

![Confiabilidade](maintenance-ai/docs/img/confiabilidade.png)

**Custos**

![Custos](maintenance-ai/docs/img/custos.png)

**Modelo**

![Modelo](maintenance-ai/docs/img/modelo.png)

**Assistente**

![Assistente](maintenance-ai/docs/img/assistente.png)

</details>

---

## Como rodar

### Jeito mais fácil: `iniciar.bat`

Clone o repositório e dê dois cliques em **`iniciar.bat`**, na raiz. Ele faz tudo sozinho:

1. instala o Python 3.12 se não houver um Python 3.10+ (pelo winget ou pelo instalador oficial do python.org);
2. cria o ambiente virtual `.venv` (ou recria, se estiver quebrado);
3. instala as bibliotecas, e reinstala sempre que o `requirements.txt` mudar;
4. confere se todas carregam e instala o Visual C++ Redistributable se faltar;
5. roda o pipeline se o banco ou o modelo ainda não existirem;
6. pede a chave da Groq **uma vez por computador** (opcional, veja [Assistente](#assistente-de-manutenção));
7. abre o painel em **http://localhost:8501**.

A primeira execução leva alguns minutos e precisa de internet. Nas próximas, o painel abre direto.

```powershell
.\iniciar.bat            # normal
.\iniciar.bat retrain    # treina o modelo de novo antes de abrir
.\iniciar.bat pipeline   # roda o pipeline completo antes de abrir
```

### Passo a passo manual

Pré-requisitos: **Python 3.10 a 3.13** (recomendado 3.12) e Windows com PowerShell. O painel precisa do **Streamlit 1.49 ou mais novo**.

```powershell
# 1. Clonar o repositório
git clone https://github.com/DougNog/ML-Industrial.git
cd ML-Industrial\maintenance-ai

# 2. Criar e ativar o ambiente virtual
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Instalar as dependências
pip install -r requirements.txt

# 4. Rodar o pipeline (gera os dados, treina o modelo, calcula previsões e alertas)
python main.py

# 5. Abrir o painel
streamlit run src/dashboard/app.py
```

O painel abre em **http://localhost:8501**. Rode sempre com o ambiente virtual ativado: o terminal mostra `(.venv)` no começo da linha.

**Opções do pipeline**

```powershell
python main.py --retrain        # força um novo treino do modelo
python main.py --skip-generate  # não gera dados sintéticos (use com dados reais)
```

<details>
<summary><b>Problemas comuns</b></summary>

- **`Activate.ps1` bloqueado por permissão:** rode uma vez `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`.
- **`Fatal error in launcher: Unable to create process`:** a pasta `.venv` foi copiada ou movida de outro lugar. Rode `deactivate`, apague com `Remove-Item -Recurse -Force .venv` e crie de novo (passo 2).
- **Aviso `InconsistentVersionWarning` do scikit-learn:** o comando rodou fora do ambiente virtual (por exemplo, no Python do Anaconda), com outra versão da biblioteca. Ative o `.venv` e use `python -m pytest` ou `python -m streamlit`. Se continuar, rode `python main.py --retrain`.
- **`"theme.xxx" is not a valid config option`:** o Streamlit instalado é mais antigo que o necessário. Atualize com `pip install -U streamlit`.
- **`model_not_found` no terminal ao usar a IA:** a Groq desligou o modelo escolhido. O assistente já tenta o próximo modelo da lista sozinho; se a mensagem continuar, veja os modelos atuais em [console.groq.com/docs/models](https://console.groq.com/docs/models).
- **Atalho:** se o comando `streamlit` não for encontrado, use `python -m streamlit run src/dashboard/app.py`.
- **IA não conecta ("Connection error" ou `CERTIFICATE_VERIFY_FAILED`):** antivírus que inspecionam HTTPS (Avast, Kaspersky…) e proxies de empresa ou faculdade trocam o certificado das conexões. O projeto usa o pacote `truststore` para confiar nos certificados do Windows; confira se ele está instalado (`pip install -r requirements.txt`).
- **Códigos como `←[0m` na janela do `iniciar.bat`:** são cores que a janela antiga do cmd não entendia. O `iniciar.bat` atual já liga o suporte a cores; baixe a versão mais nova.

</details>

---

## Assistente de manutenção

O assistente funciona em **dois modos**:

| Modo | Quando é usado | Características |
|---|---|---|
| **Local** | Padrão, sem configuração | Offline e sem custo. Os dados não saem do computador |
| **IA (Groq)** | Quando há uma chave de API configurada | Entende qualquer pergunta e combina várias consultas. Os números continuam vindo dos dados do sistema |

Nos dois modos, **nenhum número é inventado**: toda resposta vem de consultas aos dados do pipeline. Se a IA falhar, o sistema responde automaticamente pelo modo local. O risco é sempre apresentado como índice ("índice 84"), nunca como porcentagem de chance.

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

As sugestões que aparecem na tela vêm dos equipamentos mais prioritários dos filtros atuais. O modo local também entende continuações da conversa ("e a temperatura dele?") e pequenos erros de digitação.

**Ativar o modo IA (opcional)**

A chave é criada em [console.groq.com/keys](https://console.groq.com/keys) e aparece só uma vez, no momento da criação. Guarde-a num lugar seguro.

- **Com o `iniciar.bat` (recomendado):** na primeira execução em cada computador, ele pede a chave (a digitação aparece mascarada) e a salva no Windows como variável `GROQ_API_KEY`. Depois disso não pede mais, mesmo que o repositório seja clonado de novo.
- **Manualmente:** rode uma vez `setx GROQ_API_KEY "gsk_sua-chave-aqui"` e abra um terminal novo.
- **Pelo arquivo `maintenance-ai/.streamlit/secrets.toml`** (está no `.gitignore`): tire o `#` da linha `GROQ_API_KEY` e cole a chave. Não deixe a linha ativa com aspas vazias: isso desliga a IA.

Nunca coloque a chave no código nem no repositório.

Na página **Assistente**, o botão **Configurações** liga ou desliga a IA e escolhe o modelo. O selo ao lado mostra o modo em uso ("IA ativa · …" ou "Modo local").

| Modelo | Quando usar |
|---|---|
| `openai/gpt-oss-120b` (padrão) | Respostas mais elaboradas |
| `openai/gpt-oss-20b` | Mais rápido, para perguntas simples |

Os modelos Llama usados antes (`llama-3.3-70b-versatile` e `llama-3.1-8b-instant`) foram desligados pela Groq em 16/08/2026. Se um modelo da lista for desligado no futuro, o assistente passa sozinho para o próximo.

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
Índice de risco (0–100) + motivo + prioridade + alertas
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

| Modelo | Falhas detectadas (recall) | Alertas corretos (precision) | ROC-AUC | Falhas não detectadas | Alarmes falsos |
|---|---|---|---|---|---|
| Baseline (palpite) | 8% | 16% | 0,50 | 186 | 87 |
| **Random Forest** (em uso) | **78%** | **21%** | **0,68** | **44** | **585** |
| XGBoost | 70% | 22% | 0,68 | 61 | 493 |

Em palavras simples: **de cada 100 falhas reais, o modelo antecipa 78**. O lado ruim é que, de cada 5 alertas, cerca de 1 vira falha de fato. Reduzir esses alarmes falsos, ajustando o ponto de corte (threshold) do modelo, está no roadmap.

> Os números vêm de dados simulados. Eles mostram que o sistema funciona, não o desempenho em equipamentos reais. Com dados reais, tudo é recalculado.

---

## Estrutura do repositório

```
ML-Industrial/
├── iniciar.bat                    # instala tudo e abre o painel (dois cliques)
├── iniciar.md                     # passo a passo para rodar nesta máquina
├── apresentacao/capa_tcc.html     # capa da apresentação do TCC
├── documentação/                  # documentação do projeto (Word) e versões anteriores
├── graphify-out/                  # grafo de conhecimento do código (graphify)
└── maintenance-ai/                # código do SIPREV (a pasta mantém o nome antigo)
    ├── main.py                    # pipeline completo
    ├── requirements.txt
    ├── config/settings.py         # caminhos, faixas de risco e parâmetros
    ├── .streamlit/config.toml     # tema do painel (cores e fontes)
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
    │   ├── prediction/            # índice de risco, prioridade e alertas
    │   ├── database/              # acesso ao banco (SQLite, pronto para PostgreSQL)
    │   ├── assistant/             # assistente: modo local e modo IA
    │   └── dashboard/             # painel Streamlit
    │       ├── app.py             #   navegação, filtros e barra lateral
    │       ├── paginas.py         #   as 7 páginas
    │       ├── componentes.py     #   peças reutilizáveis (cards, indicadores, pílulas de status)
    │       ├── graficos.py        #   gráficos Plotly
    │       └── theme.py           #   cores, fontes e tema dos gráficos
    └── tests/                     # testes automáticos (pytest)
```

Cada etapa também roda sozinha, por exemplo `python -m src.model.train_model`.

**Grafo de conhecimento (graphify)**

A pasta `graphify-out/` tem um mapa do código gerado pelo [graphify](https://pypi.org/project/graphifyy/): abra `graph.html` para navegar pelas ligações entre módulos ou leia `GRAPH_REPORT.md` para um resumo da arquitetura. O grafo é refeito automaticamente a cada commit (ganchos do git) e a cada edição feita pelo Claude Code. Para atualizar à mão:

```powershell
pip install graphifyy
graphify update .
```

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

Com o ambiente virtual ativado:

```powershell
cd maintenance-ai
python -m pytest
```

São 113 testes automáticos. Eles cobrem:

- geração e limpeza dos dados, variáveis, indicadores, treino do modelo, alertas e banco de dados;
- o assistente, no modo local e no modo IA simulado, incluindo a troca automática de modelo e a ausência de emojis;
- as regras do painel: mesma ordem de prioridade em todo lugar, custos que somam o total e fecham 100%, MTBF e MTTR da planta pelos totais;
- a abertura de todas as telas, inclusive com filtros (só "Tratamento de Água", só criticidade "Baixa" e uma combinação sem nenhum equipamento), sem mudar a data "Dados até".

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

**Python** · Pandas · NumPy · Scikit-learn · XGBoost · Streamlit · Plotly · SQLite · Pytest · Groq API (opcional, modelo GPT-OSS) · Power BI · graphify

---

## Autor

**Douglas Penido** — [@DougNog](https://github.com/DougNog)
