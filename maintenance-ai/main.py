"""
main.py
=========
Pipeline principal do Maintenance AI.

Executa, em sequência, todas as etapas necessárias para ir dos dados
brutos até alertas e banco de dados atualizados:

    1. (Opcional) Gera dados sintéticos, se ainda não existir base bruta.
    2. Trata e valida os dados (preprocessing).
    3. Cria as features do modelo (feature engineering).
    4. Calcula os indicadores de manutenção (KPIs).
    5. Treina o modelo, SE ainda não existir nenhum modelo salvo
       (use --retrain para forçar um novo treinamento).
    6. Gera as previsões de risco de falha.
    7. Gera os alertas.
    8. Atualiza o banco de dados SQLite.
    9. Exporta os arquivos prontos para o Power BI.

Uso:
    python main.py                 # roda o pipeline completo
    python main.py --retrain       # força retreinar o modelo mesmo se já existir um
    python main.py --skip-generate # não gera dados sintéticos, mesmo que a base não exista
                                    # (use quando já tiver colocado uma base real em data/raw/manutencao.csv)

Não inicia o Streamlit automaticamente — para abrir o dashboard, rode
separadamente:
    streamlit run src/dashboard/app.py
"""

import argparse
import sys
import time

from config.settings import MODELS_DIR, RAW_DATA_FILE
from src.utils.logger import get_logger

logger = get_logger(__name__)


def run_step(nome: str, func) -> None:
    logger.info(f">>> ETAPA: {nome}")
    inicio = time.time()
    try:
        func()
    except Exception:
        logger.exception(f"Falha na etapa '{nome}'. Pipeline interrompido.")
        raise
    duracao = time.time() - inicio
    logger.info(f"<<< ETAPA CONCLUÍDA: {nome} ({duracao:.1f}s)\n")


def existe_modelo_treinado() -> bool:
    return len(list(MODELS_DIR.glob("modelo_falha_v*.pkl"))) > 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline principal do Maintenance AI")
    parser.add_argument("--retrain", action="store_true", help="Força retreinar o modelo mesmo se já existir um.")
    parser.add_argument("--skip-generate", action="store_true", help="Não gera dados sintéticos, mesmo que a base bruta não exista.")
    args = parser.parse_args()

    logger.info("========== INICIANDO PIPELINE MAINTENANCE AI ==========")

    if not RAW_DATA_FILE.exists() and not args.skip_generate:
        from src.data.generate_synthetic_data import main as gerar_dados
        run_step("Geração de dados sintéticos", gerar_dados)
    elif not RAW_DATA_FILE.exists():
        logger.error(f"Base bruta não encontrada em {RAW_DATA_FILE} e --skip-generate foi usado. Abortando.")
        sys.exit(1)
    else:
        logger.info(f"Base bruta já existe em {RAW_DATA_FILE}. Pulando geração sintética.")

    from src.preprocessing.clean_data import main as preprocessar
    run_step("Tratamento e validação dos dados", preprocessar)

    from src.features.build_features import main as gerar_features
    run_step("Feature engineering", gerar_features)

    from src.indicators.calculate_kpis import main as calcular_kpis
    run_step("Cálculo de indicadores (KPIs)", calcular_kpis)

    if args.retrain or not existe_modelo_treinado():
        from src.model.train_model import main as treinar_modelo
        run_step("Treinamento do modelo", treinar_modelo)
    else:
        logger.info("Já existe um modelo treinado. Pulando treinamento (use --retrain para forçar).")

    from src.prediction.predict_risk import main as prever_risco
    run_step("Geração de previsões de risco", prever_risco)

    from src.prediction.alerts import main as gerar_alertas
    run_step("Geração de alertas", gerar_alertas)

    from src.database.load_to_db import main as carregar_banco
    run_step("Atualização do banco de dados", carregar_banco)

    from src.dashboard.export_powerbi import main as exportar_powerbi
    run_step("Exportação de dados para Power BI", exportar_powerbi)

    logger.info("========== PIPELINE CONCLUÍDO COM SUCESSO ==========")
    logger.info("Para abrir o dashboard administrativo, rode: streamlit run src/dashboard/app.py")


if __name__ == "__main__":
    main()
