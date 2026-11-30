"""
src/model/train_model.py
===========================
Treina e avalia o modelo de risco de falha.

Fluxo:
1. Carrega o dataset com features.
2. Verifica balanceamento, nulos, tipos e duplicados.
3. Separa por TEMPO os 20% mais recentes como teste (usar dados futuros
   para prever o passado seria leakage). O modelo é escolhido por validação
   cruzada temporal nos 80% anteriores; o teste só mede o escolhido.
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
from sklearn.model_selection import TimeSeriesSplit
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
    LIMIAR_ALERTA,
    RISK_THRESHOLDS,
)
from src.prediction.predict_risk import classify_risk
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


N_JANELAS_VALIDACAO = 3


def dividir_temporal(df: pd.DataFrame, fracao_recente: float):
    """Separa por tempo: (registros antigos, registros mais recentes)."""
    df_sorted = df.sort_values("data").reset_index(drop=True)
    corte = int(len(df_sorted) * (1 - fracao_recente))
    return df_sorted.iloc[:corte], df_sorted.iloc[corte:]


def temporal_train_test_split(df: pd.DataFrame, test_size: float = 0.2):
    """Divide treino/teste por tempo: os registros mais RECENTES viram teste."""
    train, test = dividir_temporal(df, test_size)
    cutoff_date = test["data"].min()

    logger.info(f"Split temporal: treino até {train['data'].max().date()}, teste a partir de {test['data'].min().date()}")
    logger.info(f"Treino: {len(train)} registros ({train[MODEL_TARGET].mean():.2%} falhas)")
    logger.info(f"Teste: {len(test)} registros ({test[MODEL_TARGET].mean():.2%} falhas)")

    X_train = train[MODEL_FEATURES]
    y_train = train[MODEL_TARGET]
    X_test = test[MODEL_FEATURES]
    y_test = test[MODEL_TARGET]
    return X_train, X_test, y_train, y_test, cutoff_date


def evaluate_model(name: str, model, X_test, y_test) -> dict:
    y_proba = model.predict_proba(X_test)[:, 1] if hasattr(model, "predict_proba") else None
    # alerta = índice >= LIMIAR_ALERTA (início do "Alto risco"), o mesmo limite que o
    # painel usa para dar prazo; assim as métricas medem os alertas que a equipe vê
    y_pred = (y_proba * 100 >= LIMIAR_ALERTA).astype(int) if y_proba is not None else model.predict(X_test)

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


def taxa_falha_por_faixa(probabilidades, y) -> list[dict]:
    """Taxa REAL de falha em cada faixa de status do índice (base de teste).
    Mostra o que o índice significa na prática: ele ordena bem, mas não é
    a probabilidade de falha (o modelo usa pesos de classe)."""
    df = pd.DataFrame({"faixa": [classify_risk(p * 100) for p in probabilidades], "falhou": list(y)})
    linhas = []
    for faixa, (low, high) in RISK_THRESHOLDS.items():
        sub = df[df["faixa"] == faixa]
        linhas.append({"faixa": faixa, "indice_de": low, "indice_ate": min(high - 1, 100), "registros": len(sub),
                       "taxa_falha_real": float(sub["falhou"].mean()) if len(sub) else None})
    return linhas


def criar_candidatos() -> dict:
    """Modelos comparados. Cada item recebe o y de treino (o XGBoost usa a
    proporção de classes) e devolve um modelo novo, ainda não treinado."""
    candidatos = {
        "Baseline": lambda y: DummyClassifier(strategy="stratified", random_state=RANDOM_STATE),
        "Random Forest": lambda y: RandomForestClassifier(
            # folhas grandes (>= 40 registros) evitam decorar o ruído: a falha tem muito
            # de sorte, e árvores profundas pioravam na validação
            n_estimators=300, max_depth=8, min_samples_leaf=40, class_weight="balanced",
            random_state=RANDOM_STATE, n_jobs=-1),
    }
    if XGBOOST_AVAILABLE:
        candidatos["XGBoost"] = lambda y: XGBClassifier(
            n_estimators=200, max_depth=5, learning_rate=0.08,
            scale_pos_weight=(y == 0).sum() / max((y == 1).sum(), 1),
            random_state=RANDOM_STATE, eval_metric="logloss", n_jobs=-1)
    else:
        candidatos["Gradient Boosting"] = lambda y: GradientBoostingClassifier(
            n_estimators=200, max_depth=3, random_state=RANDOM_STATE)
    return candidatos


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

    # Teste = 20% mais recentes, usado UMA única vez para medir o escolhido.
    # A escolha usa validação cruzada TEMPORAL nos 80% anteriores: 3 janelas
    # sucessivas (treina no passado, valida no período seguinte) e decide pela
    # média. Um único bloco de validação é pequeno e a escolha ficava no sorteio.
    antigo, teste = dividir_temporal(df, 0.2)
    cutoff_date = teste["data"].min()
    for nome, parte in (("Treino + validação", antigo), ("Teste", teste)):
        logger.info(f"{nome}: {len(parte)} registros ({parte['data'].min().date()} a {parte['data'].max().date()}, "
                    f"{parte[MODEL_TARGET].mean():.2%} falhas)")

    def xy(parte):
        return parte[MODEL_FEATURES], parte[MODEL_TARGET]

    candidatos = criar_candidatos()

    # --- 1) Seleção por validação cruzada temporal ---
    logger.info(f"--- Seleção do modelo (validação cruzada temporal, {N_JANELAS_VALIDACAO} janelas) ---")
    janelas = list(TimeSeriesSplit(n_splits=N_JANELAS_VALIDACAO).split(antigo))
    resultados_validacao = {}
    for nome, criar in candidatos.items():
        por_janela = []
        for i, (idx_tr, idx_val) in enumerate(janelas, 1):
            X_tr, y_tr = xy(antigo.iloc[idx_tr])
            X_val, y_val = xy(antigo.iloc[idx_val])
            metricas, _ = evaluate_model(f"{nome} (validação {i})", criar(y_tr).fit(X_tr, y_tr), X_val, y_val)
            por_janela.append(metricas)
        media = {k: float(np.mean([m[k] for m in por_janela])) for k in ("precision", "recall", "f1_score",
                                                                         "roc_auc", "pr_auc")}
        logger.info(f"{nome} — média da validação: recall {media['recall']:.3f} | PR-AUC {media['pr_auc']:.3f}")
        resultados_validacao[nome] = {"metrics": media}
    melhor_nome = select_best_model(resultados_validacao)

    # --- 2) Medição final no teste (retreina com treino + validação) ---
    logger.info("--- Medição final (base de teste, nunca usada na escolha) ---")
    X_ant, y_ant = xy(antigo)
    X_test, y_test = xy(teste)
    results = {}
    for nome, criar in candidatos.items():
        modelo = criar(y_ant).fit(X_ant, y_ant)
        metricas, cm = evaluate_model(nome, modelo, X_test, y_test)
        results[nome] = {"metrics": metricas, "model": modelo}
        plot_confusion_matrix(cm, nome)
        if nome == "Random Forest":
            plot_feature_importance(modelo, MODEL_FEATURES, nome)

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
        "tamanho_treino": len(antigo),
        "janelas_validacao": N_JANELAS_VALIDACAO,
        "tamanho_teste": len(teste),
        "metricas_validacao": resultados_validacao[melhor_nome]["metrics"],
        "taxa_falha_por_faixa": taxa_falha_por_faixa(melhor_modelo.predict_proba(X_test)[:, 1], y_test),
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
