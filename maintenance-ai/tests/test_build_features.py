import pandas as pd

from config.settings import MODEL_FEATURES
from src.features.build_features import LEAKAGE_COLUMNS, build_features


def test_build_features_creates_expected_columns(sample_processed_df):
    df_feat = build_features(sample_processed_df)
    for col in MODEL_FEATURES:
        assert col in df_feat.columns, f"Feature esperada '{col}' não foi criada."


def test_build_features_does_not_reduce_row_count(sample_processed_df):
    df_feat = build_features(sample_processed_df)
    assert len(df_feat) == len(sample_processed_df)


def test_leakage_columns_not_in_model_features():
    """Garante que nenhuma coluna de leakage documentada acabou entrando
    na lista de features usada para treinar o modelo."""
    for col in LEAKAGE_COLUMNS:
        assert col not in MODEL_FEATURES


def test_features_nao_usam_dados_futuros(sample_processed_df):
    """Mudar as leituras FUTURAS não pode alterar as features do passado."""
    base = build_features(sample_processed_df)
    alterado = sample_processed_df.copy()
    ultima = pd.to_datetime(alterado["data"]) == pd.to_datetime(alterado["data"]).max()
    alterado.loc[ultima, ["temperatura", "vibracao", "horas_operacao"]] *= 10
    novo = build_features(alterado)
    passado = base["data"] < base["data"].max()
    for col in MODEL_FEATURES:
        pd.testing.assert_series_equal(base.loc[passado, col], novo.loc[passado, col])


def test_uso_acumulado_normalizado_between_0_and_1(sample_processed_df):
    df_feat = build_features(sample_processed_df)
    assert df_feat["uso_acumulado_normalizado"].between(0, 1).all()
