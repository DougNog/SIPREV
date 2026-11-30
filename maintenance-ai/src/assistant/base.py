"""
src/assistant/base.py
========================
Base de conhecimento do assistente: junta as tabelas do banco
(equipamentos, previsões, indicadores, alertas, histórico) em uma visão
única por equipamento e oferece "ferramentas" de consulta.

As mesmas ferramentas são usadas pelos dois modos do assistente:
  - modo local (src/assistant/local.py), que interpreta a pergunta por
    regras e chama a ferramenta certa;
  - modo IA (src/assistant/ia.py), em que o modelo de linguagem decide
    quais ferramentas chamar.

Assim, nos dois modos, todo número da resposta vem dos dados do
pipeline. Nenhuma ferramenta inventa valor.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

import pandas as pd

from config.settings import RISK_THRESHOLDS
from src.prediction.alerts import calcular_prioridade

# ---------------------------------------------------------------------
# Catálogo de métricas que o assistente entende
# ---------------------------------------------------------------------


@dataclass(frozen=True)
class Metrica:
    chave: str          # nome da coluna na visão consolidada
    nome: str           # nome amigável
    unidade: str        # "%", "h", "R$", "" ...
    maior_e_pior: bool  # True se valor alto = situação ruim
    fonte: str          # "previsao", "indicador", "sensor", "alerta"


METRICAS: dict[str, Metrica] = {
    m.chave: m
    for m in [
        Metrica("risco_falha", "índice de risco", "índice", True, "previsao"),
        Metrica("prioridade", "prioridade de atendimento", "", True, "alerta"),
        Metrica("mtbf_horas", "MTBF", "h", False, "indicador"),
        Metrica("mttr_horas", "MTTR", "h", True, "indicador"),
        Metrica("disponibilidade_pct", "disponibilidade", "%", False, "indicador"),
        Metrica("numero_falhas", "número de falhas", "", True, "indicador"),
        Metrica("custo_total", "custo total", "R$", True, "indicador"),
        Metrica("custo_corretiva", "custo de corretiva", "R$", True, "indicador"),
        Metrica("custo_preventiva", "custo de preventiva", "R$", True, "indicador"),
        Metrica("downtime_total_horas", "downtime", "h", True, "indicador"),
        Metrica("temperatura", "temperatura", "°C", True, "sensor"),
        Metrica("vibracao", "vibração", "mm/s", True, "sensor"),
        Metrica("corrente", "corrente", "A", True, "sensor"),
        Metrica("pressao", "pressão", "bar", True, "sensor"),
        Metrica("horas_operacao", "horas de operação", "h", True, "sensor"),
        Metrica("dias_desde_ultima_manutencao", "dias desde a última manutenção", "dias", True, "sensor"),
    ]
}

SENSORES = ["temperatura", "vibracao", "corrente", "pressao", "horas_operacao", "dias_desde_ultima_manutencao"]

# janelas de agendamento sugeridas por faixa de risco (regra
# administrativa simples, não é uma previsão exata do momento da falha)
JANELA_AGENDAMENTO_DIAS = {
    "Crítico": 0,
    "Alto risco": 7,
    "Atenção": 21,
    "Normal": 60,
}

ORDEM_STATUS = ["Crítico", "Alto risco", "Atenção", "Normal"]

# Ordem de exibição dos tipos de manutenção; tipos que não estiverem aqui
# (ex.: "Inspeção de Rotina") aparecem depois, em ordem alfabética.
ORDEM_TIPOS_MANUTENCAO = ["Preventiva", "Corretiva"]

# Texto padrão para explicar o índice de risco onde ele aparecer.
NOTA_RISCO = ("Índice de risco do modelo, de 0 a 100. Serve para ordenar quem olhar primeiro; "
              "não é a probabilidade real de o equipamento falhar.")

# Ações sugeridas por fator de risco. São orientações gerais de
# manutenção; a decisão final é sempre do engenheiro responsável.
ACOES_POR_FATOR = {
    "vibracao": "Fazer análise de vibração (espectro) e verificar rolamentos, alinhamento, balanceamento e fixação da base.",
    "temperatura": "Inspecionar com termografia, conferir lubrificação, ventilação e sinais de sobrecarga.",
    "corrente": "Medir corrente nas três fases, verificar desequilíbrio, isolamento do motor e sobrecarga mecânica.",
    "pressao": "Verificar vedações, válvulas, obstruções na linha e calibração do sensor de pressão.",
    "horas_operacao": "Revisar o plano preventivo: o equipamento acumula muitas horas e pode precisar de revisão geral.",
    "dias_desde_ultima_manutencao": "Antecipar a preventiva: o intervalo desde a última manutenção está acima do usual.",
    "numero_falhas_anteriores": "Fazer análise de causa raiz (RCA) das falhas repetidas e avaliar troca do componente que mais falha.",
    "temp_vibracao_combinada": "Temperatura e vibração altas ao mesmo tempo: priorizar inspeção de rolamentos e lubrificação.",
    "uso_acumulado_normalizado": "Uso acumulado alto: avaliar revisão geral ou overhaul.",
}

NOMES_FATORES = {
    "vibracao": "vibração",
    "temperatura": "temperatura",
    "corrente": "corrente",
    "pressao": "pressão",
    "horas_operacao": "horas de operação",
    "dias_desde_ultima_manutencao": "dias desde a última manutenção",
    "numero_falhas_anteriores": "falhas anteriores",
    "temp_vibracao_combinada": "temperatura × vibração",
    "uso_acumulado_normalizado": "uso acumulado",
    "vibracao_vs_tipo": "vibração vs. tipo",
    "temperatura_vs_tipo": "temperatura vs. tipo",
}


def classificar_risco(pct: float) -> str:
    for label, (low, high) in RISK_THRESHOLDS.items():
        if low <= pct < high:
            return label
    return "Crítico"


def nome_fator(fator: str) -> str:
    return NOMES_FATORES.get(fator.strip(), fator.strip())


def _vazio(df) -> bool:
    return df is None or len(df) == 0


class BaseConhecimento:
    """Visão consolidada dos dados + ferramentas de consulta."""

    def __init__(self, dados: dict):
        self.dados = dados
        self.historico = self._preparar_historico(dados.get("historico"))
        self.visao = self._montar_visao(dados)

    # -----------------------------------------------------------------
    # Montagem
    # -----------------------------------------------------------------
    @staticmethod
    def _preparar_historico(hist: pd.DataFrame | None) -> pd.DataFrame:
        if _vazio(hist):
            return pd.DataFrame()
        hist = hist.copy()
        if "data" in hist.columns:
            hist["data"] = pd.to_datetime(hist["data"], errors="coerce")
        return hist

    def _montar_visao(self, dados: dict) -> pd.DataFrame:
        equip = dados.get("equipamentos", pd.DataFrame())
        prev = dados.get("previsoes", pd.DataFrame())
        ind = dados.get("indicadores", pd.DataFrame())
        alertas = dados.get("alertas", pd.DataFrame())

        tags = set()
        for df in (equip, prev, ind):
            if not _vazio(df) and "equipamento" in df.columns:
                tags.update(df["equipamento"].dropna().tolist())
        visao = pd.DataFrame({"equipamento": sorted(tags)})
        if _vazio(visao):
            return visao

        def juntar(base, outro, colunas):
            if _vazio(outro):
                return base
            colunas = [c for c in colunas if c in outro.columns and c not in base.columns]
            if not colunas:
                return base
            return base.merge(outro[["equipamento"] + colunas].drop_duplicates("equipamento"), on="equipamento", how="left")

        visao = juntar(visao, equip, ["area", "tipo_equipamento", "criticidade"])
        visao = juntar(visao, prev, ["risco_falha", "classificacao_risco", "principais_fatores", "data_referencia"] + SENSORES)
        visao = juntar(visao, ind, [
            "area", "tipo_equipamento", "criticidade", "mtbf_horas", "mttr_horas", "disponibilidade_pct",
            "numero_falhas", "custo_total", "custo_corretiva", "custo_preventiva", "downtime_total_horas",
            "n_corretivas", "n_preventivas", "periodo_monitorado_dias",
        ])
        if not _vazio(alertas):
            al = alertas.sort_values("prioridade", ascending=False).drop_duplicates("equipamento")
            al = al.rename(columns={"nivel": "nivel_alerta"})
            visao = juntar(visao, al, ["prioridade", "nivel_alerta"])

        # completa leituras de sensores com o último registro do histórico
        faltando = [c for c in SENSORES if c not in visao.columns or visao[c].isna().all()]
        if faltando and not _vazio(self.historico) and "data" in self.historico.columns:
            ultimo = self.historico.sort_values("data").groupby("equipamento").tail(1)
            cols = [c for c in faltando if c in ultimo.columns]
            if cols:
                visao = visao.drop(columns=[c for c in cols if c in visao.columns])
                visao = visao.merge(ultimo[["equipamento"] + cols], on="equipamento", how="left")

        if "risco_falha" in visao.columns and "classificacao_risco" not in visao.columns:
            visao["classificacao_risco"] = visao["risco_falha"].apply(classificar_risco)

        # Prioridade de atendimento: a MESMA regra dos alertas
        # (risco + peso da criticidade), calculada para todos os equipamentos.
        if "risco_falha" in visao.columns:
            crit = visao["criticidade"] if "criticidade" in visao.columns else pd.Series([None] * len(visao))
            visao["prioridade"] = [calcular_prioridade(r, c) if pd.notna(r) else None
                                   for r, c in zip(visao["risco_falha"], crit)]

        # Custo total = soma de TODOS os tipos de manutenção do histórico
        piv = self._custos_tipo_equip()
        if not _vazio(piv):
            total = piv.sum(axis=1).rename("custo_total_hist").reset_index()
            visao = visao.merge(total, on="equipamento", how="left")
            if "custo_total" not in visao.columns:
                visao["custo_total"] = visao["custo_total_hist"]
            visao = visao.drop(columns="custo_total_hist")
        return visao

    def _custos_tipo_equip(self) -> pd.DataFrame:
        """Tabela equipamento × tipo de manutenção com o custo de cada um."""
        hist = self.historico
        if _vazio(hist) or not {"tipo_manutencao", "custo_manutencao"} <= set(hist.columns):
            return pd.DataFrame()
        piv = hist.pivot_table(index="equipamento", columns="tipo_manutencao", values="custo_manutencao",
                               aggfunc="sum", fill_value=0.0)
        return piv[self._ordenar_tipos(piv.columns)]

    @staticmethod
    def _ordenar_tipos(tipos) -> list[str]:
        tipos = [t for t in tipos if isinstance(t, str)]
        return sorted(tipos, key=lambda t: (ORDEM_TIPOS_MANUTENCAO.index(t) if t in ORDEM_TIPOS_MANUTENCAO
                                            else len(ORDEM_TIPOS_MANUTENCAO), t))

    # -----------------------------------------------------------------
    # Utilitários
    # -----------------------------------------------------------------
    @property
    def tags(self) -> list[str]:
        return self.visao["equipamento"].tolist() if not _vazio(self.visao) else []

    def valores_unicos(self, coluna: str) -> list[str]:
        if _vazio(self.visao) or coluna not in self.visao.columns:
            return []
        return sorted(self.visao[coluna].dropna().unique().tolist())

    def filtrar(self, filtros: dict | None = None) -> pd.DataFrame:
        """filtros aceitos: area, tipo_equipamento, criticidade,
        classificacao_risco (str ou lista) e equipamentos (lista de tags)."""
        df = self.visao.copy()
        if not filtros or _vazio(df):
            return df
        for coluna in ["area", "tipo_equipamento", "criticidade", "classificacao_risco"]:
            valor = filtros.get(coluna)
            if valor and coluna in df.columns:
                valores = valor if isinstance(valor, (list, tuple, set)) else [valor]
                df = df[df[coluna].isin(valores)]
        if filtros.get("equipamentos"):
            df = df[df["equipamento"].isin(filtros["equipamentos"])]
        return df

    def linha(self, tag: str) -> pd.Series | None:
        df = self.visao[self.visao["equipamento"] == tag] if not _vazio(self.visao) else pd.DataFrame()
        return None if _vazio(df) else df.iloc[0]

    def _historico_filtrado(self, filtros: dict | None, periodo: dict | None) -> pd.DataFrame:
        hist = self.historico
        if _vazio(hist):
            return hist
        tags = self.filtrar(filtros)["equipamento"].tolist() if filtros else None
        if tags is not None:
            hist = hist[hist["equipamento"].isin(tags)]
        if periodo and "data" in hist.columns:
            if periodo.get("inicio"):
                hist = hist[hist["data"] >= pd.Timestamp(periodo["inicio"])]
            if periodo.get("fim"):
                hist = hist[hist["data"] <= pd.Timestamp(periodo["fim"])]
        return hist

    def data_mais_recente(self) -> pd.Timestamp | None:
        if _vazio(self.historico) or "data" not in self.historico.columns:
            return None
        return self.historico["data"].max()

    # -----------------------------------------------------------------
    # Ferramentas
    # -----------------------------------------------------------------
    def status_equipamento(self, tag: str) -> dict | None:
        row = self.linha(tag)
        if row is None:
            return None
        info = {k: (None if pd.isna(v) else v) for k, v in row.to_dict().items()}
        fatores = info.get("principais_fatores") or ""
        info["fatores_lista"] = [f.strip() for f in str(fatores).split(";") if f.strip()]
        if "classificacao_risco" in self.visao.columns and info.get("risco_falha") is not None:
            ranking = self.visao.sort_values("risco_falha", ascending=False)["equipamento"].tolist()
            info["posicao_ranking"] = ranking.index(tag) + 1
            info["total_equipamentos"] = len(ranking)
        return info

    def ranking(self, metrica: str = "risco_falha", ordem: str = "pior", n: int = 5,
                filtros: dict | None = None, periodo: dict | None = None) -> pd.DataFrame:
        """ordem: 'pior' | 'melhor' | 'maior' | 'menor'."""
        meta = METRICAS.get(metrica, METRICAS["risco_falha"])
        if periodo and metrica in ("numero_falhas", "custo_total", "downtime_total_horas"):
            df = self.agregado_historico(filtros, periodo, por="equipamento")
            df = df.merge(self.visao[["equipamento", "area", "classificacao_risco"]], on="equipamento", how="left") \
                if "classificacao_risco" in self.visao.columns else df
        else:
            df = self.filtrar(filtros)
        if _vazio(df) or metrica not in df.columns:
            return pd.DataFrame()
        if ordem in ("maior", "menor"):
            decrescente = ordem == "maior"
        else:
            decrescente = (ordem == "pior") == meta.maior_e_pior
        df = df.dropna(subset=[metrica]).sort_values(metrica, ascending=not decrescente)
        colunas = [c for c in ["equipamento", "area", metrica, "classificacao_risco"] if c in df.columns]
        if metrica != "risco_falha" and "risco_falha" in df.columns:
            colunas.append("risco_falha")
        return df[colunas].head(max(1, int(n))).reset_index(drop=True)

    def comparar(self, tags: list[str], metricas: list[str] | None = None) -> pd.DataFrame:
        metricas = metricas or ["risco_falha", "mtbf_horas", "mttr_horas", "disponibilidade_pct",
                                "numero_falhas", "custo_total", "vibracao", "temperatura"]
        df = self.visao[self.visao["equipamento"].isin(tags)]
        cols = ["equipamento"] + [m for m in metricas if m in df.columns]
        return df[cols].reset_index(drop=True)

    def _horas_monitoradas(self, df: pd.DataFrame, periodo: dict | None) -> float | None:
        """Horas de calendário observadas, somadas entre os equipamentos."""
        if not periodo and "periodo_monitorado_dias" in df.columns and df["periodo_monitorado_dias"].notna().any():
            return float(df["periodo_monitorado_dias"].sum() * 24)
        hist = self._historico_filtrado({"equipamentos": df["equipamento"].tolist()}, periodo)
        if _vazio(hist) or "data" not in hist.columns:
            return None
        spans = hist.groupby("equipamento")["data"].agg(lambda d: max((d.max() - d.min()).days, 1))
        return float(spans.sum() * 24)

    def resumo_kpis(self, filtros: dict | None = None, periodo: dict | None = None) -> dict:
        """KPIs de um conjunto de equipamentos (a planta toda, ou um filtro).

        Valores "da planta" usam totais, não a média dos equipamentos:
          MTTR  = horas paradas ÷ número de falhas
          MTBF  = horas em operação ÷ número de falhas
          disponibilidade = horas em operação ÷ horas monitoradas
        As médias simples por equipamento ficam em *_medio_equip.
        """
        df = self.filtrar(filtros)
        resumo = {"equipamentos": len(df)}
        if _vazio(df):
            return resumo
        for chave, col in [("disponibilidade_media_equip", "disponibilidade_pct"),
                           ("mtbf_medio_equip", "mtbf_horas"), ("mttr_medio_equip", "mttr_horas")]:
            if col in df.columns and df[col].notna().any():
                resumo[chave] = float(df[col].dropna().mean())

        if periodo and not _vazio(self.historico):
            hist = self._historico_filtrado(filtros, periodo)
            falhas = int(hist["falhou"].sum()) if "falhou" in hist.columns else None
            downtime = float(hist["tempo_parada"].sum()) if "tempo_parada" in hist.columns else None
            resumo["custo_total"] = float(hist["custo_manutencao"].sum()) if "custo_manutencao" in hist.columns else None
            resumo["periodo"] = periodo
        else:
            falhas = int(df["numero_falhas"].sum()) if "numero_falhas" in df.columns else None
            downtime = float(df["downtime_total_horas"].sum()) if "downtime_total_horas" in df.columns else None
            if "custo_total" in df.columns:
                resumo["custo_total"] = float(df["custo_total"].sum())
        resumo["falhas"], resumo["downtime"] = falhas, downtime

        horas_total = self._horas_monitoradas(df, periodo)
        if horas_total and downtime is not None:
            operacao = max(horas_total - downtime, 0)
            resumo["horas_monitoradas"] = horas_total
            resumo["disponibilidade_planta"] = operacao / horas_total * 100
            if falhas:
                resumo["mtbf_planta"] = operacao / falhas
        if falhas and downtime is not None:
            resumo["mttr_planta"] = downtime / falhas

        tipos = self.custos_por_tipo(filtros, periodo)
        if not _vazio(tipos):
            resumo["custo_por_tipo"] = dict(zip(tipos["tipo"], tipos["custo"]))
            resumo["ordens_por_tipo"] = dict(zip(tipos["tipo"], tipos["ordens"]))
            resumo["ordens_total"] = int(tipos["ordens"].sum())
            corr = tipos[tipos["tipo"] == "Corretiva"]
            if len(corr):
                resumo["pct_corretiva_ordens"] = float(corr["pct_ordens"].iloc[0])
                resumo["pct_corretiva_custo"] = float(corr["pct_custo"].iloc[0])
            for t, chave in [("Corretiva", "custo_corretiva"), ("Preventiva", "custo_preventiva")]:
                if t in resumo["custo_por_tipo"]:
                    resumo[chave] = float(resumo["custo_por_tipo"][t])

        if "classificacao_risco" in df.columns:
            resumo["por_status"] = df["classificacao_risco"].value_counts().to_dict()
        if "risco_falha" in df.columns:
            resumo["risco_medio"] = df["risco_falha"].mean()
        return resumo

    # -----------------------------------------------------------------
    # Custos por tipo de manutenção
    # -----------------------------------------------------------------
    @property
    def tipos_manutencao(self) -> list[str]:
        if not _vazio(self.historico) and "tipo_manutencao" in self.historico.columns:
            return self._ordenar_tipos(self.historico["tipo_manutencao"].dropna().unique())
        return [t for t in ORDEM_TIPOS_MANUTENCAO if f"custo_{t.lower()}" in self.visao.columns]

    def custos_por_tipo(self, filtros: dict | None = None, periodo: dict | None = None) -> pd.DataFrame:
        """Custo e número de ordens por tipo de manutenção. Os percentuais
        somam 100% porque a base inclui TODOS os tipos."""
        hist = self._historico_filtrado(filtros, periodo)
        if not _vazio(hist) and {"tipo_manutencao", "custo_manutencao"} <= set(hist.columns):
            df = hist.groupby("tipo_manutencao").agg(custo=("custo_manutencao", "sum"),
                                                     ordens=("custo_manutencao", "size")).reset_index()
            df = df.rename(columns={"tipo_manutencao": "tipo"})
        else:  # sem histórico: usa os indicadores (só corretiva/preventiva + o restante)
            vis = self.filtrar(filtros)
            if _vazio(vis) or "custo_total" not in vis.columns:
                return pd.DataFrame(columns=["tipo", "custo", "ordens", "pct_custo", "pct_ordens"])
            linhas = []
            for t in ORDEM_TIPOS_MANUTENCAO:
                c, n = f"custo_{t.lower()}", f"n_{t.lower()}s"
                if c in vis.columns:
                    linhas.append({"tipo": t, "custo": vis[c].sum(), "ordens": vis[n].sum() if n in vis.columns else 0})
            outros = vis["custo_total"].sum() - sum(x["custo"] for x in linhas)
            if outros > 0.5:
                linhas.append({"tipo": "Outros", "custo": outros, "ordens": 0})
            df = pd.DataFrame(linhas)
        if _vazio(df):
            return pd.DataFrame(columns=["tipo", "custo", "ordens", "pct_custo", "pct_ordens"])
        df["pct_custo"] = df["custo"] / df["custo"].sum() * 100 if df["custo"].sum() else 0.0
        df["pct_ordens"] = df["ordens"] / df["ordens"].sum() * 100 if df["ordens"].sum() else 0.0
        ordem = self._ordenar_tipos(df["tipo"])
        return df.set_index("tipo").loc[ordem].reset_index()

    def custos_por_equipamento(self, filtros: dict | None = None) -> pd.DataFrame:
        """Custo de cada equipamento separado por tipo (colunas = tipos) e
        o total, que é igual ao custo total mostrado na ficha."""
        piv = self._custos_tipo_equip()
        tags = self.filtrar(filtros)["equipamento"].tolist()
        if _vazio(piv):
            vis = self.filtrar(filtros)
            cols = [c for c in ("custo_preventiva", "custo_corretiva") if c in vis.columns]
            if not cols:
                return pd.DataFrame()
            piv = vis.set_index("equipamento")[cols].rename(columns=lambda c: c.replace("custo_", "").capitalize())
            if "custo_total" in vis.columns:
                piv["Outros"] = (vis.set_index("equipamento")["custo_total"] - piv.sum(axis=1)).clip(lower=0)
        piv = piv[piv.index.isin(tags)].copy()
        piv.columns.name = None
        piv["total"] = piv.sum(axis=1)
        return piv.sort_values("total", ascending=False).reset_index()

    def agrupar(self, dimensao: str = "area", metrica: str = "risco_falha",
                periodo: dict | None = None) -> pd.DataFrame:
        if dimensao not in self.visao.columns:
            return pd.DataFrame()
        if periodo and metrica in ("numero_falhas", "custo_total", "downtime_total_horas"):
            return self.agregado_historico(None, periodo, por=dimensao)[[dimensao, metrica]] \
                .sort_values(metrica, ascending=False).reset_index(drop=True)
        if metrica not in self.visao.columns:
            return pd.DataFrame()
        soma = metrica in ("numero_falhas", "custo_total", "custo_corretiva", "custo_preventiva", "downtime_total_horas")
        g = self.visao.groupby(dimensao)[metrica]
        df = (g.sum() if soma else g.mean()).reset_index()
        df["equipamentos"] = self.visao.groupby(dimensao)["equipamento"].count().values
        return df.sort_values(metrica, ascending=False).reset_index(drop=True)

    def agregado_historico(self, filtros: dict | None, periodo: dict | None, por: str = "equipamento") -> pd.DataFrame:
        hist = self._historico_filtrado(filtros, periodo)
        if _vazio(hist):
            return pd.DataFrame(columns=[por, "numero_falhas", "custo_total", "downtime_total_horas"])
        if por != "equipamento" and por not in hist.columns:
            hist = hist.merge(self.visao[["equipamento", por]], on="equipamento", how="left")
        agg = {}
        if "falhou" in hist.columns:
            agg["numero_falhas"] = ("falhou", "sum")
        if "custo_manutencao" in hist.columns:
            agg["custo_total"] = ("custo_manutencao", "sum")
        if "tempo_parada" in hist.columns:
            agg["downtime_total_horas"] = ("tempo_parada", "sum")
        return hist.groupby(por).agg(**agg).reset_index()

    def agendamento(self, tag: str, hoje: datetime | None = None) -> dict | None:
        row = self.linha(tag)
        if row is None or "classificacao_risco" not in row or pd.isna(row["classificacao_risco"]):
            return None
        hoje = hoje or datetime.now()
        classe = row["classificacao_risco"]
        dias = JANELA_AGENDAMENTO_DIAS.get(classe, 30)
        return {
            "equipamento": tag,
            "risco_falha": row.get("risco_falha"),
            "classificacao_risco": classe,
            "dias": dias,
            "data_limite": (hoje + timedelta(days=dias)).strftime("%d/%m/%Y"),
            "imediato": classe == "Crítico",
        }

    def priorizar(self, filtros: dict | None = None, status: list[str] | None = None,
                  hoje: datetime | None = None) -> pd.DataFrame:
        """ORDEM ÚNICA de atendimento, usada em todo o sistema (Visão geral,
        Plano de manutenção, barra lateral e Assistente).

        prioridade = risco + peso da criticidade (Alta +30, Média +15,
        Baixa +5) — a mesma regra dos alertas. Empate: maior risco primeiro.
        """
        df = self.filtrar(filtros)
        if _vazio(df) or "prioridade" not in df.columns:
            return pd.DataFrame(columns=list(df.columns) + ["dias", "data_limite", "prazo"])
        if status:
            df = df[df["classificacao_risco"].isin(status)]
        df = df.sort_values(["prioridade", "risco_falha"], ascending=False).reset_index(drop=True)
        hoje = hoje or datetime.now()
        dias = df["classificacao_risco"].map(JANELA_AGENDAMENTO_DIAS).fillna(30).astype(int)
        df["dias"] = dias
        df["data_limite"] = [pd.Timestamp(hoje.date()) + pd.Timedelta(days=int(d)) for d in dias]
        df["prazo"] = ["Imediato" if c == "Crítico" else f"até {d:%d/%m/%Y}"
                       for c, d in zip(df["classificacao_risco"], df["data_limite"])]
        return df

    def plano_agendamento(self, filtros: dict | None = None, hoje: datetime | None = None) -> pd.DataFrame:
        df = self.priorizar(filtros, hoje=hoje)
        cols = ["equipamento", "risco_falha", "classificacao_risco", "prioridade", "dias", "data_limite", "prazo"]
        return df[[c for c in cols if c in df.columns]].reset_index(drop=True) if len(df) else pd.DataFrame()

    def falhas_por_componente(self, tag: str | None = None, filtros: dict | None = None,
                              periodo: dict | None = None) -> pd.DataFrame:
        filtros = dict(filtros or {})
        if tag:
            filtros["equipamentos"] = [tag]
        hist = self._historico_filtrado(filtros or None, periodo)
        if _vazio(hist) or "componente" not in hist.columns or "falhou" not in hist.columns:
            return pd.DataFrame()
        falhas = hist[hist["falhou"] == 1]
        if _vazio(falhas):
            return pd.DataFrame(columns=["componente", "falhas"])
        agg = {"falhas": ("falhou", "count")}
        if "custo_manutencao" in falhas.columns:
            agg["custo"] = ("custo_manutencao", "sum")
        df = falhas.groupby("componente").agg(**agg).reset_index().sort_values("falhas", ascending=False)
        return df.reset_index(drop=True)

    def tendencia(self, tag: str | None, variavel: str = "vibracao", freq: str = "M",
                  filtros: dict | None = None) -> pd.DataFrame:
        filtros = dict(filtros or {})
        if tag:
            filtros["equipamentos"] = [tag]
        hist = self._historico_filtrado(filtros or None, None)
        if _vazio(hist) or "data" not in hist.columns:
            return pd.DataFrame()
        mapa = {"numero_falhas": ("falhou", "sum"), "custo_total": ("custo_manutencao", "sum"),
                "downtime_total_horas": ("tempo_parada", "sum")}
        coluna, func = mapa.get(variavel, (variavel, "mean"))
        if coluna not in hist.columns:
            return pd.DataFrame()
        regra = {"M": "MS", "Q": "QS", "A": "YS", "W": "W"}.get(freq, "MS")
        serie = hist.set_index("data")[coluna].resample(regra).agg(func).reset_index()
        serie.columns = ["periodo", variavel]
        return serie.dropna()

    def falhas_recentes(self, tag: str, n: int = 5) -> pd.DataFrame:
        hist = self.historico
        if _vazio(hist) or "falhou" not in hist.columns:
            return pd.DataFrame()
        df = hist[(hist["equipamento"] == tag) & (hist["falhou"] == 1)]
        if "data" in df.columns:
            df = df.sort_values("data", ascending=False)
        cols = [c for c in ["data", "componente", "tempo_parada", "custo_manutencao"] if c in df.columns]
        return df[cols].head(n).reset_index(drop=True)

    def recomendacoes(self, tag: str) -> list[str]:
        info = self.status_equipamento(tag)
        if not info:
            return []
        acoes = []
        ag = self.agendamento(tag)
        if ag:
            if ag["imediato"]:
                acoes.append("Programar intervenção IMEDIATA e avaliar parar o equipamento de forma controlada.")
            elif ag["classificacao_risco"] in ("Alto risco", "Atenção"):
                acoes.append(f"Agendar manutenção preditiva em até {ag['dias']} dias (até {ag['data_limite']}).")
        for fator in info["fatores_lista"]:
            acao = ACOES_POR_FATOR.get(fator)
            if acao and acao not in acoes:
                acoes.append(acao)
        comp = self.falhas_por_componente(tag)
        if not _vazio(comp):
            top = comp.iloc[0]
            acoes.append(
                f"Deixar em estoque peças de **{top['componente']}**, o componente que mais falhou neste equipamento "
                f"({int(top['falhas'])} falhas no histórico)."
            )
        if info.get("disponibilidade_pct") is not None and info["disponibilidade_pct"] < 97:
            acoes.append("A disponibilidade está abaixo de 97%: revisar o plano preventivo e o tempo de reparo (MTTR).")
        return acoes

    def contar(self, filtros: dict | None = None) -> int:
        return len(self.filtrar(filtros))

    def criticos(self) -> pd.DataFrame:
        """Equipamentos em Crítico ou Alto risco, na ordem única de prioridade."""
        if "classificacao_risco" not in self.visao.columns:
            return pd.DataFrame()
        return self.priorizar(status=["Crítico", "Alto risco"])
