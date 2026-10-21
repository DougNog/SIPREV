# Maintenance AI — Resumo Geral do Projeto

## O que é

Plataforma de inteligência de manutenção que usa Machine Learning para
**prever o risco de falha de equipamentos industriais**. Ela transforma
o histórico de manutenção em três saídas: risco em %, KPIs e alertas
priorizados. Tudo fica disponível em um dashboard, em um banco de dados
e em arquivos para o Power BI.

## Problema que resolve

A manutenção corretiva custa caro e para a produção sem aviso. O
projeto antecipa quais máquinas têm mais chance de falhar, para que a
manutenção seja planejada antes da quebra. O foco está em reduzir as
**falhas não detectadas** (falsos negativos).

## Como funciona

```
Dados brutos → Limpeza/validação → Features → KPIs
                                      ↓
                    Modelo ML (RF / XGBoost) → Risco % → Alertas
                                                          ↓
                               SQLite → Dashboard Streamlit + Power BI
```

- **Entradas do modelo:** temperatura, vibração, corrente, pressão, horas de operação, dias desde a última manutenção, falhas anteriores e duas features derivadas.
- **Saída:** probabilidade de falha → risco de 0 a 100% → Normal (0–30), Atenção (30–60), Alto risco (60–80), Crítico (80–100).
- **Prioridade do alerta:** combina o risco com a criticidade do equipamento.

## Escopo atual

- 12 equipamentos (bombas, motores, compressores, agitadores e ventiladores)
- 5 áreas: Fermentação, Purificação, Utilidades, Embalagem, Tratamento de Água
- 7.000 registros sintéticos (jan/2023 – dez/2025)

## Stack

Python 3.11 · Pandas · NumPy · Scikit-learn · XGBoost · Matplotlib ·
SQLite (preparado para PostgreSQL/SQLAlchemy) · Streamlit · Pytest ·
Power BI (via CSV) · Git/GitHub

## Situação atual

| Frente | Status |
|---|---|
| Pipeline de dados e ML | ✅ Funcionando (`python main.py`) |
| Modelo v1 (Random Forest) | ✅ Recall 61%, ROC-AUC 0,68 (base sintética) |
| KPIs (MTBF, MTTR, disponibilidade, custos) | ✅ |
| Alertas priorizados | ✅ |
| Banco de dados | ✅ SQLite |
| Dashboard (7 páginas + Assistente) | ✅ |
| Exportação Power BI | ✅ CSVs prontos |
| Testes automatizados | ✅ 44 testes |
| Dados reais da planta | ⏳ Pendente |
| PostgreSQL / SAP / sensores | ⏳ Pendente |

## Principais resultados (Sprint 1)

- O modelo detecta **7,7× mais falhas que o baseline** (recall de 0,61 contra 0,08).
- Destaques atuais: **M-201** e **AG-401** estão em alto risco. O AG-401 tem o menor MTBF (150 h), e o M-201 tem o maior custo de manutenção.
- O custo corretivo é **2× o preventivo**, o que reforça o argumento a favor da manutenção preditiva.

## Riscos e limitações

- Todas as métricas vêm de **dados sintéticos** e precisam ser recalculadas com dados reais.
- A precision é baixa (25%). Sem calibrar o threshold, haverá falsos alarmes.
- O assistente entende padrões de perguntas, não linguagem livre.

## Roadmap

| Fase | Entrega |
|---|---|
| **Sprint 1** ✅ | MVP completo de ponta a ponta |
| Sprint 2 | Threshold calibrado, amostra de dados reais, feedback dos engenheiros, SHAP |
| Sprint 3 | PostgreSQL, integração com SAP PM, Power BI conectado |
| Futuro | Previsão em janelas de 7/15/30 dias, API (FastAPI), retreinamento automático, sensores |

## Repositório

`github.com/DougNog/ML-Industrial` → pasta `maintenance-ai/`
