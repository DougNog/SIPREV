"""
src/database/load_to_db.py
=============================
Carrega os dados processados, indicadores, previsões e alertas no
banco de dados SQLite local (data/maintenance_ai.db).

Deve ser executado DEPOIS de todas as etapas anteriores do pipeline
(dados processados, indicadores, modelo treinado, previsões e alertas).
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from config.settings import (
    ALERTS_FILE,
    INDICATORS_FILE,
    MODELS_DIR,
    PREDICTIONS_FILE,
    PROCESSED_DATA_FILE,
)
from src.database.db import (
    get_table_counts,
    init_db,
    read_table,
    replace_table_from_dataframe,
)
from src.prediction.predict_risk import metadados_modelo_em_uso
from src.utils.logger import get_logger

logger = get_logger(__name__)


def load_equipamentos(df_processado: pd.DataFrame) -> pd.DataFrame:
    return (
        df_processado[["equipamento", "tipo_equipamento", "area", "criticidade"]]
        .drop_duplicates(subset="equipamento")
        .reset_index(drop=True)
    )


def load_historico(df_processado: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "equipamento", "data", "temperatura", "vibracao", "corrente", "pressao",
        "horas_operacao", "dias_desde_ultima_manutencao", "numero_falhas_anteriores",
        "tipo_manutencao", "componente", "tempo_parada", "custo_manutencao", "falhou",
    ]
    return df_processado[cols].copy()


def load_previsoes(df_previsoes: pd.DataFrame, modelo_versao: str) -> pd.DataFrame:
    df = df_previsoes[["equipamento", "data", "risco_falha", "classificacao_risco", "principais_fatores"]].copy()
    df = df.rename(columns={"data": "data_referencia"})
    df["modelo_versao"] = modelo_versao
    df["gerado_em"] = datetime.now(timezone.utc).isoformat()
    return df


def load_alertas(df_alertas: pd.DataFrame) -> pd.DataFrame:
    df = df_alertas.copy()
    df["mensagem"] = df["mensagem"]
    df["gerado_em"] = datetime.now(timezone.utc).isoformat()
    df["resolvido"] = 0
    return df


def load_modelos() -> pd.DataFrame:
    registros = []
    for meta_path in sorted(MODELS_DIR.glob("modelo_falha_v*_metadata.json")):
        # só registra versões cujo modelo (.pkl) existe nesta máquina
        if not Path(str(meta_path).replace("_metadata.json", ".pkl")).exists():
            continue
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
        registros.append({
            "versao": meta["versao"],
            "algoritmo": meta["algoritmo"],
            "data_treinamento": meta["data_treinamento"],
            "precision": meta["metricas"]["precision"],
            "recall": meta["metricas"]["recall"],
            "f1_score": meta["metricas"]["f1_score"],
            "roc_auc": meta["metricas"].get("roc_auc"),
            "pr_auc": meta["metricas"].get("pr_auc"),
            "caminho_arquivo": str(meta_path).replace("_metadata.json", ".pkl"),
        })
    return pd.DataFrame(registros)


def main() -> None:
    init_db()

    for path, nome in [
        (PROCESSED_DATA_FILE, "dados processados"),
        (INDICATORS_FILE, "indicadores"),
        (PREDICTIONS_FILE, "previsões"),
        (ALERTS_FILE, "alertas"),
    ]:
        if not path.exists():
            raise FileNotFoundError(f"Arquivo de {nome} não encontrado em {path}. Rode o pipeline completo antes (main.py).")

    df_processado = pd.read_csv(PROCESSED_DATA_FILE)
    df_indicadores = pd.read_csv(INDICATORS_FILE)
    df_previsoes = pd.read_csv(PREDICTIONS_FILE)
    df_alertas = pd.read_csv(ALERTS_FILE)
    df_modelos = load_modelos()

    meta_em_uso = metadados_modelo_em_uso()
    modelo_versao = meta_em_uso["versao"] if meta_em_uso else "desconhecida"

    replace_table_from_dataframe("equipamentos", load_equipamentos(df_processado))
    replace_table_from_dataframe("historico_manutencao", load_historico(df_processado))
    replace_table_from_dataframe("indicadores", df_indicadores.assign(calculado_em=datetime.now(timezone.utc).isoformat()))
    replace_table_from_dataframe("previsoes", load_previsoes(df_previsoes, modelo_versao))
    replace_table_from_dataframe("alertas", load_alertas(df_alertas) if len(df_alertas) > 0 else df_alertas)
    if len(df_modelos) > 0:
        replace_table_from_dataframe("modelos", df_modelos)

    contagens = get_table_counts()
    logger.info("===== RESUMO DO BANCO DE DADOS =====")
    for tabela, qtd in contagens.items():
        logger.info(f"{tabela}: {qtd} registros")
    logger.info("Carga no banco de dados concluída com sucesso.")


if __name__ == "__main__":
    main()
