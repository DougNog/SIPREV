"""
src/dashboard/export_powerbi.py
==================================
Exporta tabelas "prontas para consumo" em data/processed/powerbi/, para
que futuramente o Power BI possa se conectar diretamente a esses CSVs
(ou, depois, ao banco PostgreSQL usando a mesma estrutura de tabelas).

Não gera nenhum arquivo .pbix — apenas os dados de origem.
"""

import pandas as pd

from config.settings import (
    ALERTS_FILE,
    INDICATORS_FILE,
    POWERBI_EXPORT_DIR,
    PREDICTIONS_FILE,
    PROCESSED_DATA_FILE,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)


def main() -> None:
    POWERBI_EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    exportacoes = {
        "equipamentos.csv": PROCESSED_DATA_FILE,
        "indicadores.csv": INDICATORS_FILE,
        "previsoes.csv": PREDICTIONS_FILE,
        "alertas.csv": ALERTS_FILE,
    }

    for nome_saida, origem in exportacoes.items():
        if not origem.exists():
            logger.warning(f"Arquivo de origem não encontrado, pulando: {origem}")
            continue
        df = pd.read_csv(origem)
        destino = POWERBI_EXPORT_DIR / nome_saida
        df.to_csv(destino, index=False, encoding="utf-8")
        logger.info(f"Exportado: {destino} ({len(df)} registros)")

    # histórico de risco: como o MVP tem apenas a previsão mais recente por
    # equipamento, este arquivo é reexportado a cada rodada para começar a
    # acumular histórico ao longo do tempo.
    historico_risco_path = POWERBI_EXPORT_DIR / "historico_risco.csv"
    if PREDICTIONS_FILE.exists():
        novo = pd.read_csv(PREDICTIONS_FILE)[["equipamento", "data", "risco_falha", "classificacao_risco"]]
        if historico_risco_path.exists():
            existente = pd.read_csv(historico_risco_path)
            combinado = pd.concat([existente, novo], ignore_index=True).drop_duplicates(
                subset=["equipamento", "data"]
            )
        else:
            combinado = novo
        combinado.to_csv(historico_risco_path, index=False, encoding="utf-8")
        logger.info(f"Exportado: {historico_risco_path} ({len(combinado)} registros acumulados)")

    logger.info(f"Arquivos prontos para conexão futura do Power BI em: {POWERBI_EXPORT_DIR}")


if __name__ == "__main__":
    main()
