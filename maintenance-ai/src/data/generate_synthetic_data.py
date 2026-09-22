"""
src/data/generate_synthetic_data.py
=====================================
Gera uma base sintética de manutenção industrial para desenvolvimento e
testes do pipeline de Machine Learning, já que ainda não existe uma base
real disponível.

Os dados NÃO são independentes/aleatórios: existe uma relação plausível
(com ruído) entre variáveis de condição (vibração, temperatura, horas de
operação, tempo desde a última manutenção, histórico de falhas) e a
ocorrência de falha — para que um modelo de ML tenha algum padrão real
para aprender.

Saída: data/raw/manutencao.csv
"""

from datetime import datetime, timedelta

import numpy as np
import pandas as pd

from config.settings import (
    AREAS,
    COMPONENTS,
    CRITICALITY_LEVELS,
    EQUIPMENT_TAGS,
    EQUIPMENT_TYPE_MAP,
    FAILURE_RATE_TARGET_MAX,
    FAILURE_RATE_TARGET_MIN,
    N_SYNTHETIC_RECORDS,
    RANDOM_STATE,
    RAW_DATA_DIR,
    RAW_DATA_FILE,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Parâmetros da função logística que controla a probabilidade de falha,
# calibrados empiricamente para que a taxa final fique entre 5% e 15%.
# combined_risk vai de 0 (equipamento saudável) a 1 (extremamente degradado).
LOGIT_INTERCEPT = -5.15  # combined_risk = 0  -> ~0.6% de chance de falha
LOGIT_SLOPE = 5.2        # combined_risk = 1  -> ~39% de chance de falha
LOGIT_NOISE_STD = 0.5

# Faixas "normais" de operação por tipo de equipamento (média, desvio)
SENSOR_BASELINES = {
    "Bomba":       {"temperatura": (55, 6), "vibracao": (2.5, 0.6), "corrente": (12, 2), "pressao": (4.5, 0.8)},
    "Motor":       {"temperatura": (65, 7), "vibracao": (2.0, 0.5), "corrente": (18, 3), "pressao": (0.0, 0.01)},
    "Compressor":  {"temperatura": (70, 8), "vibracao": (3.2, 0.7), "corrente": (25, 4), "pressao": (7.0, 1.0)},
    "Agitador":    {"temperatura": (48, 5), "vibracao": (2.8, 0.6), "corrente": (10, 2), "pressao": (0.0, 0.01)},
    "Ventilador":  {"temperatura": (42, 5), "vibracao": (1.8, 0.5), "corrente": (8, 1.5), "pressao": (1.2, 0.3)},
}

CUSTO_BASE_POR_TIPO = {
    "Bomba": 800, "Motor": 1200, "Compressor": 2200, "Agitador": 700, "Ventilador": 500,
}


def _equipment_type(tag: str) -> str:
    prefix = tag.split("-")[0]
    return EQUIPMENT_TYPE_MAP[prefix]


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def _standardize(x: np.ndarray) -> np.ndarray:
    std = x.std()
    if std < 1e-9:
        return np.zeros_like(x)
    return (x - x.mean()) / std


def generate_equipment_metadata(rng: np.random.Generator) -> pd.DataFrame:
    """Define atributos fixos de cada equipamento (área, criticidade, propensão)."""
    rows = []
    for tag in EQUIPMENT_TAGS:
        rows.append({
            "equipamento": tag,
            "tipo_equipamento": _equipment_type(tag),
            "area": rng.choice(AREAS),
            "criticidade": rng.choice(CRITICALITY_LEVELS, p=[0.3, 0.45, 0.25]),
            # propensão individual do equipamento a falhar (variação natural
            # entre unidades do mesmo tipo, ex.: desgaste de fabricação)
            "propensao_individual": rng.normal(0, 0.4),
        })
    return pd.DataFrame(rows)


def generate_synthetic_dataset(
    n_records: int = N_SYNTHETIC_RECORDS,
    random_state: int = RANDOM_STATE,
) -> pd.DataFrame:
    """Gera o dataset sintético completo, equipamento por equipamento,
    respeitando a ordem cronológica (necessário para calcular corretamente
    numero_falhas_anteriores e dias_desde_ultima_manutencao sem leakage).
    """
    rng = np.random.default_rng(random_state)

    equip_meta = generate_equipment_metadata(rng)

    # distribui os registros entre os equipamentos de forma não uniforme
    # (alguns equipamentos são inspecionados/mantidos com mais frequência)
    weights = rng.dirichlet(np.ones(len(EQUIPMENT_TAGS)) * 4)
    counts = (weights * n_records).astype(int)
    # ajusta arredondamento para bater exatamente n_records
    counts[-1] += n_records - counts.sum()

    start_date = datetime(2023, 1, 1)
    end_date = datetime(2025, 12, 31)
    total_days = (end_date - start_date).days

    all_rows = []

    for i, tag in enumerate(EQUIPMENT_TAGS):
        meta = equip_meta.loc[equip_meta["equipamento"] == tag].iloc[0]
        tipo = meta["tipo_equipamento"]
        area = meta["area"]
        criticidade = meta["criticidade"]
        propensao = meta["propensao_individual"]
        baseline = SENSOR_BASELINES[tipo]

        n = max(counts[i], 5)

        # datas ordenadas cronologicamente para este equipamento
        offsets = np.sort(rng.integers(0, total_days, size=n))
        dates = [start_date + timedelta(days=int(o)) for o in offsets]

        horas_operacao = 0.0
        falhas_anteriores = 0
        dias_desde_manutencao_prev_date = dates[0] - timedelta(days=int(rng.integers(5, 120)))

        for j in range(n):
            data_registro = dates[j]

            # horas de operação acumuladas desde o último registro
            incremento_horas = rng.uniform(20, 260)
            horas_operacao += incremento_horas

            dias_desde_ultima_manutencao = max(
                (data_registro - dias_desde_manutencao_prev_date).days, 0
            )

            # --- leituras de sensores, com drift proporcional ao risco ---
            temp_mean, temp_std = baseline["temperatura"]
            vib_mean, vib_std = baseline["vibracao"]
            cor_mean, cor_std = baseline["corrente"]
            pre_mean, pre_std = baseline["pressao"]

            # fator de degradação: cresce com horas de operação e tempo sem manutenção
            degradacao = (
                0.015 * min(dias_desde_ultima_manutencao, 400)
                + 0.01 * min(horas_operacao / 100, 300)
                + 3.0 * falhas_anteriores
            )
            ruido_degradacao = rng.normal(0, 3)
            degradacao_efetiva = max(degradacao + ruido_degradacao, 0)

            temperatura = rng.normal(temp_mean, temp_std) + 0.06 * degradacao_efetiva
            vibracao = max(rng.normal(vib_mean, vib_std) + 0.02 * degradacao_efetiva, 0.1)
            corrente = max(rng.normal(cor_mean, cor_std) + 0.015 * degradacao_efetiva, 0.5)
            pressao = max(rng.normal(pre_mean, pre_std) + 0.01 * degradacao_efetiva, 0.0)

            # --- probabilidade de falha (relação plausível + ruído) ---
            # cada componente é normalizado para o intervalo [0, 1]: só a
            # PARTE ALTA de cada variável (acima da média) empurra o risco.
            vib_risk = np.clip((vibracao - vib_mean) / (vib_std * 4.0), 0, 1)
            temp_risk = np.clip((temperatura - temp_mean) / (temp_std * 4.0), 0, 1)
            hours_risk = np.clip(horas_operacao / 9000, 0, 1)
            days_risk = np.clip(dias_desde_ultima_manutencao / 300, 0, 1)
            history_risk = np.clip(falhas_anteriores / 4, 0, 1)

            combined_risk = (
                0.28 * vib_risk
                + 0.26 * temp_risk
                + 0.16 * hours_risk
                + 0.16 * days_risk
                + 0.14 * history_risk
            )
            # pequena propensão individual do equipamento (variação de fabricação)
            combined_risk = np.clip(combined_risk + 0.05 * propensao, 0, 1)

            logit = LOGIT_INTERCEPT + LOGIT_SLOPE * combined_risk + rng.normal(0, LOGIT_NOISE_STD)
            prob_falha = _sigmoid(np.array([logit]))[0]
            falhou = int(rng.random() < prob_falha)

            # --- consequências (NÃO usadas como feature de previsão) ---
            if falhou:
                tipo_manutencao = "Corretiva"
                componente = rng.choice(COMPONENTS)
                criticidade_fator = {"Baixa": 1.0, "Média": 1.6, "Alta": 2.4}[criticidade]
                tempo_parada = round(float(rng.lognormal(mean=1.4, sigma=0.6) * criticidade_fator), 1)
                custo_manutencao = round(
                    CUSTO_BASE_POR_TIPO[tipo] * rng.uniform(1.8, 4.0) + tempo_parada * 150, 2
                )
                dias_desde_manutencao_prev_date = data_registro
                falhas_anteriores += 1
            else:
                # a maioria dos registros sem falha são preventivas; uma
                # pequena parte são apenas leituras/inspeções de rotina
                tipo_manutencao = rng.choice(["Preventiva", "Inspeção de Rotina"], p=[0.55, 0.45])
                componente = np.nan
                tempo_parada = 0.0
                custo_manutencao = round(CUSTO_BASE_POR_TIPO[tipo] * rng.uniform(0.15, 0.5), 2)
                if tipo_manutencao == "Preventiva":
                    dias_desde_manutencao_prev_date = data_registro

            all_rows.append({
                "equipamento": tag,
                "data": data_registro.strftime("%Y-%m-%d"),
                "area": area,
                "tipo_equipamento": tipo,
                "criticidade": criticidade,
                "temperatura": round(float(temperatura), 2),
                "vibracao": round(float(vibracao), 3),
                "corrente": round(float(corrente), 2),
                "pressao": round(float(pressao), 2),
                "horas_operacao": round(float(horas_operacao), 1),
                "dias_desde_ultima_manutencao": int(dias_desde_ultima_manutencao),
                "numero_falhas_anteriores": int(falhas_anteriores - falhou),  # antes deste registro
                "tipo_manutencao": tipo_manutencao,
                "componente": componente,
                "tempo_parada": tempo_parada,
                "custo_manutencao": custo_manutencao,
                "falhou": falhou,
            })

    df = pd.DataFrame(all_rows)
    df = df.sort_values(["equipamento", "data"]).reset_index(drop=True)
    return df


def _standardize_scalar(value: float, mean: float, std: float) -> float:
    if std < 1e-9:
        return 0.0
    return (value - mean) / std


def main() -> None:
    logger.info("Iniciando geração da base sintética de manutenção...")
    df = generate_synthetic_dataset()

    failure_rate = df["falhou"].mean()
    logger.info(f"Registros gerados: {len(df)}")
    logger.info(f"Equipamentos: {df['equipamento'].nunique()}")
    logger.info(f"Taxa de falha observada: {failure_rate:.2%}")

    if not (FAILURE_RATE_TARGET_MIN <= failure_rate <= FAILURE_RATE_TARGET_MAX):
        logger.warning(
            f"Taxa de falha ({failure_rate:.2%}) fora do intervalo alvo "
            f"({FAILURE_RATE_TARGET_MIN:.0%}-{FAILURE_RATE_TARGET_MAX:.0%}). "
            "Considere ajustar BASE_FAILURE_LOGIT em generate_synthetic_data.py."
        )
    else:
        logger.info("Taxa de falha dentro do intervalo alvo (5%-15%). OK.")

    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(RAW_DATA_FILE, index=False, encoding="utf-8")
    logger.info(f"Arquivo salvo em: {RAW_DATA_FILE}")


if __name__ == "__main__":
    main()
