"""
src/assistant/local.py
=========================
Modo LOCAL do assistente: 100% offline, sem custo e sem enviar dados
para fora da empresa.

Fluxo:
  1. `nlu.entender` interpreta a pergunta (equipamentos, filtros,
     métricas, ordem, período, intenções).
  2. Se a pergunta usar um pronome ("e a vibração dele?"), aproveita o
     equipamento da pergunta anterior (contexto da conversa).
  3. Escolhe a intenção principal e chama a ferramenta da
     `BaseConhecimento`.
  4. Monta uma `Resposta` com texto, tabela, gráfico e sugestões de
     próximas perguntas.

O assistente nunca inventa número: se não sabe calcular, diz o que
sabe responder.
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd

from src.assistant.base import (
    JANELA_AGENDAMENTO_DIAS,
    METRICAS,
    ORDEM_STATUS,
    SENSORES,
    BaseConhecimento,
    nome_fator,
)
from src.assistant.formatacao import brl, horas, num, pct
from src.assistant.nlu import Entendimento, entender
from src.assistant.resposta import Grafico, Resposta

ICONES = {"Crítico": "🔴", "Alto risco": "🔶", "Atenção": "⚠️", "Normal": "✅"}

EXEMPLOS_PERGUNTAS = [
    "Quais máquinas precisam de atenção?",
    "Qual o risco do M-201 e por quê?",
    "O que devo fazer com o AG-401?",
    "Compare P-101 e P-102",
    "Top 3 equipamentos com mais falhas em 2025",
    "Qual o pior MTBF por área?",
    "Quais bombas estão em alto risco?",
    "Como evoluiu a vibração do M-201?",
    "Quais componentes mais falham na Fermentação?",
    "Monte o plano de manutenção",
    "Quanto gastamos com corretiva nos últimos 6 meses?",
    "Me dê um relatório geral",
]

def cap(texto: str) -> str:
    """Primeira letra maiúscula sem mexer no resto (mantém 'MTBF')."""
    return texto[:1].upper() + texto[1:] if texto else texto


NOMES_DIMENSAO = {"area": "área", "tipo_equipamento": "tipo", "criticidade": "criticidade",
                  "classificacao_risco": "status"}


def formatar_valor(metrica: str, valor) -> str:
    meta = METRICAS.get(metrica)
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return "N/D"
    if meta is None:
        return num(valor, 1)
    if meta.unidade == "R$":
        return brl(valor)
    if meta.unidade == "%":
        return pct(valor, 1 if metrica == "disponibilidade_pct" else 0)
    if meta.unidade == "h":
        return horas(valor, 1 if metrica == "mttr_horas" else 0)
    if metrica == "vibracao":
        return f"{num(valor, 2)} mm/s"
    if metrica in ("temperatura",):
        return f"{num(valor, 1)} °C"
    if metrica == "corrente":
        return f"{num(valor, 1)} A"
    if metrica == "pressao":
        return f"{num(valor, 2)} bar"
    if metrica == "dias_desde_ultima_manutencao":
        return f"{num(valor, 0)} dia" + ("" if round(float(valor)) == 1 else "s")
    if metrica == "numero_falhas":
        return num(valor, 0)
    return num(valor, 1)


def plural(tipo: str) -> str:
    t = tipo.lower()
    return t + ("es" if t.endswith(("r", "z", "s")) else "s")


def _descrever_filtros(filtros: dict, periodo: dict | None = None) -> str:
    partes = []
    if filtros.get("tipo_equipamento"):
        partes.append(", ".join(plural(t) for t in filtros["tipo_equipamento"]))
    if filtros.get("area"):
        partes.append("da área " + " / ".join(filtros["area"]))
    if filtros.get("criticidade"):
        partes.append("de criticidade " + " / ".join(c.lower() for c in filtros["criticidade"]))
    if filtros.get("classificacao_risco"):
        partes.append("com status " + " / ".join(filtros["classificacao_risco"]))
    if periodo:
        partes.append(f"no período {periodo['rotulo']}")
    return " ".join(partes)


class AssistenteLocal:
    fonte = "local"

    def __init__(self, dados: dict):
        self.base = BaseConhecimento(dados)

    # -----------------------------------------------------------------
    # Ponto de entrada
    # -----------------------------------------------------------------
    def responder(self, pergunta: str, contexto: dict | None = None) -> Resposta:
        contexto = contexto or {}
        if not pergunta or not pergunta.strip():
            return self._ajuda(entendeu=False)
        if len(self.base.visao) == 0:
            return Resposta("Ainda não há dados no banco. Rode o pipeline primeiro: `python main.py`.", intencao="sem_dados")

        e = entender(pergunta, self.base.tags, self.base.valores_unicos("area"),
                     self.base.valores_unicos("tipo_equipamento"), self.base.data_mais_recente())

        if e.usa_contexto and contexto.get("tags"):
            e.tags = list(contexto["tags"])
        if not e.metricas and e.usa_contexto and contexto.get("metricas") and not e.intencoes:
            e.metricas = list(contexto["metricas"])

        resposta = self._rotear(e)
        resposta.contexto = {
            "tags": e.tags or contexto.get("tags", []),
            "metricas": e.metricas,
            "filtros": e.filtros,
        }
        return resposta

    # -----------------------------------------------------------------
    # Roteamento
    # -----------------------------------------------------------------
    def _rotear(self, e: Entendimento) -> Resposta:
        palavras = len(e.texto.split())
        sem_entidades = not (e.tags or e.metricas or e.filtros)

        if e.tem("saudacao") and palavras <= 4 and sem_entidades:
            return self._saudacao()
        if e.tem("agradecimento") and palavras <= 5 and sem_entidades:
            return Resposta("De nada! Se precisar, é só perguntar. 🙂",
                            sugestoes=["Quais máquinas precisam de atenção?", "Me dê um relatório geral"],
                            intencao="agradecimento")
        if e.tem("ajuda") and not e.tags:
            return self._ajuda(entendeu=True)
        if e.tem("relatorio") and not e.tags:
            return self._relatorio()

        if len(e.tags) >= 2 or (e.tem("comparar") and e.tags):
            return self._comparar(e)

        if len(e.tags) == 1:
            tag = e.tags[0]
            if e.tem("agendamento"):
                return self._agendamento(tag)
            if e.tem("recomendacao"):
                return self._recomendacoes(tag)
            if e.tem("historico_falhas"):
                return self._falhas_recentes(tag)
            if e.tem("componentes"):
                return self._componentes(e, tag)
            if e.tem("tendencia"):
                return self._tendencia(e, tag)
            if e.tem("explicar"):
                return self._explicar(tag)
            metricas = [m for m in e.metricas if m != "risco_falha"]
            if metricas:
                return self._metricas_equipamento(tag, metricas)
            return self._status(tag)

        # sem equipamento citado
        if e.tem("agendamento"):
            return self._plano(e)
        if e.tem("tendencia"):
            return self._tendencia(e, None)
        if e.tem("componentes"):
            return self._componentes(e, None)
        if e.dimensao:
            return self._agrupar(e)
        if e.tem("contagem") and not e.metricas:
            return self._contagem(e)
        if (e.ordem or e.n) and (e.metricas or e.tem("lista", "lista_atencao") or "equipamento" in e.texto
                                 or "maquina" in e.texto):
            return self._ranking(e)
        if e.tem("recomendacao"):
            return self._recomendacoes_gerais(e)
        if e.tem("explicar") and "risco" in e.texto:
            criticos = self.base.ranking("risco_falha", "pior", 1)
            if len(criticos):
                return self._explicar(criticos.iloc[0]["equipamento"])
        if e.tem("lista_atencao") or e.status:
            return self._lista_atencao(e)
        if e.metricas:
            return self._kpis_gerais(e)
        if e.filtros or e.tem("lista"):
            return self._lista(e)
        return self._ajuda(entendeu=False)

    # -----------------------------------------------------------------
    # Respostas
    # -----------------------------------------------------------------
    def _saudacao(self) -> Resposta:
        criticos = self.base.criticos()
        if len(criticos):
            destaque = ", ".join(f"**{r.equipamento}** ({pct(r.risco_falha)})" for r in criticos.head(3).itertuples())
            texto = f"Olá! 👋 Agora, o que mais exige atenção é: {destaque}. Como posso ajudar?"
        else:
            texto = "Olá! 👋 Nenhum equipamento está em alto risco no momento. Como posso ajudar?"
        sug = ["Quais máquinas precisam de atenção?", "Me dê um relatório geral"]
        if len(criticos):
            sug.insert(0, f"O que devo fazer com o {criticos.iloc[0]['equipamento']}?")
        return Resposta(texto, sugestoes=sug, intencao="saudacao")

    def _ajuda(self, entendeu: bool) -> Resposta:
        exemplos = "\n".join(f"- {p}" for p in EXEMPLOS_PERGUNTAS)
        inicio = "Posso responder sobre" if entendeu else "Não entendi a pergunta. Eu respondo sobre"
        texto = (
            f"{inicio} os dados calculados pelo pipeline: risco de falha, causas, recomendações, "
            "agendamento, KPIs (MTBF, MTTR, disponibilidade, custos, downtime), comparações, rankings, "
            "tendências e componentes que mais falham. Posso filtrar por área, tipo, criticidade, status e período.\n\n"
            f"Exemplos:\n{exemplos}"
        )
        return Resposta(texto, sugestoes=EXEMPLOS_PERGUNTAS[:4], intencao="ajuda")

    def _status(self, tag: str) -> Resposta:
        info = self.base.status_equipamento(tag)
        if not info or info.get("risco_falha") is None:
            return Resposta(f"Não encontrei previsão para o equipamento '{tag}'. Verifique se a tag está correta.",
                            intencao="status")
        classe = info.get("classificacao_risco", "")
        fatores = ", ".join(nome_fator(f) for f in info["fatores_lista"]) or "não disponível"
        linhas = [
            f"**{tag}** está com risco de falha de **{pct(info['risco_falha'])}** — {ICONES.get(classe, '')} **{classe}**.",
        ]
        if info.get("posicao_ranking"):
            linhas.append(f"É o {info['posicao_ranking']}º maior risco entre {info['total_equipamentos']} equipamentos.")
        local = " · ".join(x for x in [info.get("tipo_equipamento"), info.get("area"),
                                       f"criticidade {info['criticidade'].lower()}" if info.get("criticidade") else None] if x)
        if local:
            linhas.append(f"_{local}_")
        linhas.append(f"\nPrincipais fatores: {fatores}.")
        leituras = [f"{cap(METRICAS[s].nome)}: {formatar_valor(s, info.get(s))}"
                    for s in SENSORES if info.get(s) is not None]
        if leituras:
            linhas.append("Última leitura — " + " | ".join(leituras))
        ag = self.base.agendamento(tag)
        if ag:
            linhas.append("\n➡️ " + ("Manutenção **IMEDIATA** recomendada." if ag["imediato"]
                                     else f"Agendar manutenção em até {ag['dias']} dias (até {ag['data_limite']})."))
        return Resposta("\n".join(linhas), intencao="status",
                        sugestoes=[f"Por que o risco do {tag} está assim?", f"O que devo fazer com o {tag}?",
                                   f"Como evoluiu a vibração do {tag}?", f"Quais componentes mais falham no {tag}?"])

    def _explicar(self, tag: str) -> Resposta:
        info = self.base.status_equipamento(tag)
        if not info:
            return Resposta(f"Não encontrei o equipamento '{tag}'.", intencao="explicar")
        visao = self.base.visao
        linhas = [f"O risco do **{tag}** é **{pct(info.get('risco_falha'))}** ({info.get('classificacao_risco')}). "
                  "Os fatores que mais pesam no modelo para ele são:"]
        tabela = []
        for fator in info["fatores_lista"]:
            valor = info.get(fator)
            if valor is not None and fator in visao.columns:
                media = visao[fator].mean()
                dif = (valor - media) / media * 100 if media else 0
                sentido = "acima" if dif >= 0 else "abaixo"
                linhas.append(f"- **{cap(nome_fator(fator))}**: {formatar_valor(fator, valor)} — "
                              f"{num(abs(dif), 0)}% {sentido} da média da planta ({formatar_valor(fator, media)})")
                tabela.append({"fator": nome_fator(fator), "equipamento": valor, "média da planta": round(media, 2)})
            else:
                linhas.append(f"- **{cap(nome_fator(fator))}**")
        if info.get("numero_falhas") is not None:
            linhas.append(f"\nHistórico: {num(info['numero_falhas'])} falhas registradas, "
                          f"MTBF de {formatar_valor('mtbf_horas', info.get('mtbf_horas'))}.")
        linhas.append("\n_O modelo usa o histórico de sensores e falhas; os fatores mostram o que mais contribui, "
                      "não uma causa confirmada. Confirme em campo._")
        return Resposta("\n".join(linhas), tabela=pd.DataFrame(tabela) if tabela else None, intencao="explicar",
                        sugestoes=[f"O que devo fazer com o {tag}?", f"Como evoluiu a vibração do {tag}?",
                                   f"Quando agendar a manutenção do {tag}?"])

    def _recomendacoes(self, tag: str) -> Resposta:
        acoes = self.base.recomendacoes(tag)
        info = self.base.status_equipamento(tag)
        if not info:
            return Resposta(f"Não encontrei o equipamento '{tag}'.", intencao="recomendacao")
        cabecalho = (f"Para o **{tag}** ({pct(info.get('risco_falha'))} de risco, "
                     f"{ICONES.get(info.get('classificacao_risco'), '')} {info.get('classificacao_risco')}), recomendo:")
        corpo = "\n".join(f"{i}. {a}" for i, a in enumerate(acoes, 1)) if acoes else "Manter o plano preventivo atual."
        rodape = "\n\n_Recomendações geradas a partir dos dados. A decisão final é do engenheiro responsável._"
        return Resposta(f"{cabecalho}\n{corpo}{rodape}", intencao="recomendacao",
                        sugestoes=[f"Quais componentes mais falham no {tag}?", f"Últimas falhas do {tag}",
                                   "Monte o plano de manutenção"])

    def _recomendacoes_gerais(self, e: Entendimento) -> Resposta:
        alvo = self.base.ranking("risco_falha", "pior", e.n or 3, e.filtros or None)
        if len(alvo) == 0:
            return Resposta("Nenhum equipamento encontrado com esses filtros.", intencao="recomendacao")
        blocos = ["Prioridades de ação, do maior para o menor risco:"]
        for r in alvo.itertuples():
            acoes = self.base.recomendacoes(r.equipamento)[:2]
            blocos.append(f"\n**{r.equipamento}** — {pct(r.risco_falha)} ({r.classificacao_risco})")
            blocos.extend(f"- {a}" for a in acoes)
        return Resposta("\n".join(blocos), intencao="recomendacao",
                        sugestoes=["Monte o plano de manutenção", f"Por que o {alvo.iloc[0]['equipamento']} está em risco?"])

    def _agendamento(self, tag: str) -> Resposta:
        ag = self.base.agendamento(tag)
        if not ag:
            return Resposta(f"Não encontrei previsão para o equipamento '{tag}'. Verifique se a tag está correta.",
                            intencao="agendamento")
        if ag["imediato"]:
            prazo = "IMEDIATAMENTE — risco crítico de falha"
        else:
            prazo = f"em até {ag['dias']} dias (até aproximadamente {ag['data_limite']})"
        texto = (f"Para o **{tag}** (risco atual: {pct(ag['risco_falha'])}, {ag['classificacao_risco']}), "
                 f"recomendo agendar a manutenção **{prazo}**.\n\n"
                 "_Regra administrativa por faixa de risco "
                 f"(Crítico: imediato · Alto risco: {JANELA_AGENDAMENTO_DIAS['Alto risco']} dias · "
                 f"Atenção: {JANELA_AGENDAMENTO_DIAS['Atenção']} dias · Normal: {JANELA_AGENDAMENTO_DIAS['Normal']} dias). "
                 "Use como prioridade de agenda, não como data exata da falha._")
        return Resposta(texto, intencao="agendamento",
                        sugestoes=[f"O que devo fazer com o {tag}?", "Monte o plano de manutenção"])

    def _plano(self, e: Entendimento) -> Resposta:
        plano = self.base.plano_agendamento(e.filtros or None)
        if len(plano) == 0:
            return Resposta("Não há previsões para montar o plano.", intencao="plano")
        if not e.filtros:
            plano = plano[plano["classificacao_risco"] != "Normal"] if (plano["classificacao_risco"] != "Normal").any() else plano
        linhas = ["Plano de manutenção sugerido, por prioridade de risco:"]
        for r in plano.itertuples():
            linhas.append(f"- {ICONES.get(r.classificacao_risco, '')} **{r.equipamento}** — {pct(r.risco_falha)} → {r.prazo}")
        tabela = plano.rename(columns={"equipamento": "Equipamento", "risco_falha": "Risco (%)",
                                       "classificacao_risco": "Status", "prazo": "Prazo"})
        return Resposta("\n".join(linhas), tabela=tabela, intencao="plano",
                        sugestoes=[f"O que devo fazer com o {plano.iloc[0]['equipamento']}?", "Me dê um relatório geral"])

    def _metricas_equipamento(self, tag: str, metricas: list[str]) -> Resposta:
        info = self.base.status_equipamento(tag)
        if not info:
            return Resposta(f"Não encontrei indicadores para o equipamento '{tag}'.", intencao="kpi_equipamento")
        visao = self.base.visao
        linhas = []
        for m in metricas:
            valor = info.get(m)
            if valor is None and m == "mtbf_horas":
                linhas.append(f"- **MTBF**: não calculável (poucas falhas)")
                continue
            if valor is None and m == "mttr_horas":
                linhas.append(f"- **MTTR**: não calculável (sem falhas)")
                continue
            if m in visao.columns and visao[m].notna().sum() > 1 and valor is not None:
                media = visao[m].mean()
                posicao = visao[m].rank(ascending=not METRICAS[m].maior_e_pior)[visao["equipamento"] == tag].iloc[0]
                linhas.append(f"- **{cap(METRICAS[m].nome)}**: {formatar_valor(m, valor)} "
                              f"(média da planta: {formatar_valor(m, media)}; {int(posicao)}º pior de {len(visao)})")
            else:
                linhas.append(f"- **{cap(METRICAS[m].nome)}**: {formatar_valor(m, valor)}")
        extras = [m for m in ["mtbf_horas", "mttr_horas", "disponibilidade_pct", "numero_falhas", "custo_total",
                              "downtime_total_horas"] if m not in metricas and info.get(m) is not None]
        texto = f"Indicadores de **{tag}**:\n" + "\n".join(linhas)
        if extras:
            texto += "\n\nOutros indicadores: " + " · ".join(
                f"{METRICAS[m].nome}: {formatar_valor(m, info.get(m))}" for m in extras)
        return Resposta(texto, intencao="kpi_equipamento",
                        sugestoes=[f"Qual o risco do {tag}?", f"Compare {tag} com a média da planta",
                                   f"Como evoluiu o custo do {tag}?"])

    def _comparar(self, e: Entendimento) -> Resposta:
        tags = e.tags
        if len(tags) < 2:
            return self._status(tags[0])
        metricas = e.metricas or None
        df = self.base.comparar(tags, metricas)
        if len(df) < 2:
            return Resposta("Não encontrei dados suficientes para comparar esses equipamentos.", intencao="comparar")
        linhas = [f"Comparação entre {', '.join('**' + t + '**' for t in tags)}:"]
        for m in [c for c in df.columns if c != "equipamento"]:
            meta = METRICAS[m]
            serie = df.set_index("equipamento")[m]
            if serie.isna().all():
                continue
            valores = " vs ".join(f"{t}: {formatar_valor(m, serie.get(t))}" for t in tags if t in serie.index)
            if serie.round(1).nunique() == 1:
                veredito = "empate"
            else:
                veredito = "pior: " + (serie.idxmax() if meta.maior_e_pior else serie.idxmin())
            linhas.append(f"- **{cap(meta.nome)}** — {valores} → {veredito}")
        tabela = df.copy()
        tabela.columns = ["Equipamento"] + [cap(METRICAS[c].nome) for c in df.columns[1:]]
        grafico = None
        if "risco_falha" in df.columns:
            grafico = Grafico("barra", df[["equipamento", "risco_falha"]], "equipamento", "risco_falha",
                              "Risco de falha (%)", unidade="%")
        return Resposta("\n".join(linhas), tabela=tabela, grafico=grafico, intencao="comparar",
                        sugestoes=[f"O que devo fazer com o {tags[0]}?", f"Por que o {tags[0]} está em risco?"])

    def _ranking(self, e: Entendimento) -> Resposta:
        metrica = next((m for m in e.metricas), "risco_falha")
        ordem = e.ordem or "pior"
        n = e.n or 5
        df = self.base.ranking(metrica, ordem, n, e.filtros or None, e.periodo)
        if len(df) == 0:
            return Resposta("Nenhum equipamento encontrado com esses critérios.", intencao="ranking")
        meta = METRICAS[metrica]
        rotulo_ordem = {"pior": "piores", "melhor": "melhores", "maior": "maiores", "menor": "menores"}[ordem]
        desc = _descrever_filtros(e.filtros, e.periodo)
        titulo = f"Os {len(df)} {rotulo_ordem} em **{meta.nome}**" + (f" ({desc})" if desc else "") + ":"
        linhas = [titulo]
        for i, r in enumerate(df.itertuples(), 1):
            extra = f" — {ICONES.get(r.classificacao_risco, '')} {r.classificacao_risco}" \
                if hasattr(r, "classificacao_risco") and isinstance(r.classificacao_risco, str) else ""
            linhas.append(f"{i}. **{r.equipamento}**: {formatar_valor(metrica, getattr(r, metrica))}{extra}")
        tabela = df.rename(columns={"equipamento": "Equipamento", "area": "Área", metrica: cap(meta.nome),
                                    "classificacao_risco": "Status", "risco_falha": "Risco (%)"})
        grafico = Grafico("barra_h", df, "equipamento", metrica, cap(meta.nome),
                          cor="classificacao_risco" if "classificacao_risco" in df.columns else None,
                          unidade=meta.unidade)
        return Resposta("\n".join(linhas), tabela=tabela, grafico=grafico, intencao="ranking",
                        sugestoes=[f"Qual o risco do {df.iloc[0]['equipamento']}?",
                                   f"Por que o {df.iloc[0]['equipamento']} está assim?",
                                   f"Qual o {meta.nome} por área?"])

    def _agrupar(self, e: Entendimento) -> Resposta:
        metrica = next((m for m in e.metricas), "risco_falha")
        dim = e.dimensao or "area"
        df = self.base.agrupar(dim, metrica, e.periodo)
        if len(df) == 0:
            return Resposta("Não consegui agrupar esses dados.", intencao="agrupamento")
        meta = METRICAS[metrica]
        ascendente = (e.ordem in ("melhor",) and meta.maior_e_pior) or (e.ordem == "pior" and not meta.maior_e_pior) \
            or e.ordem == "menor"
        df = df.sort_values(metrica, ascending=ascendente).reset_index(drop=True)
        soma = metrica in ("numero_falhas", "custo_total", "custo_corretiva", "custo_preventiva", "downtime_total_horas")
        agregacao = "soma" if soma else "média"
        linhas = [f"**{cap(meta.nome)}** por {NOMES_DIMENSAO.get(dim, dim)} ({agregacao}"
                  + (f", {e.periodo['rotulo']}" if e.periodo else "") + "):"]
        for r in df.itertuples():
            linhas.append(f"- **{getattr(r, dim)}**: {formatar_valor(metrica, getattr(r, metrica))}")
        if e.ordem:
            linhas.append(f"\n{'Pior' if e.ordem == 'pior' else 'Destaque'}: **{df.iloc[0][dim]}**.")
        grafico = Grafico("barra", df, dim, metrica, f"{cap(meta.nome)} por {NOMES_DIMENSAO.get(dim, dim)}",
                          unidade=meta.unidade)
        return Resposta("\n".join(linhas), tabela=df.rename(columns={dim: NOMES_DIMENSAO.get(dim, dim).capitalize(),
                                                                     metrica: cap(meta.nome)}),
                        grafico=grafico, intencao="agrupamento",
                        sugestoes=[f"Quais equipamentos da {df.iloc[0][dim]} estão em risco?"] if dim == "area" else [])

    def _contagem(self, e: Entendimento) -> Resposta:
        filtros = e.filtros
        total = self.base.contar(filtros or None)
        desc = _descrever_filtros(filtros)
        if not filtros:
            por_status = self.base.resumo_kpis().get("por_status", {})
            partes = " · ".join(f"{ICONES[s]} {s}: {por_status.get(s, 0)}" for s in ORDEM_STATUS)
            return Resposta(f"São **{total} equipamentos** monitorados.\n\n{partes}", intencao="contagem")
        lista = self.base.filtrar(filtros)
        nomes = ", ".join(lista.sort_values("risco_falha", ascending=False)["equipamento"]) if total else ""
        texto = f"**{total}** equipamento(s) {desc}" + (f": {nomes}." if nomes else ".")
        return Resposta(texto, intencao="contagem")

    def _lista_atencao(self, e: Entendimento) -> Resposta:
        filtros = dict(e.filtros)
        if not filtros.get("classificacao_risco"):
            filtros["classificacao_risco"] = ["Crítico", "Alto risco", "Atenção"]
        df = self.base.filtrar(filtros).sort_values("risco_falha", ascending=False)
        desc = _descrever_filtros({k: v for k, v in filtros.items() if k != "classificacao_risco"})
        if len(df) == 0:
            return Resposta("Nenhuma máquina precisa de atenção agora" + (f" ({desc})" if desc else "")
                            + " — todas estão com risco Normal.", intencao="lista_atencao")
        if e.status:
            desc_status = _descrever_filtros(filtros)
            prefixo = "" if filtros.get("tipo_equipamento") else "Equipamentos "
            linhas = [cap(f"{prefixo}{desc_status}".strip()) + f" ({len(df)}):"]
        else:
            linhas = ["Estas máquinas precisam de atenção" + (f" ({desc})" if desc else "")
                      + ", da mais urgente para a menos urgente:"]
        for r in df.itertuples():
            fatores = ", ".join(nome_fator(f) for f in str(r.principais_fatores).split(";")) \
                if isinstance(getattr(r, "principais_fatores", None), str) else "não disponível"
            area = r.area if isinstance(getattr(r, "area", None), str) else "área não identificada"
            linhas.append(f"- {ICONES.get(r.classificacao_risco, '')} **{r.equipamento}** ({area}): "
                          f"{pct(r.risco_falha)} — {r.classificacao_risco}. Fatores: {fatores}")
        grafico = Grafico("barra_h", df[["equipamento", "risco_falha", "classificacao_risco"]], "equipamento",
                          "risco_falha", "Risco de falha (%)", cor="classificacao_risco", unidade="%")
        return Resposta("\n".join(linhas), grafico=grafico, intencao="lista_atencao",
                        sugestoes=[f"O que devo fazer com o {df.iloc[0]['equipamento']}?", "Monte o plano de manutenção",
                                   f"Por que o {df.iloc[0]['equipamento']} está em risco?"])

    def _lista(self, e: Entendimento) -> Resposta:
        df = self.base.filtrar(e.filtros or None).sort_values("risco_falha", ascending=False)
        desc = _descrever_filtros(e.filtros)
        if len(df) == 0:
            return Resposta("Nenhum equipamento encontrado" + (f" {desc}" if desc else "") + ".", intencao="lista")
        linhas = [f"Equipamentos{(' ' + desc) if desc else ''} ({len(df)}):"]
        for r in df.itertuples():
            linhas.append(f"- {ICONES.get(r.classificacao_risco, '')} **{r.equipamento}** — {pct(r.risco_falha)} ({r.classificacao_risco})")
        return Resposta("\n".join(linhas), intencao="lista",
                        sugestoes=[f"Qual o risco do {df.iloc[0]['equipamento']}?"])

    def _kpis_gerais(self, e: Entendimento) -> Resposta:
        resumo = self.base.resumo_kpis(e.filtros or None, e.periodo)
        desc = _descrever_filtros(e.filtros, e.periodo)
        sufixo = f" ({desc})" if desc else ""
        frases = []
        for m in e.metricas:
            if m == "custo_total" and resumo.get("custo_total") is not None:
                frases.append(f"O custo total de manutenção{sufixo} é **{brl(resumo['custo_total'])}**.")
                if resumo.get("custo_corretiva") is not None and not e.periodo:
                    frases.append(f"Corretiva: {brl(resumo['custo_corretiva'])} · Preventiva: {brl(resumo['custo_preventiva'])}.")
            elif m in ("custo_corretiva", "custo_preventiva"):
                if e.periodo:
                    df = self.base._historico_filtrado(e.filtros or None, e.periodo)
                    tipo = "Corretiva" if m == "custo_corretiva" else "Preventiva"
                    if "tipo_manutencao" in df.columns:
                        valor = df[df["tipo_manutencao"] == tipo]["custo_manutencao"].sum()
                        frases.append(f"O custo com {tipo.lower()}{sufixo} foi **{brl(valor)}**.")
                elif resumo.get(m.replace("custo_", "custo_")) is not None:
                    frases.append(f"O {METRICAS[m].nome}{sufixo} é **{brl(resumo[m])}**.")
            elif m == "numero_falhas" and resumo.get("falhas") is not None:
                frases.append(f"Foram registradas **{num(resumo['falhas'])} falhas**{sufixo}.")
            elif m == "mtbf_horas":
                frases.append(f"O MTBF médio{sufixo} é de **{horas(resumo['mtbf_medio'])}**."
                              if resumo.get("mtbf_medio") is not None else "Não há falhas suficientes para calcular o MTBF médio.")
            elif m == "mttr_horas":
                frases.append(f"O MTTR médio{sufixo} é de **{horas(resumo['mttr_medio'], 1)}**."
                              if resumo.get("mttr_medio") is not None else "Não há falhas suficientes para calcular o MTTR médio.")
            elif m == "disponibilidade_pct" and resumo.get("disponibilidade_media") is not None:
                frases.append(f"A disponibilidade média{sufixo} é de **{pct(resumo['disponibilidade_media'], 1)}**.")
            elif m == "downtime_total_horas" and resumo.get("downtime") is not None:
                frases.append(f"O downtime total acumulado{sufixo} é de **{horas(resumo['downtime'], 1)}**.")
            elif m == "risco_falha" and resumo.get("risco_medio") is not None:
                frases.append(f"O risco médio de falha{sufixo} é de **{pct(resumo['risco_medio'])}**.")
            elif METRICAS.get(m) and METRICAS[m].fonte == "sensor":
                df = self.base.filtrar(e.filtros or None)
                if m in df.columns:
                    frases.append(f"A {METRICAS[m].nome} média na última leitura{sufixo} é "
                                  f"**{formatar_valor(m, df[m].mean())}**; maior: {df.loc[df[m].idxmax(), 'equipamento']} "
                                  f"({formatar_valor(m, df[m].max())}).")
        if not frases:
            return self._ajuda(entendeu=False)
        m0 = e.metricas[0]
        return Resposta("\n".join(frases), intencao="kpi_geral",
                        sugestoes=[f"Qual o {METRICAS[m0].nome} por área?",
                                   f"Top 3 equipamentos com {'pior' if m0 in ('mtbf_horas', 'disponibilidade_pct') else 'maior'} {METRICAS[m0].nome}",
                                   f"Como evoluiu o {METRICAS[m0].nome} mês a mês?" if m0 in ("numero_falhas", "custo_total") else "Me dê um relatório geral"])

    def _componentes(self, e: Entendimento, tag: str | None) -> Resposta:
        df = self.base.falhas_por_componente(tag, e.filtros or None, e.periodo)
        alvo = f"no **{tag}**" if tag else (_descrever_filtros(e.filtros, e.periodo) or "na planta")
        if len(df) == 0:
            return Resposta(f"Não há falhas com componente registrado {alvo}.", intencao="componentes")
        total = df["falhas"].sum()
        linhas = [f"Componentes que mais falham {alvo}:"]
        for r in df.head(5).itertuples():
            linhas.append(f"- **{r.componente}**: {num(r.falhas)} falhas ({pct(r.falhas / total * 100)})"
                          + (f" — {brl(r.custo)}" if hasattr(r, "custo") else ""))
        top = df.iloc[0]
        linhas.append(f"\n➡️ O **{top['componente']}** responde por {pct(top['falhas'] / total * 100)} das falhas. "
                      "Bom candidato para análise de causa raiz e estoque de peças.")
        grafico = Grafico("barra", df.head(8), "componente", "falhas", "Falhas por componente")
        return Resposta("\n".join(linhas), tabela=df.rename(columns={"componente": "Componente", "falhas": "Falhas",
                                                                     "custo": "Custo (R$)"}),
                        grafico=grafico, intencao="componentes")

    def _tendencia(self, e: Entendimento, tag: str | None) -> Resposta:
        padrao = "vibracao" if tag else "numero_falhas"
        metrica = next((m for m in e.metricas if m in SENSORES or m in ("numero_falhas", "custo_total",
                                                                       "downtime_total_horas")), padrao)
        freq = "A" if ("anual" in e.texto or "por ano" in e.texto) else ("Q" if "trimestr" in e.texto else "M")
        serie = self.base.tendencia(tag, metrica, freq, e.filtros or None)
        alvo = f"do **{tag}**" if tag else (_descrever_filtros(e.filtros) or "da planta")
        meta = METRICAS[metrica]
        if len(serie) < 2:
            return Resposta(f"Não há histórico suficiente para mostrar a tendência de {meta.nome} {alvo}.",
                            intencao="tendencia")
        ultimos = serie.tail(6)[metrica]
        anteriores = serie.iloc[-12:-6][metrica] if len(serie) >= 12 else serie.head(max(1, len(serie) // 2))[metrica]
        variacao = (ultimos.mean() - anteriores.mean()) / anteriores.mean() * 100 if anteriores.mean() else 0
        if abs(variacao) < 5:
            leitura = "estável"
        else:
            leitura = "em alta" if variacao > 0 else "em queda"
        alerta = " ⚠️" if (variacao > 5 and meta.maior_e_pior) else ""
        pico = serie.loc[serie[metrica].idxmax()]
        texto = (f"Tendência de **{meta.nome}** {alvo} ({'mensal' if freq == 'M' else 'trimestral' if freq == 'Q' else 'anual'}): "
                 f"**{leitura}**{alerta} — {'+' if variacao >= 0 else ''}{num(variacao, 0)}% nos últimos períodos "
                 f"em relação aos anteriores.\n\nPico: {formatar_valor(metrica, pico[metrica])} em "
                 f"{pd.Timestamp(pico['periodo']).strftime('%m/%Y')}.")
        grafico = Grafico("linha", serie, "periodo", metrica, f"{cap(meta.nome)} {('— ' + tag) if tag else ''}",
                          unidade=meta.unidade)
        sug = [f"Por que o risco do {tag} está assim?", f"Como evoluiu a temperatura do {tag}?"] if tag \
            else ["Quais componentes mais falham?", "Como evoluiu o custo mês a mês?"]
        return Resposta(texto, grafico=grafico, intencao="tendencia", sugestoes=sug)

    def _falhas_recentes(self, tag: str) -> Resposta:
        df = self.base.falhas_recentes(tag, 5)
        if len(df) == 0:
            return Resposta(f"Não há falhas registradas para o **{tag}**.", intencao="historico_falhas")
        linhas = [f"Últimas falhas do **{tag}**:"]
        for r in df.itertuples():
            data = pd.Timestamp(r.data).strftime("%d/%m/%Y") if hasattr(r, "data") else ""
            linhas.append(f"- {data} — {getattr(r, 'componente', '') or 'componente não informado'}"
                          + (f", {num(r.tempo_parada, 1)} h parado" if hasattr(r, "tempo_parada") else "")
                          + (f", {brl(r.custo_manutencao)}" if hasattr(r, "custo_manutencao") else ""))
        return Resposta("\n".join(linhas), intencao="historico_falhas",
                        sugestoes=[f"Quais componentes mais falham no {tag}?", f"O que devo fazer com o {tag}?"])

    def _relatorio(self) -> Resposta:
        return Resposta(gerar_relatorio_executivo(self.base), intencao="relatorio",
                        sugestoes=["Monte o plano de manutenção", "Quais componentes mais falham?"])


def gerar_relatorio_executivo(base: BaseConhecimento) -> str:
    """Relatório executivo em texto simples (também usado no botão de
    download do dashboard)."""
    resumo = base.resumo_kpis()
    if resumo.get("equipamentos", 0) == 0 or "disponibilidade_media" not in resumo:
        return "Ainda não há indicadores calculados. Rode o pipeline (python main.py) primeiro."
    alertas = base.dados.get("alertas", pd.DataFrame())
    linhas = [
        "RELATÓRIO EXECUTIVO — MAINTENANCE AI",
        f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        "=" * 50,
        f"Equipamentos monitorados: {resumo['equipamentos']}",
        f"Disponibilidade média: {pct(resumo['disponibilidade_media'], 1)}",
    ]
    if resumo.get("mtbf_medio") is not None:
        linhas.append(f"MTBF médio: {horas(resumo['mtbf_medio'])}")
    if resumo.get("mttr_medio") is not None:
        linhas.append(f"MTTR médio: {horas(resumo['mttr_medio'], 1)}")
    if resumo.get("falhas") is not None:
        linhas.append(f"Total de falhas registradas: {num(resumo['falhas'])}")
    if resumo.get("custo_total") is not None:
        linhas.append(f"Custo total de manutenção: {brl(resumo['custo_total'])}")
    if resumo.get("downtime") is not None:
        linhas.append(f"Downtime total: {horas(resumo['downtime'], 1)}")
    if resumo.get("pct_corretiva") is not None:
        linhas.append(f"Manutenções corretivas: {pct(resumo['pct_corretiva'])} do total")
    linhas += ["", "EQUIPAMENTOS EM RISCO (Alto risco ou Crítico):"]
    criticos = base.criticos()
    if len(criticos) == 0:
        linhas.append("  Nenhum equipamento em risco alto ou crítico no momento.")
    else:
        for r in criticos.itertuples():
            linhas.append(f"  - {r.equipamento}: {pct(r.risco_falha)} ({r.classificacao_risco})")
    linhas += ["", f"ALERTAS ATIVOS: {len(alertas)}"]
    if len(alertas):
        for r in alertas.sort_values("prioridade", ascending=False).head(5).itertuples():
            linhas.append(f"  - [{r.nivel}] {r.equipamento} (prioridade {num(r.prioridade)})")
    if len(criticos):
        linhas += ["", "AÇÕES PRIORITÁRIAS:"]
        for r in criticos.head(3).itertuples():
            acoes = base.recomendacoes(r.equipamento)
            if acoes:
                linhas.append(f"  - {r.equipamento}: {acoes[0].replace('**', '')}")
    return "\n".join(linhas)
