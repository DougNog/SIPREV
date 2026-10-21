# Maintenance AI — Resumo Geral do Projeto

_Atualizado em 21/10/2026._

## O que é

Plataforma de inteligência de manutenção que usa Machine Learning para
**prever quais equipamentos industriais têm mais chance de falhar**. Ela
transforma o histórico de manutenção em três saídas: um índice de risco
de 0 a 100, os KPIs de manutenção e uma ordem de prioridade com prazos.
Tudo fica disponível em um painel web com assistente, em um banco de
dados e em arquivos para o Power BI.

## Problema que resolve

A manutenção corretiva custa caro e para a produção sem aviso. O
projeto antecipa quais máquinas têm mais chance de falhar, para que a
manutenção seja planejada antes da quebra. O foco está em reduzir as
**falhas não detectadas** (falsos negativos).

## Como funciona

```
Dados brutos → Limpeza/validação → Features → KPIs
                                      ↓
            Modelo ML (RF / XGBoost) → Índice de risco 0–100 → Prioridade → Alertas
                                                                     ↓
                               SQLite → Painel Streamlit (+ Assistente) e Power BI
```

- **Entradas do modelo:** temperatura, vibração, corrente, pressão, horas de operação, dias desde a última manutenção, falhas anteriores e duas features derivadas.
- **Saída:** índice de risco de 0 a 100 → Normal (0–30), Atenção (30–60), Alto risco (60–80), Crítico (80–100). É um índice para ordenar quem olhar primeiro, não a probabilidade real de falha.
- **Prioridade:** índice de risco + peso da criticidade (Alta 30, Média 15, Baixa 5). É a mesma ordem em todo o sistema.
- **Indicadores da planta:** MTBF = horas em operação ÷ falhas; MTTR = horas paradas ÷ falhas; disponibilidade = tempo em operação ÷ tempo monitorado. Os custos somam todos os tipos de manutenção.

## Escopo atual

- 12 equipamentos (bombas, motores, compressores, agitadores e ventiladores)
- 5 áreas: Fermentação, Purificação, Utilidades, Embalagem, Tratamento de Água
- 7.000 registros sintéticos (jan/2023 – dez/2025)

## Stack

Python 3.12 · Pandas · NumPy · Scikit-learn · XGBoost · Matplotlib ·
Plotly · SQLite (preparado para PostgreSQL/SQLAlchemy) · Streamlit 1.49+ ·
Groq API (opcional, modelo `openai/gpt-oss-120b`) · Pytest ·
Power BI (via CSV) · Git/GitHub

## Situação atual

| Frente | Status |
|---|---|
| Pipeline de dados e ML | ✅ Funcionando (`python main.py`) |
| Modelo v1 (Random Forest) | ✅ Recall 78%, ROC-AUC 0,68 (base sintética) |
| KPIs (MTBF, MTTR, disponibilidade, custos) | ✅ Planta calculada pelos totais |
| Prioridade e plano de manutenção | ✅ Ordem única em todo o sistema |
| Banco de dados | ✅ SQLite |
| Painel (7 páginas) | ✅ Redesenhado em out/2026 |
| Assistente | ✅ Híbrido: modo local (offline) e modo IA (Groq) |
| Exportação Power BI | ✅ CSVs prontos |
| Testes automatizados | ✅ 113 testes |
| Dados reais da planta | ⏳ Pendente |
| PostgreSQL / SAP / sensores | ⏳ Pendente |

## O que mudou em outubro de 2026

- **Cálculos corrigidos:** MTBF e MTTR da planta pelos totais, custos com todos os tipos de manutenção (preventiva, corretiva e inspeção de rotina), percentuais que fecham 100% e data de referência que não muda com os filtros.
- **Risco como índice:** o painel e o assistente deixaram de mostrar o risco como "%", porque o número não é a probabilidade real de falha.
- **Novo visual:** sistema único de cores, fontes e componentes; cor forte só para o status do equipamento, sempre com o nome escrito, sem emojis.
- **Telas novas ou refeitas:** plano de manutenção em tabela, linha do tempo dos prazos, ficha com o histórico dos sensores num mesmo eixo de tempo, disponibilidade com a meta de 97% e matriz de confusão com acertos × erros.
- **Assistente:** a IA passou a usar a Groq com o modelo `openai/gpt-oss-120b`, porque os modelos Llama foram desligados em 16/08/2026. Se um modelo for desligado no futuro, ele troca sozinho para o próximo da lista.

## Principais resultados (base sintética)

- O modelo detecta **78% das falhas**, contra 8% do baseline, e reduz as falhas não detectadas de 186 para 44.
- Prioridade atual: **M-201** (Crítico, índice 84) e cinco equipamentos em Alto risco: AG-402, P-103, AG-401, P-102 e V-501.
- O **AG-401** tem o pior MTBF (150 h) e o **M-201** o maior custo de manutenção (R$ 869 mil).
- O custo corretivo (R$ 2,35 mi) é **2× o preventivo** (R$ 1,16 mi). As corretivas são 8% das ordens, mas 52% do custo.

## Riscos e limitações

- Todas as métricas vêm de **dados sintéticos** e precisam ser recalculadas com dados reais.
- A precision é baixa (21%): de cada 5 alertas, cerca de 1 vira falha. Sem calibrar o threshold, haverá falsos alarmes.
- O modo IA depende da Groq: os modelos disponíveis mudam com o tempo e a chave de API precisa estar configurada. Sem ela, o assistente funciona no modo local.

## Roadmap

| Sprint | Entrega | Foco |
|---|---|---|
| **Sprint 1** ✅ | 29/09/2026 | MVP completo de ponta a ponta |
| Sprint 2 | 13/10/2026 | Dados reais do SAP PM e threshold calibrado |
| Sprint 3 | 27/10/2026 | Modelo com dados reais e explicação de cada alerta (SHAP) |
| Sprint 4 | 10/11/2026 | PostgreSQL, feedback dos engenheiros, Power BI conectado, login e piloto |
| Sprint 5 | 24/11/2026 | Previsão em janelas de 7/15/30 dias, API e entrega final |

## Repositório

`github.com/DougNog/ML-Industrial` → pasta `maintenance-ai/`
