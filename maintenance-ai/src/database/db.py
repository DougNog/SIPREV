"""
src/database/db.py
=====================
Camada de acesso ao banco de dados (SQLite para o MVP local).

Todo o resto do código NUNCA deve importar sqlite3 diretamente — sempre
passa por este módulo. Isso permite trocar SQLite por PostgreSQL no
futuro (via SQLAlchemy) alterando apenas este arquivo.

Tabelas:
  equipamentos          - cadastro de equipamentos
  historico_manutencao  - histórico de eventos de manutenção
  indicadores           - KPIs calculados por equipamento
  previsoes             - previsões de risco de falha
  alertas                - alertas gerados a partir das previsões
  modelos                 - metadados de cada versão de modelo treinada
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

import pandas as pd

from config.settings import DATABASE_FILE
from src.utils.logger import get_logger

logger = get_logger(__name__)


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS equipamentos (
    equipamento TEXT PRIMARY KEY,
    tipo_equipamento TEXT,
    area TEXT,
    criticidade TEXT
);

CREATE TABLE IF NOT EXISTS historico_manutencao (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    equipamento TEXT,
    data TEXT,
    temperatura REAL,
    vibracao REAL,
    corrente REAL,
    pressao REAL,
    horas_operacao REAL,
    dias_desde_ultima_manutencao INTEGER,
    numero_falhas_anteriores INTEGER,
    tipo_manutencao TEXT,
    componente TEXT,
    tempo_parada REAL,
    custo_manutencao REAL,
    falhou INTEGER,
    FOREIGN KEY (equipamento) REFERENCES equipamentos (equipamento)
);

CREATE TABLE IF NOT EXISTS indicadores (
    equipamento TEXT PRIMARY KEY,
    mtbf_horas REAL,
    mttr_horas REAL,
    disponibilidade_pct REAL,
    downtime_total_horas REAL,
    n_corretivas INTEGER,
    n_preventivas INTEGER,
    custo_total REAL,
    calculado_em TEXT,
    FOREIGN KEY (equipamento) REFERENCES equipamentos (equipamento)
);

CREATE TABLE IF NOT EXISTS previsoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    equipamento TEXT,
    data_referencia TEXT,
    risco_falha REAL,
    classificacao_risco TEXT,
    principais_fatores TEXT,
    modelo_versao TEXT,
    gerado_em TEXT,
    FOREIGN KEY (equipamento) REFERENCES equipamentos (equipamento)
);

CREATE TABLE IF NOT EXISTS alertas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    equipamento TEXT,
    nivel TEXT,
    prioridade REAL,
    risco_falha REAL,
    criticidade TEXT,
    mensagem TEXT,
    gerado_em TEXT,
    resolvido INTEGER DEFAULT 0,
    FOREIGN KEY (equipamento) REFERENCES equipamentos (equipamento)
);

CREATE TABLE IF NOT EXISTS modelos (
    versao TEXT PRIMARY KEY,
    algoritmo TEXT,
    data_treinamento TEXT,
    precision REAL,
    recall REAL,
    f1_score REAL,
    roc_auc REAL,
    pr_auc REAL,
    caminho_arquivo TEXT
);

CREATE TABLE IF NOT EXISTS feedback_engenheiro (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    equipamento TEXT,
    data TEXT,
    falhou_realmente INTEGER,
    causa_raiz TEXT,
    componente TEXT,
    observacao TEXT,
    registrado_por TEXT,
    validado INTEGER DEFAULT 0,
    criado_em TEXT
);
"""


@contextmanager
def get_connection():
    DATABASE_FILE.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DATABASE_FILE))
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Cria as tabelas caso não existam. Não apaga dados existentes."""
    with get_connection() as conn:
        conn.executescript(SCHEMA_SQL)
    logger.info(f"Banco de dados inicializado em: {DATABASE_FILE}")


def replace_table_from_dataframe(table_name: str, df: pd.DataFrame) -> None:
    """Substitui o conteúdo de uma tabela pelo conteúdo do DataFrame.
    Usado para tabelas que representam o estado ATUAL (equipamentos, indicadores).
    """
    with get_connection() as conn:
        df.to_sql(table_name, conn, if_exists="replace", index=False)
    logger.info(f"Tabela '{table_name}' atualizada com {len(df)} registros.")


def append_table_from_dataframe(table_name: str, df: pd.DataFrame) -> None:
    """Adiciona registros a uma tabela histórica (não apaga o que já existe)."""
    with get_connection() as conn:
        df.to_sql(table_name, conn, if_exists="append", index=False)
    logger.info(f"{len(df)} registros adicionados à tabela '{table_name}'.")


def read_table(table_name: str) -> pd.DataFrame:
    with get_connection() as conn:
        return pd.read_sql(f"SELECT * FROM {table_name}", conn)


def get_table_counts() -> dict:
    tabelas = ["equipamentos", "historico_manutencao", "indicadores", "previsoes", "alertas", "modelos"]
    counts = {}
    with get_connection() as conn:
        for t in tabelas:
            try:
                counts[t] = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            except sqlite3.OperationalError:
                counts[t] = None
    return counts
