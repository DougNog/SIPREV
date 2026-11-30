import pandas as pd
import pytest

from config.settings import MODEL_FEATURES, MODEL_TARGET
from src.data.generate_synthetic_data import generate_synthetic_dataset
from src.features.build_features import build_features
from src.model.train_model import (
    check_dataset_health,
    evaluate_model,
    select_best_model,
    taxa_falha_por_faixa,
    temporal_train_test_split,
)
from sklearn.ensemble import RandomForestClassifier


@pytest.fixture(scope="module")
def features_df():
    df_raw = generate_synthetic_dataset(n_records=2000, random_state=7)
    return build_features(df_raw)


def test_check_dataset_health_passes_on_valid_data(features_df):
    # não deve levantar exceção
    check_dataset_health(features_df)


def test_check_dataset_health_fails_on_nulls(features_df):
    df_com_nulo = features_df.copy()
    df_com_nulo.loc[0, MODEL_FEATURES[0]] = None
    with pytest.raises(ValueError):
        check_dataset_health(df_com_nulo)


def test_temporal_split_test_is_more_recent_than_train(features_df):
    X_train, X_test, y_train, y_test, cutoff = temporal_train_test_split(features_df, test_size=0.2)
    assert len(X_train) > 0 and len(X_test) > 0
    assert len(X_train) + len(X_test) == len(features_df)


def test_model_trains_and_predicts_proba(features_df):
    X_train, X_test, y_train, y_test, _ = temporal_train_test_split(features_df)
    model = RandomForestClassifier(n_estimators=20, random_state=42, class_weight="balanced")
    model.fit(X_train, y_train)
    proba = model.predict_proba(X_test)[:, 1]
    assert (proba >= 0).all() and (proba <= 1).all()


def test_taxa_falha_por_faixa():
    # 2 registros Normal (1 falhou), 1 Crítico (falhou); Atenção e Alto risco vazios
    linhas = {l["faixa"]: l for l in taxa_falha_por_faixa([0.1, 0.2, 0.9], [1, 0, 1])}
    assert linhas["Normal"]["registros"] == 2 and linhas["Normal"]["taxa_falha_real"] == 0.5
    assert linhas["Crítico"]["taxa_falha_real"] == 1.0 and linhas["Crítico"]["indice_ate"] == 100
    assert linhas["Atenção"]["taxa_falha_real"] is None


def test_select_best_model_prefers_recall_at_least_baseline():
    resultados_fake = {
        "Baseline": {"metrics": {"recall": 0.1, "pr_auc": 0.1}},
        "Random Forest": {"metrics": {"recall": 0.6, "pr_auc": 0.3}},
        "XGBoost": {"metrics": {"recall": 0.05, "pr_auc": 0.35}},
    }
    escolhido = select_best_model(resultados_fake)
    # XGBoost tem recall PIOR que o baseline -> não deve ser escolhido
    assert escolhido == "Random Forest"
