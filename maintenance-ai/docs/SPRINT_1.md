# Sprint 1 — MVP do SIPREV (então chamado Maintenance AI)

| Item | Detalhe |
|---|---|
| **Período** | 17/09/2026 – 22/09/2026 |
| **Responsável** | Douglas Penido (OPEX — Manutenção e Engenharia) |
| **Versões entregues** | `v0.1.0` (MVP) e `v0.2.0` (Assistente) |
| **Status** | ✅ Concluída |

## 1. Objetivo da Sprint

Entregar um pipeline de ponta a ponta que, a partir do histórico de
manutenção, **estime o risco de falha de cada equipamento**, calcule os
KPIs de manutenção, gere alertas priorizados e disponibilize os
resultados em um dashboard e em um banco de dados.

## 2. Backlog da Sprint

| # | História de usuário | Critério de aceite | Status |
|---|---|---|---|
| 1 | Como dev, quero um ambiente padronizado para rodar o projeto | Estrutura de pastas, `requirements.txt`, `.gitignore`, `config/settings.py` central | ✅ |
| 2 | Como analista, quero uma base de dados realista para validar o pipeline | 7.000 registros, 12 equipamentos, 5 áreas, taxa de falha entre 5% e 15%, seed fixa | ✅ (8,5% de falhas) |
| 3 | Como analista, quero dados limpos e validados | Schema, nulos, duplicados, tipos, datas e valores impossíveis reportados (nada corrigido em silêncio) | ✅ |
| 4 | Como cientista de dados, quero features sem vazamento de informação | Colunas pós-falha (`tempo_parada`, `custo_manutencao`, `componente`, `tipo_manutencao`) excluídas e documentadas | ✅ |
| 5 | Como gestor, quero os KPIs de manutenção por equipamento | MTBF, MTTR, disponibilidade, downtime, custos, corretiva × preventiva | ✅ |
| 6 | Como gestor, quero um modelo que preveja falhas melhor que o acaso | Baseline + Random Forest + XGBoost, split temporal, seleção automática por recall e PR-AUC | ✅ |
| 7 | Como técnico, quero ver o risco de cada máquina em % | Risco 0–100% com faixas Normal / Atenção / Alto risco / Crítico e principais fatores | ✅ |
| 8 | Como planejador, quero alertas priorizados | Nível por risco + prioridade combinando risco e criticidade | ✅ |
| 9 | Como TI, quero os dados persistidos | SQLite com camada isolada (`src/database/db.py`), pronta para migrar a PostgreSQL | ✅ |
| 10 | Como gestor, quero um dashboard | Streamlit com 7 páginas, testado com `AppTest` sem exceções | ✅ |
| 11 | Como usuário, quero perguntar sobre os dados em linguagem natural | Assistente por regras (risco, agendamento, KPIs, relatório executivo), sem custo de API | ✅ |
| 12 | Como BI, quero os dados prontos para o Power BI | CSVs em `data/processed/powerbi/` | ✅ |
| 13 | Como dev, quero garantir que nada quebre | 44 testes `pytest` cobrindo todas as etapas | ✅ |
| 14 | Como qualquer pessoa, quero saber usar o projeto | `README`, `PROJECT_STATUS`, `CHANGELOG` | ✅ |

**Velocidade:** 14 de 14 histórias concluídas (100%).

## 3. Entregas

- **Pipeline único:** `python main.py` (flags `--retrain` e `--skip-generate`) executa 9 etapas: geração → limpeza → features → KPIs → treino → previsão → alertas → banco → exportação Power BI.
- **Modelo versionado:** `models/modelo_falha_v1.pkl` + metadados (features, métricas, período, versões de Python/sklearn).
- **Dashboard:** Visão Executiva, Saúde dos Equipamentos, Manutenção Preditiva, Confiabilidade, Custos, Modelo e Assistente.
- **Relatórios:** matrizes de confusão (baseline, RF, XGBoost), feature importance e `metricas_modelos.json`.

## 4. Resultados do modelo (teste: 1.400 registros a partir de 27/05/2025)

| Modelo | Precision | Recall | F1 | ROC-AUC | PR-AUC | Falsos negativos |
|---|---|---|---|---|---|---|
| Baseline | 0,155 | 0,079 | 0,105 | 0,503 | 0,145 | 186 |
| **Random Forest ✅** | **0,254** | **0,609** | **0,359** | **0,682** | **0,256** | **79** |
| XGBoost | 0,223 | 0,733 | 0,342 | 0,683 | 0,249 | 54 |

- O Random Forest detecta **61% das falhas** contra 8% do baseline, e reduz os falsos negativos de 186 para 79 (−58%).
- O XGBoost pega mais falhas (73%), mas gera 515 falsos alarmes contra 361 do RF. A escolha entre eles é uma **decisão de negócio** (custo de falha não detectada × custo de parada desnecessária).
- ⚠️ As métricas vêm de dados **sintéticos**. Elas validam o pipeline, não o desempenho em equipamentos reais.

## 5. Resultados operacionais (base sintética)

| Indicador | Valor |
|---|---|
| Falhas registradas | 594 em 7.000 registros (8,5%) |
| Disponibilidade média | 98,3% |
| Downtime total | 5.458 h |
| Custo corretivo × preventivo | R$ 2,35 mi × R$ 1,16 mi |
| Equipamentos em **Alto risco** | M-201 (67%), AG-401 (64%) |
| Equipamentos em **Atenção** | V-501, P-102, AG-402, P-103, P-104, M-202 |
| Equipamentos **Normais** | V-502, P-101, C-302, C-301 |

O **AG-401** tem o pior MTBF (150 h), e o **M-201** tem o maior custo total (R$ 869 mil). Os dois são os primeiros candidatos a manutenção preditiva.

## 6. Definition of Done — conferência

- [x] Código modular em `src/`, cada etapa executável isoladamente
- [x] Testes automatizados passando
- [x] Sem data leakage e com split temporal
- [x] Métricas além de accuracy (recall, PR-AUC, falsos negativos)
- [x] Documentação atualizada (README, STATUS, CHANGELOG)
- [x] Commit no repositório `DougNog/ML-Industrial`

## 7. Retrospectiva

**O que funcionou**
- Arquitetura modular: trocar SQLite por PostgreSQL ou a base sintética pela real não exige reescrita.
- Rigor de ML desde o início (baseline obrigatório, split temporal, anti-leakage).
- Assistente por regras entregou valor sem custo nem dependência de API.

**O que pode melhorar**
- Precision baixa (25%): muitos falsos alarmes. O threshold de 0,5 ainda não foi calibrado.
- Tudo foi validado só com dados sintéticos.
- Houve bug de `KeyError` no chatbot (previsões sem dados de sensores), corrigido na v0.2.0. Faltava teste de integração entre as tabelas.

**Ações para a próxima sprint**
- Calibrar o threshold com base no custo real de falha × parada.
- Buscar uma amostra de dados reais da planta.

## 8. Proposta de backlog — Sprint 2

| Prioridade | Item |
|---|---|
| Alta | Ajuste do threshold de decisão (curva custo × recall) |
| Alta | Ingestão de uma amostra de dados reais (SAP PM / histórico de OS) |
| Média | Formulário de feedback dos engenheiros no dashboard (tabela `feedback_engenheiro` já existe) |
| Média | Interpretabilidade com SHAP por equipamento |
| Média | Migração para PostgreSQL |
| Baixa | Autenticação no dashboard |
| Baixa | Retreinamento disparado por feedback validado |
| Baixa | Previsão de falha em janelas de 7/15/30 dias |
