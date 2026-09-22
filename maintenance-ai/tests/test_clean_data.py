import pandas as pd
import pytest

from src.preprocessing.clean_data import check_schema, clean_dataset


def test_check_schema_detects_missing_column(sample_processed_df):
    df_incompleto = sample_processed_df.drop(columns=["vibracao"])
    faltando = check_schema(df_incompleto)
    assert "vibracao" in faltando


def test_check_schema_ok_when_complete(sample_processed_df):
    assert check_schema(sample_processed_df) == []


def test_clean_dataset_removes_duplicates(sample_processed_df):
    df_com_duplicata = pd.concat([sample_processed_df, sample_processed_df.iloc[[0]]], ignore_index=True)
    df_limpo, report = clean_dataset(df_com_duplicata)
    assert report["duplicados_removidos"] == 1
    assert len(df_limpo) == len(sample_processed_df)


def test_clean_dataset_reports_expected_nulls_in_componente(sample_processed_df):
    _, report = clean_dataset(sample_processed_df)
    assert "componente" in report["nulos_esperados_por_regra_de_negocio"]
    assert "componente" not in report["nulos_inesperados"]


def test_clean_dataset_removes_negative_values(sample_processed_df):
    df_invalido = sample_processed_df.copy()
    df_invalido.loc[0, "temperatura"] = -999
    df_limpo, report = clean_dataset(df_invalido)
    assert report["inconsistencias"]["registros_com_valores_impossiveis"] >= 1
    assert -999 not in df_limpo["temperatura"].values


def test_clean_dataset_raises_on_missing_required_column(sample_processed_df):
    df_sem_coluna = sample_processed_df.drop(columns=["falhou"])
    with pytest.raises(ValueError):
        clean_dataset(df_sem_coluna)


def test_clean_dataset_falhou_is_int(sample_processed_df):
    df_limpo, _ = clean_dataset(sample_processed_df)
    assert df_limpo["falhou"].dtype.kind in "iu"
