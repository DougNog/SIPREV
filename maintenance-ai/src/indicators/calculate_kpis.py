"""
src/indicators/calculate_kpis.py
===================================
Calcula indicadores de manutenção (KPIs) por equipamento a partir dos
dados tratados.

MTBF (Mean Time Between Failures) e MTTR (Mean Time To Repair) são
calculados em HORAS.

Entrada:  data/processed/manutencao_processada.csv
Saída:    data/processed/indicadores_equipamentos.csv
"""

import numpy as np
import pandas as pd

from config.settings import INDICATORS_FILE, PROCESSED_DATA_FILE
from src.utils.logger import get_logger

logger = get_logger(__name__)


def calculate_kpis(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["data"] = pd.to_datetime(df["data"])
    df = df.sort_values(["equipamento", "data"])

    resultados = []

    for equipamento, grupo in df.groupby("equipamento"):
        grupo = grupo.sort_values("data")
        n_registros = len(grupo)
        falhas = grupo[grupo["falhou"] == 1]
        n_falhas = len(falhas)

        periodo_dias = max((grupo["data"].max() - grupo["data"].min()).days, 1)
        periodo_horas = periodo_dias * 24

        # MTBF: tempo médio entre falhas consecutivas (em horas)
        if n_falhas >= 2:
            datas_falha = falhas["data"].sort_values()
            intervalos_dias = datas_falha.diff().dropna().dt.days
            mtbf_horas = float(intervalos_dias.mean() * 24) if len(intervalos_dias) > 0 else np.nan
        elif n_falhas == 1:
            # apenas 1 falha: usamos o período total monitorado como referência
            mtbf_horas = float(periodo_horas)
        else:
            mtbf_horas = np.nan  # sem falhas -> MTBF não calculável

        # MTTR: tempo médio de reparo (em horas) — usa tempo_parada nas falhas
        mttr_horas = float(falhas["tempo_parada"].mean()) if n_falhas > 0 else np.nan

        downtime_total_horas = float(falhas["tempo_parada"].sum())

        # Disponibilidade = (tempo total - downtime) / tempo total
        disponibilidade = (
            max(periodo_horas - downtime_total_horas, 0) / periodo_horas
            if periodo_horas > 0 else np.nan
        )

        n_corretivas = int((grupo["tipo_manutencao"] == "Corretiva").sum())
        n_preventivas = int((grupo["tipo_manutencao"] == "Preventiva").sum())

        custo_total = float(grupo["custo_manutencao"].sum())
        custo_corretiva = float(grupo.loc[grupo["tipo_manutencao"] == "Corretiva", "custo_manutencao"].sum())
        custo_preventiva = float(grupo.loc[grupo["tipo_manutencao"] == "Preventiva", "custo_manutencao"].sum())

        resultados.append({
            "equipamento": equipamento,
            "area": grupo["area"].iloc[0],
            "tipo_equipamento": grupo["tipo_equipamento"].iloc[0],
            "criticidade": grupo["criticidade"].iloc[0],
            "registros_totais": n_registros,
            "numero_falhas": n_falhas,
            "mtbf_horas": round(mtbf_horas, 1) if pd.notna(mtbf_horas) else None,
            "mttr_horas": round(mttr_horas, 1) if pd.notna(mttr_horas) else None,
            "disponibilidade_pct": round(disponibilidade * 100, 2) if pd.notna(disponibilidade) else None,
            "downtime_total_horas": round(downtime_total_horas, 1),
            "n_corretivas": n_corretivas,
            "n_preventivas": n_preventivas,
            "custo_total": round(custo_total, 2),
            "custo_corretiva": round(custo_corretiva, 2),
            "custo_preventiva": round(custo_preventiva, 2),
            "periodo_monitorado_dias": periodo_dias,
        })

    return pd.DataFrame(resultados).sort_values("numero_falhas", ascending=False).reset_index(drop=True)


def main() -> None:
    if not PROCESSED_DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dados processados não encontrados em {PROCESSED_DATA_FILE}. "
            "Rode primeiro: python -m src.preprocessing.clean_data"
        )
    df = pd.read_csv(PROCESSED_DATA_FILE)
    logger.info(f"Calculando indicadores para {df['equipamento'].nunique()} equipamentos...")

    df_kpis = calculate_kpis(df)

    df_kpis.to_csv(INDICATORS_FILE, index=False, encoding="utf-8")
    logger.info(f"Indicadores calculados para {len(df_kpis)} equipamentos.")
    logger.info(f"Custo total de manutenção (todos os equipamentos): R$ {df_kpis['custo_total'].sum():,.2f}")
    logger.info(f"Downtime total: {df_kpis['downtime_total_horas'].sum():,.1f} horas")
    logger.info(f"Arquivo salvo em: {INDICATORS_FILE}")


if __name__ == "__main__":
    main()
