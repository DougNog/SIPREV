"""
src/preprocessing/clean_data.py
==================================
Pipeline de tratamento e verificação de qualidade dos dados brutos de
manutenção. Nunca corrige nada "silenciosamente": toda alteração é
contada e reportada no terminal e no log.

Entrada:  data/raw/manutencao.csv
Saída:    data/processed/manutencao_processada.csv
"""

import pandas as pd

from config.settings import PROCESSED_DATA_DIR, PROCESSED_DATA_FILE, RAW_DATA_FILE
from src.utils.logger import get_logger

logger = get_logger(__name__)

EXPECTED_COLUMNS = [
    "equipamento", "data", "area", "tipo_equipamento", "criticidade",
    "temperatura", "vibracao", "corrente", "pressao", "horas_operacao",
    "dias_desde_ultima_manutencao", "numero_falhas_anteriores",
    "tipo_manutencao", "componente", "tempo_parada", "custo_manutencao",
    "falhou",
]

# Colunas onde nulo é ESPERADO por regra de negócio (ex.: só há um
# componente registrado quando ocorreu falha) — não conta como problema.
COLUMNS_WHERE_NULL_IS_EXPECTED = {"componente"}

NUMERIC_COLUMNS = [
    "temperatura", "vibracao", "corrente", "pressao", "horas_operacao",
    "dias_desde_ultima_manutencao", "numero_falhas_anteriores",
    "tempo_parada", "custo_manutencao", "falhou",
]


def load_raw_data() -> pd.DataFrame:
    if not RAW_DATA_FILE.exists():
        raise FileNotFoundError(
            f"Base bruta não encontrada em {RAW_DATA_FILE}. "
            "Rode primeiro: python -m src.data.generate_synthetic_data "
            "(ou coloque sua base real nesse caminho, com as mesmas colunas)."
        )
    return pd.read_csv(RAW_DATA_FILE)


def check_schema(df: pd.DataFrame) -> list[str]:
    """Retorna a lista de colunas esperadas que estão faltando."""
    missing = [c for c in EXPECTED_COLUMNS if c not in df.columns]
    return missing


def clean_dataset(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Aplica o pipeline de limpeza e retorna (df_limpo, relatorio)."""
    report = {}
    n_inicial = len(df)
    report["registros_iniciais"] = n_inicial

    # 1. Schema
    missing_cols = check_schema(df)
    report["colunas_faltando"] = missing_cols
    if missing_cols:
        raise ValueError(f"Colunas obrigatórias ausentes no dataset: {missing_cols}")

    # 2. Duplicados (mesma linha completa)
    n_dup = int(df.duplicated().sum())
    report["duplicados_encontrados"] = n_dup
    df = df.drop_duplicates().reset_index(drop=True)
    report["duplicados_removidos"] = n_dup

    # 3. Valores nulos — reportar por coluna, distinguindo esperado de inesperado
    nulls_por_coluna = df.isnull().sum()
    nulls_inesperados = {
        col: int(qtd)
        for col, qtd in nulls_por_coluna.items()
        if qtd > 0 and col not in COLUMNS_WHERE_NULL_IS_EXPECTED
    }
    nulls_esperados = {
        col: int(qtd)
        for col, qtd in nulls_por_coluna.items()
        if qtd > 0 and col in COLUMNS_WHERE_NULL_IS_EXPECTED
    }
    report["nulos_inesperados"] = nulls_inesperados
    report["nulos_esperados_por_regra_de_negocio"] = nulls_esperados

    # Linhas com nulo em coluna crítica (não esperada) são removidas —
    # e a remoção é contada, nunca silenciosa.
    colunas_criticas_com_nulo = list(nulls_inesperados.keys())
    n_antes_dropna = len(df)
    if colunas_criticas_com_nulo:
        df = df.dropna(subset=colunas_criticas_com_nulo).reset_index(drop=True)
    report["linhas_removidas_por_nulo_critico"] = n_antes_dropna - len(df)

    # 4. Tipos de dados
    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # após a coerção, pode ter surgido novo nulo (valor não numérico) —
    # tratar e reportar
    n_antes_coercao = len(df)
    linhas_com_erro_tipo = df[NUMERIC_COLUMNS].isnull().any(axis=1).sum()
    if linhas_com_erro_tipo > 0:
        df = df.dropna(subset=NUMERIC_COLUMNS).reset_index(drop=True)
    report["linhas_removidas_por_tipo_invalido"] = int(linhas_com_erro_tipo)
    report["registros_apos_conversao_tipos"] = len(df)

    # 5. Datas
    df["data"] = pd.to_datetime(df["data"], errors="coerce")
    n_datas_invalidas = int(df["data"].isnull().sum())
    if n_datas_invalidas > 0:
        df = df.dropna(subset=["data"]).reset_index(drop=True)
    report["linhas_removidas_por_data_invalida"] = n_datas_invalidas

    # 6. Valores inconsistentes (fisicamente impossíveis)
    inconsistencias = {}
    condicoes_invalidas = (
        (df["temperatura"] < -50) | (df["temperatura"] > 300)
        | (df["vibracao"] < 0)
        | (df["corrente"] < 0)
        | (df["pressao"] < 0)
        | (df["horas_operacao"] < 0)
        | (df["dias_desde_ultima_manutencao"] < 0)
        | (df["numero_falhas_anteriores"] < 0)
        | (df["custo_manutencao"] < 0)
        | (~df["falhou"].isin([0, 1]))
    )
    n_inconsistentes = int(condicoes_invalidas.sum())
    inconsistencias["registros_com_valores_impossiveis"] = n_inconsistentes
    if n_inconsistentes > 0:
        df = df.loc[~condicoes_invalidas].reset_index(drop=True)
    report["inconsistencias"] = inconsistencias

    # 7. falhou deve ser inteiro 0/1
    df["falhou"] = df["falhou"].astype(int)

    report["registros_finais"] = len(df)
    report["registros_removidos_total"] = n_inicial - len(df)
    report["taxa_falha_final"] = float(df["falhou"].mean())

    return df, report


def print_report(report: dict) -> None:
    logger.info("===== RELATÓRIO DE QUALIDADE DOS DADOS =====")
    logger.info(f"Registros iniciais: {report['registros_iniciais']}")
    logger.info(f"Duplicados encontrados e removidos: {report['duplicados_removidos']}")
    logger.info(f"Nulos inesperados por coluna: {report['nulos_inesperados']}")
    logger.info(f"Nulos esperados por regra de negócio (ex.: componente): {report['nulos_esperados_por_regra_de_negocio']}")
    logger.info(f"Linhas removidas por nulo crítico: {report['linhas_removidas_por_nulo_critico']}")
    logger.info(f"Linhas removidas por tipo inválido: {report['linhas_removidas_por_tipo_invalido']}")
    logger.info(f"Linhas removidas por data inválida: {report['linhas_removidas_por_data_invalida']}")
    logger.info(f"Registros com valores fisicamente impossíveis (removidos): {report['inconsistencias']['registros_com_valores_impossiveis']}")
    logger.info(f"Registros finais: {report['registros_finais']}")
    logger.info(f"Total removido: {report['registros_removidos_total']}")
    logger.info(f"Taxa de falha final: {report['taxa_falha_final']:.2%}")
    logger.info("=============================================")


def main() -> None:
    logger.info("Carregando dados brutos...")
    df_raw = load_raw_data()

    df_clean, report = clean_dataset(df_raw)
    print_report(report)

    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    df_clean.to_csv(PROCESSED_DATA_FILE, index=False, encoding="utf-8")
    logger.info(f"Arquivo tratado salvo em: {PROCESSED_DATA_FILE}")


if __name__ == "__main__":
    main()
