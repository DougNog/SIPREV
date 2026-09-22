from config.settings import EQUIPMENT_TAGS
from src.data.generate_synthetic_data import generate_synthetic_dataset


def test_generate_dataset_has_expected_columns():
    df = generate_synthetic_dataset(n_records=300, random_state=1)
    colunas_esperadas = {
        "equipamento", "data", "area", "tipo_equipamento", "criticidade",
        "temperatura", "vibracao", "corrente", "pressao", "horas_operacao",
        "dias_desde_ultima_manutencao", "numero_falhas_anteriores",
        "tipo_manutencao", "componente", "tempo_parada", "custo_manutencao", "falhou",
    }
    assert colunas_esperadas.issubset(set(df.columns))


def test_generate_dataset_reproducible_with_same_seed():
    df1 = generate_synthetic_dataset(n_records=300, random_state=42)
    df2 = generate_synthetic_dataset(n_records=300, random_state=42)
    pd_equal = df1.equals(df2)
    assert pd_equal, "O mesmo random_state deve gerar exatamente o mesmo dataset."


def test_generate_dataset_all_equipment_tags_present():
    df = generate_synthetic_dataset(n_records=1000, random_state=1)
    assert set(df["equipamento"].unique()) == set(EQUIPMENT_TAGS)


def test_generate_dataset_failure_rate_is_reasonable():
    df = generate_synthetic_dataset(n_records=3000, random_state=1)
    taxa = df["falhou"].mean()
    # margem mais larga que o alvo de produção (5-15%), só para garantir
    # que o gerador não está completamente quebrado (ex.: 0% ou 100%)
    assert 0.01 < taxa < 0.35


def test_generate_dataset_falhou_is_binary():
    df = generate_synthetic_dataset(n_records=300, random_state=1)
    assert set(df["falhou"].unique()).issubset({0, 1})


def test_higher_vibration_correlates_with_more_failures():
    """Verifica a relação lógica exigida: vibração mais alta -> mais falha."""
    df = generate_synthetic_dataset(n_records=4000, random_state=1)
    mediana_vib = df["vibracao"].median()
    taxa_vib_alta = df[df["vibracao"] > mediana_vib]["falhou"].mean()
    taxa_vib_baixa = df[df["vibracao"] <= mediana_vib]["falhou"].mean()
    assert taxa_vib_alta > taxa_vib_baixa
