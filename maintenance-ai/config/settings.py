"""
config/settings.py
====================
Configuração central do projeto Maintenance AI.

Todos os caminhos, parâmetros e constantes usados em mais de um módulo
devem viver aqui — nunca espalhados pelo código. Isso facilita mudar um
valor (ex.: limite de risco crítico) em um único lugar.
"""

from pathlib import Path

# ------------------------------------------------------------------
# Caminhos do projeto (relativos à raiz, resolvidos com pathlib para
# funcionar igual no Windows e no Linux)
# ------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
POWERBI_EXPORT_DIR = PROCESSED_DATA_DIR / "powerbi"
SAMPLE_DATA_DIR = DATA_DIR / "sample"

RAW_DATA_FILE = RAW_DATA_DIR / "manutencao.csv"
PROCESSED_DATA_FILE = PROCESSED_DATA_DIR / "manutencao_processada.csv"
FEATURES_DATA_FILE = PROCESSED_DATA_DIR / "manutencao_features.csv"
INDICATORS_FILE = PROCESSED_DATA_DIR / "indicadores_equipamentos.csv"
PREDICTIONS_FILE = PROCESSED_DATA_DIR / "previsoes_equipamentos.csv"
ALERTS_FILE = PROCESSED_DATA_DIR / "alertas.csv"

MODELS_DIR = BASE_DIR / "models"
REPORTS_DIR = BASE_DIR / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
METRICS_DIR = REPORTS_DIR / "metrics"

DATABASE_FILE = DATA_DIR / "maintenance_ai.db"

LOGS_DIR = BASE_DIR / "logs"
LOG_FILE = LOGS_DIR / "maintenance_ai.log"

# ------------------------------------------------------------------
# Reprodutibilidade
# ------------------------------------------------------------------
RANDOM_STATE = 42

# ------------------------------------------------------------------
# Geração dos dados sintéticos
# ------------------------------------------------------------------
N_SYNTHETIC_RECORDS = 7000
FAILURE_RATE_TARGET_MIN = 0.05
FAILURE_RATE_TARGET_MAX = 0.15

EQUIPMENT_TAGS = [
    "P-101", "P-102", "P-103", "P-104",   # bombas
    "M-201", "M-202",                      # motores
    "C-301", "C-302",                      # compressores
    "AG-401", "AG-402",                    # agitadores
    "V-501", "V-502",                      # ventiladores
]

EQUIPMENT_TYPE_MAP = {
    "P": "Bomba",
    "M": "Motor",
    "C": "Compressor",
    "AG": "Agitador",
    "V": "Ventilador",
}

AREAS = ["Fermentação", "Purificação", "Utilidades", "Embalagem", "Tratamento de Água"]

CRITICALITY_LEVELS = ["Baixa", "Média", "Alta"]

MAINTENANCE_TYPES = ["Preventiva", "Corretiva"]

COMPONENTS = [
    "Rolamento", "Selo Mecânico", "Motor Elétrico", "Correia",
    "Válvula", "Eixo", "Impelidor", "Sensor", "Acoplamento",
]

# ------------------------------------------------------------------
# Classificação de risco (regra administrativa inicial, não científica)
# ------------------------------------------------------------------
RISK_THRESHOLDS = {
    "Normal": (0, 30),
    "Atenção": (30, 60),
    "Alto risco": (60, 80),
    "Crítico": (80, 101),  # 101 para incluir 100 no intervalo
}

# ------------------------------------------------------------------
# Features usadas no modelo (sem data leakage — todas disponíveis
# ANTES de uma eventual falha)
# ------------------------------------------------------------------
MODEL_FEATURES = [
    "temperatura",
    "vibracao",
    "corrente",
    "pressao",
    "horas_operacao",
    "dias_desde_ultima_manutencao",
    "numero_falhas_anteriores",
    "temp_vibracao_combinada",
    "uso_acumulado_normalizado",
]

MODEL_TARGET = "falhou"

# Versão atual do modelo em produção (atualizado pelo script de treino)
CURRENT_MODEL_VERSION = "v1"
