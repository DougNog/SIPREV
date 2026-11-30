"""
src/dashboard/paginas.py
===========================
Páginas do dashboard. Cada função recebe `ctx`, um dicionário com:
  dados      - tabelas do banco já filtradas pelos filtros globais
  dados_full - tabelas sem filtro (usadas pelo assistente)
  base       - BaseConhecimento dos dados filtrados
  meta       - metadados do modelo em uso (ou None)
  chips      - chips do cabeçalho (data dos dados, modelo, filtros ativos)
  filtros    - filtros escolhidos na barra lateral ({} = sem filtro)
  paginas    - as st.Page do app (para links entre páginas)
  ir_para    - função que abre outra página: ctx["ir_para"]("Assistente")

As peças visuais vêm de componentes.py e os gráficos de graficos.py.
"""

from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from config.settings import LIMIAR_ALERTA, MODEL_FEATURES, MODELS_DIR, REPORTS_DIR
from src.assistant import MODELO_PADRAO, MODELOS, Assistente
from src.assistant.base import METRICAS, NOMES_FATORES, NOTA_RISCO, SENSORES, nome_fator
from src.assistant.formatacao import brl, brl_compacto, horas, indice, num, pct, pct_100
from src.assistant.local import sugestoes_iniciais
from src.dashboard import graficos as g
from src.dashboard.componentes import (
    bloco_acao,
    card,
    cartao_risco,
    escapar_md,
    espaco,
    estado_vazio,
    grafico,
    kpi_grid,
    legenda_status,
    lista_acoes,
    page_header,
    quadro_planta,
    tabela,
    tabela_plano,
)
from src.dashboard.theme import ORDEM_STATUS, aplicar_tema
from src.prediction.alerts import CRITICIDADE_PESO

CONFIG = g.CONFIG


# Explicações da setinha dos cards (textos usados em mais de uma aba)
DICAS = {
    "mtbf": "Tempo médio entre falhas: quantas horas, em média, o equipamento opera até falhar. "
            "Quanto MAIOR, melhor.",
    "mttr": "Tempo médio de reparo: quantas horas, em média, o equipamento fica parado a cada falha. "
            "Quanto MENOR, melhor.",
    "disponibilidade": "Porcentagem do tempo em que os equipamentos estavam funcionando: "
                       "(horas monitoradas − horas paradas) ÷ horas monitoradas. Quanto maior, melhor.",
}
DICAS_STATUS = {
    "Crítico": "Índice de risco de 80 a 100. Manutenção imediata.",
    "Alto risco": "Índice de risco de 60 a 79. Manutenção em até 7 dias.",
    "Atenção": "Índice de risco de 30 a 59. Manutenção em até 21 dias.",
    "Normal": "Índice de risco abaixo de 30. Revisão em até 60 dias.",
}
DICAS_TIPO = {
    "Corretiva": "Gasto com consertos feitos DEPOIS que o equipamento quebrou. "
                 "Fica destacado quando é maior que o gasto com preventiva.",
    "Preventiva": "Gasto com manutenção planejada, feita ANTES de quebrar.",
    "Inspeção de Rotina": "Gasto com inspeções periódicas (verificações de rotina), sem conserto planejado.",
    "Outros": "Gastos que não são corretiva nem preventiva.",
}


def _vazio(ctx: dict, texto: str | None = None) -> None:
    estado_vazio(bool(ctx.get("filtros")), texto)


def _regra_prioridade() -> str:
    pesos = " · ".join(f"{k} {num(v)}" for k, v in sorted(CRITICIDADE_PESO.items(), key=lambda kv: -kv[1]))
    return f"Prioridade = índice de risco + peso da criticidade ({pesos})"


def _fatores_texto(valor) -> str:
    if not isinstance(valor, str) or not valor.strip():
        return "–"
    return ", ".join(nome_fator(x.strip()) for x in valor.split(";") if x.strip())


# ---------------------------------------------------------------------
# Visão geral
# ---------------------------------------------------------------------
def pagina_visao_geral(ctx: dict) -> None:
    base = ctx["base"]
    visao = base.visao
    page_header("Visão geral", "Situação da planta agora e onde agir primeiro", ctx["chips"])
    if len(visao) == 0 or "risco_falha" not in visao.columns:
        _vazio(ctx)
        return

    r = base.resumo_kpis()
    em_risco = sum(r.get("por_status", {}).get(s, 0) for s in ("Crítico", "Alto risco"))
    nota_custo = None
    if r.get("pct_corretiva_custo") is not None:
        nota_custo = (f"corretivas: {pct(r['pct_corretiva_custo'])} do custo e "
                      f"{pct(r.get('pct_corretiva_ordens'))} das ordens")
    kpi_grid([
        {"rotulo": "Em alto risco ou crítico", "valor": f"{em_risco} de {r['equipamentos']}", "nota": "equipamentos",
         "alerta": em_risco > 0,
         "dica": "Quantos equipamentos estão nos dois piores status (índice de risco 60 ou mais). "
                 "São os que precisam de manutenção em até 7 dias."},
        {"rotulo": "Disponibilidade da planta", "valor": pct(r.get("disponibilidade_planta"), 1),
         "nota": "tempo em operação ÷ tempo monitorado", "dica": DICAS["disponibilidade"]},
        {"rotulo": "MTBF da planta", "valor": horas(r.get("mtbf_planta")),
         "nota": f"{num(r.get('falhas'))} falhas registradas", "dica": DICAS["mtbf"]},
        {"rotulo": "MTTR da planta", "valor": horas(r.get("mttr_planta"), 1), "nota": "horas paradas ÷ falhas",
         "dica": DICAS["mttr"]},
        {"rotulo": "Custo de manutenção", "valor": brl_compacto(r.get("custo_total")), "nota": nota_custo,
         "dica": "Soma de todo o gasto com manutenção. A nota mostra quanto desse custo e das ordens "
                 "veio de corretivas (consertos depois da quebra)."},
    ])

    st.subheader("Onde agir primeiro")
    criticos = base.criticos()
    if len(criticos) == 0:
        st.info("Nenhum equipamento em Alto risco ou Crítico com os filtros atuais.", icon=":material/check_circle:")
    else:
        lista_acoes([{"tag": l.equipamento, "status": l.classificacao_risco, "risco": l.risco_falha,
                      "prazo": l.prazo, "acoes": base.recomendacoes(l.equipamento)}
                     for l in criticos.head(3).itertuples()])
        c1, c2 = st.columns([3, 1], vertical_alignment="center")
        c1.caption(_regra_prioridade() + ". É a mesma ordem do Plano de manutenção e da barra lateral.")
        if ctx.get("paginas"):
            c2.page_link(ctx["paginas"]["Manutenção preditiva"], label=f"Ver o plano completo ({len(base.visao)})",
                         icon=":material/arrow_forward:")

    st.subheader("Quadro da planta")
    quadro_planta(visao)
    legenda_status(visao["classificacao_risco"].value_counts().to_dict())

    c1, c2 = st.columns(2)
    with c1:
        grafico(g.matriz_risco_criticidade(visao))
    with c2:
        if len(base.historico):
            grafico(g.falhas_por_mes(base.historico))
        else:
            with card("Falhas por mês"):
                _vazio(ctx, "Sem histórico de manutenção para os filtros atuais.")


# ---------------------------------------------------------------------
# Equipamentos (ficha)
# ---------------------------------------------------------------------
def pagina_equipamentos(ctx: dict) -> None:
    base = ctx["base"]
    visao = base.visao
    page_header("Equipamentos", "Ficha completa de cada equipamento", ctx["chips"])
    if len(visao) == 0 or "risco_falha" not in visao.columns:
        _vazio(ctx)
        return

    fila = base.priorizar()
    ordem = fila["equipamento"].tolist()
    escolhido = st.session_state.get("equip_sel")
    if escolhido not in ordem:
        escolhido = ordem[0]

    def rotulo(t: str) -> str:
        linha = base.linha(t)
        return f"{t} · {linha['classificacao_risco']} · índice {indice(linha['risco_falha'])}"

    tag = st.selectbox("Equipamento (em ordem de prioridade)", ordem, index=ordem.index(escolhido), format_func=rotulo)
    st.session_state["equip_sel"] = tag
    info = base.status_equipamento(tag)
    status = info["classificacao_risco"]

    c1, c2 = st.columns([1.1, 1])
    with c1:
        with card(key="ficha-identidade"):
            st.markdown(f"<div class='mai-ficha-tag'>{tag}</div>"
                        f"<div class='mai-ficha-sub'>{info.get('tipo_equipamento', '')} na área {info.get('area', '')}, "
                        f"criticidade {str(info.get('criticidade', '')).lower()}.<br>"
                        f"{ordem.index(tag) + 1}º na ordem de prioridade, de {len(ordem)} equipamentos.</div>",
                        unsafe_allow_html=True)
            ag = base.agendamento(tag)
            if ag:
                bloco_acao("**Manutenção imediata**" if ag["imediato"] else
                           f"**Agendar até {ag['data_limite']}** (janela de {ag['dias']} dias)",
                           urgente=ag["imediato"])
    with c2:
        with card("Índice de risco", "de 0 a 100, calculado pelo modelo", key="ficha-risco"):
            cartao_risco(info["risco_falha"], status)
            st.caption(NOTA_RISCO)

    disp = info.get("disponibilidade_pct")
    kpi_grid([
        {"rotulo": "MTBF", "valor": horas(info.get("mtbf_horas")), "nota": "tempo médio entre falhas",
         "dica": DICAS["mtbf"]},
        {"rotulo": "MTTR", "valor": horas(info.get("mttr_horas"), 1), "nota": "tempo médio de reparo",
         "dica": DICAS["mttr"]},
        {"rotulo": "Disponibilidade", "valor": pct(disp, 1), "nota": "meta 97%",
         "alerta": disp is not None and not pd.isna(disp) and disp < 97,
         "dica": DICAS["disponibilidade"] + " Fica destacado abaixo da meta de 97%."},
        {"rotulo": "Falhas", "valor": num(info.get("numero_falhas")), "nota": "no histórico",
         "dica": "Quantas vezes este equipamento falhou em todo o histórico registrado."},
        {"rotulo": "Custo total", "valor": brl_compacto(info.get("custo_total")), "nota": "todos os tipos",
         "dica": "Tudo o que já se gastou com este equipamento: manutenção preventiva + corretiva."},
    ])

    st.subheader("Por que este risco")
    fatores = info["fatores_lista"]
    itens = []
    for s in SENSORES[:4]:
        valor = info.get(s)
        if valor is None or s not in visao.columns:
            continue
        media = visao[s].mean()
        dif = (valor - media) / media * 100 if media else 0
        itens.append({"rotulo": METRICAS[s].nome.capitalize(),
                      "valor": f"{num(valor, 2 if s in ('vibracao', 'pressao') else 1)} {METRICAS[s].unidade}",
                      "nota": f"{'+' if dif >= 0 else ''}{num(dif, 0)}% vs. média da planta"
                              + (" · fator do modelo" if s in fatores else ""),
                      "alerta": s in fatores and dif > 15,
                      "dica": "Leitura mais recente deste sensor comparada à média da planta. "
                              "\"Fator do modelo\" = pesou na previsão de risco. Fica destacado quando é fator "
                              "e está mais de 15% acima da média. Indica o que pesa, não uma causa confirmada."})
    if itens:
        kpi_grid(itens)
    st.caption("Fatores do modelo: " + (", ".join(nome_fator(f) for f in fatores) or "não disponível")
               + ". Eles indicam o que mais pesa na previsão, não uma causa confirmada.")

    st.subheader("O que fazer")
    for i, acao in enumerate(base.recomendacoes(tag)):
        bloco_acao(acao, urgente=(i == 0 and status == "Crítico"))
    if st.button(f"Perguntar ao assistente sobre o {tag}", icon=":material/chat:"):
        st.session_state["pergunta_pendente"] = f"Qual o risco do {tag} e por quê?"
        if ctx.get("ir_para"):
            ctx["ir_para"]("Assistente")

    hist = base.historico
    hist_eq = hist[hist["equipamento"] == tag] if len(hist) else hist
    if len(hist_eq):
        st.subheader("Histórico")
        variaveis = [v for v in ["vibracao", "temperatura", "corrente", "pressao"] if v in hist_eq.columns]
        grafico(g.tendencia_sensores(hist_eq, variaveis, {v: f"{METRICAS[v].nome.capitalize()} ({METRICAS[v].unidade})"
                                                           for v in variaveis}),
                subtitulo="Passe o mouse para ver todos os sensores na mesma data")
        c1, c2 = st.columns(2)
        with c1:
            comp = base.falhas_por_componente(tag)
            if len(comp):
                grafico(g.barras_simples(comp.head(8), "componente", "falhas", "Falhas por componente", horizontal=True))
            else:
                with card("Falhas por componente"):
                    st.caption("Sem falhas com componente registrado.")
        with c2:
            with card("Últimas falhas"):
                recentes = base.falhas_recentes(tag, 8)
                if len(recentes):
                    recentes = recentes.copy()
                    recentes["data"] = pd.to_datetime(recentes["data"]).dt.strftime("%d/%m/%Y")
                    tabela(recentes.rename(columns={"data": "Data", "componente": "Componente",
                                                    "tempo_parada": "Horas paradas (h)", "custo_manutencao": "Custo (R$)"}))
                else:
                    st.caption("Sem falhas registradas.")

    with st.expander("Todos os equipamentos (em ordem de prioridade)"):
        cols = [c for c in ["equipamento", "area", "tipo_equipamento", "criticidade", "risco_falha", "classificacao_risco",
                            "mtbf_horas", "disponibilidade_pct", "numero_falhas", "custo_total"] if c in fila.columns]
        lista = fila[cols].copy()
        tabela(lista.rename(columns={"equipamento": "Equipamento", "area": "Área", "tipo_equipamento": "Tipo",
                                     "criticidade": "Criticidade", "risco_falha": "Índice de risco",
                                     "classificacao_risco": "Status", "mtbf_horas": "MTBF (h)",
                                     "disponibilidade_pct": "Disponibilidade (%)", "numero_falhas": "Falhas",
                                     "custo_total": "Custo (R$)"}), altura="content")


# ---------------------------------------------------------------------
# Manutenção preditiva
# ---------------------------------------------------------------------
def pagina_preditiva(ctx: dict) -> None:
    base = ctx["base"]
    visao = base.visao
    page_header("Manutenção preditiva", "Plano de manutenção priorizado pelo risco e pela criticidade", ctx["chips"])
    if len(visao) == 0 or "risco_falha" not in visao.columns:
        _vazio(ctx)
        return
    contagem = visao["classificacao_risco"].value_counts().to_dict()
    kpi_grid([{"rotulo": s, "valor": contagem.get(s, 0),
               "nota": "equipamento" if contagem.get(s, 0) == 1 else "equipamentos", "status": s,
               "dica": f"Quantos equipamentos estão em {s}. {DICAS_STATUS.get(s, '')}"}
              for s in ORDEM_STATUS])

    plano = base.plano_agendamento()  # já vem na ordem única de prioridade
    if len(plano) == 0:
        _vazio(ctx, "Não há previsões para montar o plano.")
        return
    extra = visao[["equipamento", "area", "criticidade", "principais_fatores"]]
    plano = plano.merge(extra, on="equipamento", how="left")
    plano["fatores"] = plano["principais_fatores"].map(_fatores_texto)

    st.subheader("Plano de manutenção")
    with card(key="plano"):
        tabela_plano(plano)
        st.caption(_regra_prioridade() + ". Prazos por faixa de risco: Crítico imediato · Alto risco 7 dias · "
                   "Atenção 21 dias · Normal 60 dias.")

    grafico(g.linha_do_tempo_prazos(plano, pd.Timestamp.today()),
            subtitulo="Cada linha vai de hoje até a data-limite da manutenção")

    alertas = ctx["dados"]["alertas"]
    if len(alertas):
        with st.expander(f"Alertas ativos ({len(alertas)})"):
            st_vis = visao.set_index("equipamento")["classificacao_risco"]
            linhas = []
            for a in alertas.sort_values(["prioridade", "risco_falha"], ascending=False).itertuples():
                gerado = pd.to_datetime(a.gerado_em, errors="coerce")
                linhas.append(f"- **{a.equipamento}** · {st_vis.get(a.equipamento, a.nivel)} · índice {indice(a.risco_falha)} · "
                              f"criticidade {str(a.criticidade).lower()}"
                              + (f" · gerado em {gerado:%d/%m/%Y}" if not pd.isna(gerado) else ""))
            st.markdown("\n".join(linhas))


# ---------------------------------------------------------------------
# Confiabilidade
# ---------------------------------------------------------------------
def pagina_confiabilidade(ctx: dict) -> None:
    base = ctx["base"]
    ind = ctx["dados"]["indicadores"]
    page_header("Confiabilidade", "Quanto os equipamentos falham e quanto demoram a voltar", ctx["chips"])
    if len(ind) == 0:
        _vazio(ctx)
        return
    r = base.resumo_kpis()
    pior_mtbf = ind.loc[ind["mtbf_horas"].idxmin()] if ind["mtbf_horas"].notna().any() else None
    kpi_grid([
        {"rotulo": "MTBF da planta", "valor": horas(r.get("mtbf_planta")), "nota": "horas em operação ÷ falhas",
         "dica": DICAS["mtbf"]},
        {"rotulo": "MTTR da planta", "valor": horas(r.get("mttr_planta"), 1), "nota": "horas paradas ÷ falhas",
         "dica": DICAS["mttr"]},
        {"rotulo": "Disponibilidade da planta", "valor": pct(r.get("disponibilidade_planta"), 1),
         "nota": "tempo em operação ÷ tempo monitorado", "dica": DICAS["disponibilidade"]},
        {"rotulo": "Downtime total", "valor": horas(r.get("downtime")), "nota": f"{num(r.get('falhas'))} falhas",
         "dica": "Soma de todas as horas em que os equipamentos ficaram parados por falha."},
        {"rotulo": "Pior MTBF", "valor": pior_mtbf["equipamento"] if pior_mtbf is not None else "N/D",
         "nota": horas(pior_mtbf["mtbf_horas"]) if pior_mtbf is not None else "", "alerta": pior_mtbf is not None,
         "dica": "O equipamento que falha com mais frequência (menor tempo médio entre falhas)."},
    ])
    c1, c2 = st.columns(2)
    with c1:
        grafico(g.pareto_falhas(ind), subtitulo="Barras = falhas; linha = % acumulado (80% pontilhado)")
    with c2:
        grafico(g.mtbf_mttr(ind, base.visao), subtitulo="Cor = status de risco atual")
    c1, c2 = st.columns(2)
    with c1:
        comp = base.falhas_por_componente()
        if len(comp):
            grafico(g.barras_simples(comp, "componente", "falhas", "Falhas por componente", horizontal=True))
        else:
            with card("Falhas por componente"):
                st.caption("Sem falhas com componente registrado.")
    with c2:
        grafico(g.disponibilidade_meta(ind, 97.0), subtitulo="Vermelho = abaixo da meta de 97%")


# ---------------------------------------------------------------------
# Custos
# ---------------------------------------------------------------------
def pagina_custos(ctx: dict) -> None:
    base = ctx["base"]
    ind = ctx["dados"]["indicadores"]
    hist = base.historico
    page_header("Custos", "Para onde vai o dinheiro da manutenção", ctx["chips"])
    if len(ind) == 0:
        _vazio(ctx)
        return
    tipos = base.custos_por_tipo()
    r = base.resumo_kpis()
    total = r.get("custo_total") or 0
    custo_tipo = dict(zip(tipos["tipo"], tipos["custo"]))
    pcts = dict(zip(tipos["tipo"], pct_100(tipos["pct_custo"])))
    corr, prev = custo_tipo.get("Corretiva", 0), custo_tipo.get("Preventiva", 0)
    falhas = r.get("falhas") or 0
    itens = [{"rotulo": "Custo total", "valor": brl_compacto(total),
              "nota": (f"média de {brl(corr / falhas, 0)} por falha corretiva" if falhas else "todos os tipos"),
              "dica": "Todo o gasto com manutenção (preventiva + corretiva). A nota mostra quanto custa, "
                      "em média, cada falha corretiva."}]
    for t in tipos["tipo"]:
        nota = f"{pcts[t]} do custo"
        if t == "Corretiva" and r.get("pct_corretiva_ordens") is not None:
            nota += f" · {pct(r['pct_corretiva_ordens'])} das ordens"
        itens.append({"rotulo": t, "valor": brl_compacto(custo_tipo[t]), "nota": nota,
                      "alerta": t == "Corretiva" and corr > prev, "dica": DICAS_TIPO.get(t, f"Gasto com manutenção do tipo {t}.")})
    itens.append({"rotulo": "Corretiva ÷ preventiva", "valor": f"{num(corr / prev, 1)}×" if prev else "N/D",
                  "nota": "para cada R$ 1 em preventiva", "alerta": bool(prev) and corr / prev > 1,
                  "dica": "Para cada R$ 1 gasto em preventiva, quanto se gasta em corretiva. Ex.: 3× = R$ 3 em "
                          "consertos para cada R$ 1 em prevenção. Acima de 1× a planta mais conserta do que previne."})
    kpi_grid(itens)
    if len(hist) and "tipo_manutencao" in hist.columns:
        grafico(g.custo_mensal_por_tipo(hist))
    custos = base.custos_por_equipamento()
    c1, c2 = st.columns([1.3, 1])
    with c1:
        fig = g.custo_por_equipamento(custos)
        altura = fig.layout.height
        grafico(fig, subtitulo="A barra inteira é o custo total do equipamento")
    with c2:
        area = base.agrupar("area", "custo_total")
        if len(area):
            fig_area = g.barras_simples(area, "area", "custo_total", "Custo por área", horizontal=True,
                                        prefixo="R$ ", formato=",.0f", altura=altura)
            fig_area.update_layout(bargap=0.55)  # mesma altura do gráfico ao lado, barras mais finas
            grafico(fig_area, subtitulo="Soma de todos os tipos")


# ---------------------------------------------------------------------
# Modelo
# ---------------------------------------------------------------------
def _importancias(meta: dict) -> dict | None:
    try:
        import joblib

        caminho = MODELS_DIR / f"modelo_falha_{meta['versao']}.pkl"
        modelo = joblib.load(caminho)
        if hasattr(modelo, "feature_importances_"):
            return dict(sorted(zip(meta.get("features", MODEL_FEATURES), modelo.feature_importances_),
                               key=lambda x: x[1], reverse=True))
    except Exception:
        return None
    return None


@st.cache_data(show_spinner=False)
def _importancias_cache(versao: str, data_treino: str, features: tuple) -> dict | None:
    return _importancias({"versao": versao, "features": list(features)})


def pagina_modelo(ctx: dict) -> None:
    meta = ctx["meta"]
    page_header("Modelo de machine learning", "Como o índice de risco é calculado e o quanto ele acerta", ctx["chips"])
    if not meta:
        st.info("Nenhum modelo treinado ainda. Rode `python main.py`.", icon=":material/info:")
        return
    m = meta["metricas"]
    kpi_grid([
        {"rotulo": "Modelo em uso", "valor": meta["algoritmo"],
         "nota": f"versão {meta['versao']}, treinado em {pd.Timestamp(meta['data_treinamento']).strftime('%d/%m/%Y')}",
         "dica": "Algoritmo de machine learning que calcula o índice de risco, escolhido automaticamente "
                 "entre os modelos testados."},
        {"rotulo": "Recall", "valor": pct(m["recall"] * 100), "nota": "das falhas reais, quantas o modelo pega",
         "dica": "De cada 100 falhas reais, quantas o modelo antecipou. É a métrica mais importante: "
                 "falha não detectada é o pior erro em manutenção."},
        {"rotulo": "Precision", "valor": pct(m["precision"] * 100), "nota": "dos alertas, quantos viram falha",
         "dica": "De cada 100 alertas do modelo, quantos viraram falha de verdade. O resto são alarmes falsos."},
        {"rotulo": "F1-score", "valor": num(m["f1_score"], 2), "nota": "equilíbrio entre recall e precision",
         "dica": "Nota única (0 a 1) que equilibra recall e precision. Só fica alta se as duas forem boas."},
        {"rotulo": "ROC-AUC", "valor": num(m.get("roc_auc"), 2), "nota": f"PR-AUC {num(m.get('pr_auc'), 2)}",
         "dica": "Capacidade de separar 'vai falhar' de 'não vai falhar': 0,5 = chute, 1,0 = perfeito. "
                 "O PR-AUC é a versão mais exigente, própria para quando há poucas falhas nos dados."},
    ])
    st.markdown(
        f"Em linguagem simples: **de cada 100 falhas reais, o modelo antecipa {m['recall'] * 100:.0f}**. "
        f"E de cada 100 alertas que ele gera, **{m['precision'] * 100:.0f} viram falha de fato**. "
        "Os demais são alarmes falsos, o preço de detectar mais falhas. "
        f"Conta como alerta todo índice a partir de **{LIMIAR_ALERTA}** (status Alto risco), o mesmo ponto em que o "
        "painel dá prazo de manutenção. Esse equilíbrio pode ser ajustado mudando esse ponto de corte (threshold)."
    )
    st.caption("Métricas calculadas sobre dados sintéticos: validam o pipeline, não o desempenho em equipamentos reais."
               + (" O modelo foi escolhido por validação cruzada no tempo (treina no passado, valida no período "
                  "seguinte) e medido uma única vez na base de teste (os meses mais recentes)."
                  if "metricas_validacao" in meta else ""))

    faixas = meta.get("taxa_falha_por_faixa")
    if faixas:
        st.subheader("O que o índice de risco significa na prática")
        tabela(pd.DataFrame([{"Status": f["faixa"], "Índice": f"{f['indice_de']} a {f['indice_ate']}",
                              "Registros no teste": f["registros"],
                              "Falharam de verdade": pct(f["taxa_falha_real"] * 100)
                              if f["taxa_falha_real"] is not None else "–"} for f in faixas]))
        st.caption("O índice é uma nota de prioridade, não a chance de falhar: quanto maior o índice, mais os "
                   "equipamentos falharam de fato, mas um índice 80 não significa 80% de chance de falha.")

    c1, c2 = st.columns(2)
    with c1:
        if all(k in m for k in ("verdadeiros_positivos", "falsos_positivos", "verdadeiros_negativos", "falsos_negativos")):
            grafico(g.matriz_confusao(m["verdadeiros_positivos"], m["falsos_positivos"],
                                      m["verdadeiros_negativos"], m["falsos_negativos"]),
                    subtitulo="Verde = acertos · vermelho = erros")
    with c2:
        imp = _importancias_cache(meta["versao"], meta["data_treinamento"],
                                  tuple(meta.get("features", MODEL_FEATURES)))
        if imp:
            grafico(g.importancia_variaveis(imp, NOMES_FATORES), subtitulo="Quanto cada variável pesa nas decisões (soma 100%)")
        else:
            figura = REPORTS_DIR / "figures" / "feature_importance.png"
            if figura.exists():
                with card("Peso de cada variável no modelo"):
                    st.image(str(figura))

    arq = REPORTS_DIR / "metrics" / "metricas_modelos.json"
    if arq.exists():
        with open(arq, encoding="utf-8") as f:
            comp = json.load(f)
        escolhido = comp.pop("modelo_selecionado", None) or meta.get("algoritmo")
        linhas, destaque = [], []
        for nome, v in comp.items():
            if isinstance(v, dict):
                if nome == escolhido:
                    destaque.append(len(linhas))
                linhas.append({"Modelo": nome + (" · em uso" if nome == escolhido else ""),
                               "Recall": v.get("recall"), "Precision": v.get("precision"), "F1": v.get("f1_score"),
                               "ROC-AUC": v.get("roc_auc"), "PR-AUC": v.get("pr_auc"),
                               "Falhas não detectadas": v.get("falsos_negativos"),
                               "Alarmes falsos": v.get("falsos_positivos")})
        if linhas:
            st.subheader("Comparação dos modelos testados")
            tabela(pd.DataFrame(linhas), destacar=destaque)
    with st.expander("Variáveis usadas pelo modelo"):
        st.write(", ".join(nome_fator(f) for f in meta.get("features", MODEL_FEATURES)))
        st.caption("Custo, tempo de parada, componente e tipo de manutenção não entram no modelo, "
                   "porque só são conhecidos depois da falha (evita data leakage).")


# ---------------------------------------------------------------------
# Assistente
# ---------------------------------------------------------------------
def _chave_api() -> str | None:
    import os

    # Lê a variável de ambiente ANTES de tocar em st.secrets: o Streamlit copia
    # as chaves do secrets.toml para os.environ, e uma linha vazia lá
    # (GROQ_API_KEY = "") apagaria a chave salva no Windows.
    chave_ambiente = os.environ.get("GROQ_API_KEY", "").strip()
    try:
        chave = str(st.secrets.get("GROQ_API_KEY") or "").strip()
        if chave:
            return chave
    except Exception:
        pass
    return chave_ambiente or None


def _render_mensagem(msg: dict, indice_msg: int) -> None:
    with st.chat_message(msg["role"], avatar=":material/person:" if msg["role"] == "user" else ":material/build:"):
        st.markdown(escapar_md(msg["content"]))
        if msg.get("grafico") is not None:
            fig = g.de_especificacao(msg["grafico"])
            if fig is not None:
                aplicar_tema(fig)
                st.plotly_chart(fig, width="stretch", config=CONFIG, key=f"graf_{indice_msg}", theme=None)
        if msg.get("tabela") is not None and len(msg["tabela"]):
            with st.expander("Ver tabela"):
                tabela(msg["tabela"])
        if msg.get("fonte") == "ia":
            st.caption("Resposta do modo IA, com números consultados nos dados do pipeline.")


def _usar_sugestao(chave: str) -> None:
    """Clique numa sugestão: vira a próxima pergunta e a pílula volta a ficar desmarcada."""
    marcadas = st.session_state.get(chave) or []
    if marcadas:
        st.session_state["pergunta_pendente"] = marcadas[-1]
    st.session_state[chave] = []


def _sugestoes(rotulo: str, opcoes: list[str], chave: str) -> None:
    # selection_mode="multi" só para o valor ser sempre uma lista (nunca None):
    # versões mais antigas do Streamlit tratam mal o None nos testes automáticos
    if opcoes:
        st.pills(rotulo, opcoes, selection_mode="multi", key=chave, on_change=_usar_sugestao, args=(chave,))


def pagina_assistente(ctx: dict) -> None:
    chave = _chave_api()
    tem_ia = bool(chave)
    page_header("Assistente de manutenção", "Pergunte em português sobre risco, causas, ações, KPIs e custos",
                ctx["chips"])

    c_conf, c_modo, c_rel, c_limpar = st.columns([1.1, 2.4, 1.2, 1.2], vertical_alignment="center")
    with c_conf:
        with st.popover("Configurações", icon=":material/tune:", width="stretch"):
            usar_ia = st.toggle("Usar IA (Groq)", value=tem_ia, disabled=not tem_ia, key="assistente_usar_ia",
                                help="Com a IA, o assistente entende perguntas livres e combina várias consultas. "
                                     "Para ativar, defina GROQ_API_KEY (variável de ambiente ou .streamlit/secrets.toml). "
                                     "Sem chave, tudo funciona no modo local, offline e sem custo.")
            modelo = MODELO_PADRAO
            if usar_ia and tem_ia:
                modelo = st.selectbox("Modelo de IA", list(MODELOS), key="assistente_modelo",
                                      format_func=lambda nome: f"{nome} — {MODELOS[nome]}")
            if not tem_ia:
                st.caption("Sem chave de API: o assistente responde no modo local.")
    assinatura = (usar_ia, modelo, ctx["assinatura_dados"])
    if st.session_state.get("assistente_assinatura") != assinatura:
        st.session_state["assistente"] = Assistente(ctx["dados_full"], usar_ia=usar_ia, api_key=chave, modelo=modelo)
        st.session_state["assistente_assinatura"] = assinatura
    assistente: Assistente = st.session_state["assistente"]
    with c_modo:
        if assistente.modo == "ia":
            st.markdown(f"<span class='mai-modo'>IA ativa · {assistente.ia.modelo}</span>", unsafe_allow_html=True)
        else:
            motivo = "sem chave de API" if not tem_ia else ("IA desligada" if not usar_ia else "IA indisponível")
            st.markdown(f"<span class='mai-modo local'>Modo local · offline ({motivo})</span>", unsafe_allow_html=True)
    with c_rel:
        st.download_button("Baixar relatório", data=assistente.relatorio(), icon=":material/download:",
                           file_name=f"relatorio_siprev_{pd.Timestamp.now():%Y%m%d_%H%M}.txt",
                           mime="text/plain", width="stretch")
    with c_limpar:
        if st.button("Limpar conversa", icon=":material/delete:", width="stretch"):
            st.session_state["chat"] = []
            st.session_state["chat_contexto"] = {}
            st.rerun()

    chat = st.session_state.setdefault("chat", [])
    contexto = st.session_state.setdefault("chat_contexto", {})

    if not chat:
        texto = "Comece por uma destas perguntas ou escreva a sua"
        if ctx.get("filtros"):
            texto += " (sugestões a partir dos filtros atuais; as respostas consideram a planta toda)"
        _sugestoes(texto + ":", sugestoes_iniciais(ctx["base"], 9), "sugestoes_iniciais")

    for i, msg in enumerate(chat):
        _render_mensagem(msg, i)

    if chat and chat[-1]["role"] == "assistant" and chat[-1].get("sugestoes"):
        _sugestoes("Continuar com:", chat[-1]["sugestoes"][:4], f"sugestoes_{len(chat)}")

    espaco(48)  # espaço para a última mensagem não ficar atrás da caixa de pergunta

    pergunta = st.chat_input("Ex.: Quais bombas estão em alto risco?")
    pergunta = pergunta or st.session_state.pop("pergunta_pendente", None)
    if pergunta:
        historico = [{"role": m["role"], "content": m["content"]} for m in chat]
        chat.append({"role": "user", "content": pergunta})
        with st.spinner("Consultando os dados..."):
            resposta = assistente.responder(pergunta, contexto, historico)
        st.session_state["chat_contexto"] = resposta.contexto or contexto
        chat.append({"role": "assistant", "content": resposta.texto, "tabela": resposta.tabela,
                     "grafico": resposta.grafico, "sugestoes": resposta.sugestoes, "fonte": resposta.fonte})
        st.rerun()


PAGINAS = {
    "Visão geral": (pagina_visao_geral, ":material/dashboard:"),
    "Equipamentos": (pagina_equipamentos, ":material/precision_manufacturing:"),
    "Manutenção preditiva": (pagina_preditiva, ":material/event_upcoming:"),
    "Confiabilidade": (pagina_confiabilidade, ":material/monitor_heart:"),
    "Custos": (pagina_custos, ":material/payments:"),
    "Modelo": (pagina_modelo, ":material/model_training:"),
    "Assistente": (pagina_assistente, ":material/forum:"),
}
