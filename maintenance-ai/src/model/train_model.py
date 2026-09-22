"""
src/model/train_model.py
===========================
Treina e avalia o modelo de risco de falha.

Fluxo:
1. Carrega o dataset com features.
2. Verifica balanceamento, nulos, tipos e duplicados.
3. Faz split treino/teste TEMPORAL (dados antigos -> treino, recentes -> teste),
   já que usar dados futuros para prever o passado seria leakage.
4. Treina um baseline (DummyClassifier) — todo modelo real precisa provar
   que é melhor que ele.
5. Treina RandomForestClassifier.
6. Treina XGBoost (ou GradientBoostingClassifier como alternativa).
7. Compara os modelos com foco em recall da classe de falha e falsos
   negativos (não só accuracy).
8. Seleciona o melhor modelo automaticamente, com critério documentado.
9. Salva o modelo (models/modelo_falha_v{N}.pkl) e seus metadados (.json).

Saída:
  models/modelo_falha_v{N}.pkl
  models/modelo_falha_v{N}_metadata.json
  reports/metrics/metricas_modelos.json
  reports/figures/matriz_confusao_*.png
  reports/figures/feature_importance.png
"""

import json
import platform
from datetime import datetime, timezone

import joblib
import matplotlib
matplotlib.use("Agg")  # sem necessidade de display gráfico
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    average_precision_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from config.settings import (
    FEATURES_DATA_FILE,
    FIGURES_DIR,
    METRICS_DIR,
    MODEL_FEATURES,
    MODEL_TARGET,
    MODELS_DIR,
    RANDOM_STATE,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)

try:
    from xgboost import XGBClassifier
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False


def load_dataset() -> pd.DataFrame:
    if not FEATURES_DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dataset com features não encontrado em {FEATURES_DATA_FILE}. "
            "Rode primeiro: python -m src.features.build_features"
        )
    df = pd.read_csv(FEATURES_DATA_FILE)
    df["data"] = pd.to_datetime(df["data"])
    return df


def check_dataset_health(df: pd.DataFrame) -> None:
    """Verificações obrigatórias antes de treinar."""
    logger.info("--- Verificações pré-treino ---")

    nulos = df[MODEL_FEATURES + [MODEL_TARGET]].isnull().sum()
    nulos = nulos[nulos > 0]
    if len(nulos) > 0:
        raise ValueError(f"Existem nulos nas colunas do modelo, corrija antes de treinar: {nulos.to_dict()}")
    logger.info("Nulos nas features/target: nenhum. OK.")

    n_dup = df.duplicated(subset=["equipamento", "data"]).sum()
    logger.info(f"Duplicados (equipamento+data): {n_dup}")

    for col in MODEL_FEATURES:
        if not pd.api.types.is_numeric_dtype(df[col]):
            raise TypeError(f"Feature '{col}' não é numérica.")
    logger.info("Tipos das features: todos numéricos. OK.")

    balanceamento = df[MODEL_TARGET].value_counts(normalize=True)
    logger.info(f"Distribuição do target 'falhou': {balanceamento.to_dict()}")
    if balanceamento.min() < 0.5:
        logger.warning(
            "Classes desbalanceadas (esperado em manutenção: poucas falhas). "
            "A avaliação vai priorizar recall/F1/PR-AUC da classe de falha, não accuracy."
        )

    # checagem simples de leakage: nenhuma feature do modelo deve ter
    # correlação == 1.0 perfeita e suspeita com o target
    leakage_cols = [c for c in MODEL_FEATURES if c in ("tempo_parada", "custo_manutencao")]
    if leakage_cols:
        raise ValueError(f"Colunas de leakage não devem estar em MODEL_FEATURES: {leakage_cols}")
    logger.info("Checagem de leakage nas features configuradas: OK.")


def temporal_train_test_split(df: pd.DataFrame, test_size: float = 0.2):
    """Divide treino/teste por tempo: os registros mais RECENTES viram teste."""
    df_sorted = df.sort_values("data").reset_index(drop=True)
    cutoff_idx = int(len(df_sorted) * (1 - test_size))
    cutoff_date = df_sorted.iloc[cutoff_idx]["data"]

    train = df_sorted.iloc[:cutoff_idx]
    test = df_sorted.iloc[cutoff_idx:]

    logger.info(f"Split temporal: treino até {train['data'].max().date()}, teste a partir de {test['data'].min().date()}")
    logger.info(f"Treino: {len(train)} registros ({train[MODEL_TARGET].mean():.2%} falhas)")
    logger.info(f"Teste: {len(test)} registros ({test[MODEL_TARGET].mean():.2%} falhas)")

    X_train = train[MODEL_FEATURES]
    y_train = train[MODEL_TARGET]
    X_test = test[MODEL_FEATURES]
    y_test = test[MODEL_TARGET]
    return X_train, X_test, y_train, y_test, cutoff_date


def evaluate_model(name: str, model, X_test, y_test) -> dict:
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1] if hasattr(model, "predict_proba") else None

    cm = confusion_matrix(y_test, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()

    metrics = {
        "precision": float(precision_score(y_test, y_pred, zero_division=0)),
        "recall": float(recall_score(y_test, y_pred, zero_division=0)),
        "f1_score": float(f1_score(y_test, y_pred, zero_division=0)),
        "verdadeiros_positivos": int(tp),
        "falsos_positivos": int(fp),
        "verdadeiros_negativos": int(tn),
        "falsos_negativos": int(fn),
        "accuracy": float((tp + tn) / (tp + tn + fp + fn)),
    }
    if y_proba is not None and len(np.unique(y_test)) > 1:
        metrics["roc_auc"] = float(roc_auc_score(y_test, y_proba))
        metrics["pr_auc"] = float(average_precision_score(y_test, y_proba))
    else:
        metrics["roc_auc"] = None
        metrics["pr_auc"] = None

    logger.info(f"--- {name} ---")
    logger.info(f"Precision: {metrics['precision']:.3f} | Recall: {metrics['recall']:.3f} | F1: {metrics['f1_score']:.3f}")
    logger.info(f"ROC-AUC: {metrics['roc_auc']} | PR-AUC: {metrics['pr_auc']}")
    logger.info(
        f"Matriz de confusão -> VP: {tp}  FP: {fp}  VN: {tn}  FN: {fn}  "
        f"(FALSOS NEGATIVOS são o maior risco em manutenção preditiva: "
        f"equipamento previsto como normal, mas que falha)"
    )

    return metrics, cm


def plot_confusion_matrix(cm, name: str) -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=["Não falhou", "Falhou"])
    fig, ax = plt.subplots(figsize=(5, 4))
    disp.plot(ax=ax, cmap="Blues", colorbar=False)
    ax.set_title(f"Matriz de Confusão — {name}")
    fig.tight_layout()
    path = FIGURES_DIR / f"matriz_confusao_{name.lower().replace(' ', '_')}.png"
    fig.savefig(path, dpi=120)
    plt.close(fig)
    logger.info(f"Gráfico salvo: {path}")


def plot_feature_importance(model, feature_names: list[str], model_name: str) -> None:
    if not hasattr(model, "feature_importances_"):
        return
    importances = pd.Series(model.feature_importances_, index=feature_names).sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(7, 5))
    importances.plot(kind="barh", ax=ax, color="#2c6e91")
    ax.set_title(f"Importância das Features — {model_name}")
    ax.set_xlabel("Importância")
    fig.tight_layout()
    path = FIGURES_DIR / "feature_importance.png"
    fig.savefig(path, dpi=120)
    plt.close(fig)
    logger.info(f"Gráfico de feature importance salvo: {path}")


def select_best_model(results: dict) -> str:
    """Critério de seleção documentado:
    1. Elimina modelos com recall da classe de falha pior que o baseline.
    2. Entre os restantes, prioriza o maior PR-AUC (mais robusto que ROC-AUC
       para classes desbalanceadas).
    3. Em empate técnico (diferença < 0.02), prioriza o modelo mais simples
       (Random Forest antes de Gradient Boosting/XGBoost).
    """
    baseline_recall = results["Baseline"]["metrics"]["recall"]

    candidatos = {
        nome: r for nome, r in results.items()
        if nome != "Baseline" and r["metrics"]["recall"] >= baseline_recall
    }
    if not candidatos:
        logger.warning("Nenhum modelo superou o recall do baseline — selecionando o de maior PR-AUC mesmo assim.")
        candidatos = {nome: r for nome, r in results.items() if nome != "Baseline"}

    melhor_pr_auc = max(r["metrics"]["pr_auc"] or 0 for r in candidatos.values())
    empatados = [
        nome for nome, r in candidatos.items()
        if (melhor_pr_auc - (r["metrics"]["pr_auc"] or 0)) < 0.02
    ]
    ordem_preferencia = ["Random Forest", "XGBoost", "Gradient Boosting"]
    for nome in ordem_preferencia:
        if nome in empatados:
            return nome
    return empatados[0]


def get_next_model_version() -> int:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    existentes = list(MODELS_DIR.glob("modelo_falha_v*.pkl"))
    if not existentes:
        return 1
    versoes = []
    for p in existentes:
        try:
            versoes.append(int(p.stem.replace("modelo_falha_v", "")))
        except ValueError:
            continue
    return max(versoes) + 1 if versoes else 1


def main() -> None:
    df = load_dataset()
    logger.info(f"Dataset carregado: {len(df)} registros, {df['equipamento'].nunique()} equipamentos.")

    check_dataset_health(df)

    X_train, X_test, y_train, y_test, cutoff_date = temporal_train_test_split(df)

    results = {}

    # --- Baseline ---
    baseline = DummyClassifier(strategy="stratified", random_state=RANDOM_STATE)
    baseline.fit(X_train, y_train)
    metrics_baseline, cm_baseline = evaluate_model("Baseline", baseline, X_test, y_test)
    results["Baseline"] = {"metrics": metrics_baseline}
    plot_confusion_matrix(cm_baseline, "Baseline")

    # --- Random Forest ---
    rf = RandomForestClassifier(
        n_estimators=200,
        max_depth=10,
        min_samples_leaf=5,
        class_weight="balanced",
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )
    rf.fit(X_train, y_train)
    metrics_rf, cm_rf = evaluate_model("Random Forest", rf, X_test, y_test)
    results["Random Forest"] = {"metrics": metrics_rf, "model": rf}
    plot_confusion_matrix(cm_rf, "Random Forest")
    plot_feature_importance(rf, MODEL_FEATURES, "Random Forest")

    # --- XGBoost (ou Gradient Boosting como alternativa) ---
    if XGBOOST_AVAILABLE:
        scale_pos_weight = (y_train == 0).sum() / max((y_train == 1).sum(), 1)
        xgb = XGBClassifier(
            n_estimators=200,
            max_depth=5,
            learning_rate=0.08,
            scale_pos_weight=scale_pos_weight,
            random_state=RANDOM_STATE,
            eval_metric="logloss",
            n_jobs=-1,
        )
        xgb.fit(X_train, y_train)
        metrics_xgb, cm_xgb = evaluate_model("XGBoost", xgb, X_test, y_test)
        results["XGBoost"] = {"metrics": metrics_xgb, "model": xgb}
        plot_confusion_matrix(cm_xgb, "XGBoost")
        modelo_alternativo_nome = "XGBoost"
        modelo_alternativo = xgb
    else:
        gb = GradientBoostingClassifier(n_estimators=200, max_depth=3, random_state=RANDOM_STATE)
        gb.fit(X_train, y_train)
        metrics_gb, cm_gb = evaluate_model("Gradient Boosting", gb, X_test, y_test)
        results["Gradient Boosting"] = {"metrics": metrics_gb, "model": gb}
        plot_confusion_matrix(cm_gb, "Gradient Boosting")
        modelo_alternativo_nome = "Gradient Boosting"
        modelo_alternativo = gb

    # --- Seleção automática do melhor modelo ---
    melhor_nome = select_best_model(results)
    melhor_modelo = results[melhor_nome]["model"]
    logger.info(f"===== MODELO SELECIONADO: {melhor_nome} =====")
    logger.info(
        "Critério: recall da falha >= baseline; entre os que atendem, maior PR-AUC "
        "(com margem de 0.02 para preferir o modelo mais simples)."
    )

    # --- Salvar métricas comparativas ---
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    metricas_export = {nome: r["metrics"] for nome, r in results.items()}
    metricas_export["modelo_selecionado"] = melhor_nome
    with open(METRICS_DIR / "metricas_modelos.json", "w", encoding="utf-8") as f:
        json.dump(metricas_export, f, ensure_ascii=False, indent=2)
    logger.info(f"Métricas comparativas salvas em: {METRICS_DIR / 'metricas_modelos.json'}")

    # --- Salvar modelo + metadados ---
    versao = get_next_model_version()
    model_path = MODELS_DIR / f"modelo_falha_v{versao}.pkl"
    joblib.dump(melhor_modelo, model_path)

    metadata = {
        "algoritmo": melhor_nome,
        "versao": f"v{versao}",
        "data_treinamento": datetime.now(timezone.utc).isoformat(),
        "features": MODEL_FEATURES,
        "target": MODEL_TARGET,
        "metricas": results[melhor_nome]["metrics"],
        "tamanho_dataset_total": len(df),
        "tamanho_treino": len(X_train),
        "tamanho_teste": len(X_test),
        "data_corte_treino_teste": str(cutoff_date.date()),
        "periodo_dados": {
            "inicio": str(df["data"].min().date()),
            "fim": str(df["data"].max().date()),
        },
        "versao_python": platform.python_version(),
        "versao_sklearn": sklearn.__version__,
        "random_state": RANDOM_STATE,
    }
    metadata_path = MODELS_DIR / f"modelo_falha_v{versao}_metadata.json"
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    logger.info(f"Modelo salvo em: {model_path}")
    logger.info(f"Metadados salvos em: {metadata_path}")
    logger.info("Treinamento concluído com sucesso.")


if __name__ == "__main__":
    main()
