"""
src/utils/logger.py
=====================
Configuração central de logging do projeto.

Uso em qualquer módulo:
    from src.utils.logger import get_logger
    logger = get_logger(__name__)
    logger.info("mensagem")
"""

import logging
import sys
from pathlib import Path

from config.settings import LOG_FILE, LOGS_DIR


def get_logger(name: str) -> logging.Logger:
    """Retorna um logger configurado para escrever no console e no arquivo de log.

    Não registra dados sensíveis (senhas, credenciais) — apenas eventos de
    execução, contagens e métricas.
    """
    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(name)

    if logger.handlers:
        # Evita duplicar handlers se get_logger for chamado várias vezes
        return logger

    logger.setLevel(logging.INFO)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger
