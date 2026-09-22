from src.indicators.calculate_kpis import calculate_kpis


def test_calculate_kpis_one_row_per_equipment(sample_processed_df):
    df_kpi = calculate_kpis(sample_processed_df)
    assert len(df_kpi) == sample_processed_df["equipamento"].nunique()


def test_calculate_kpis_has_expected_columns(sample_processed_df):
    df_kpi = calculate_kpis(sample_processed_df)
    esperadas = {
        "equipamento", "mtbf_horas", "mttr_horas", "disponibilidade_pct",
        "downtime_total_horas", "n_corretivas", "n_preventivas", "custo_total",
    }
    assert esperadas.issubset(set(df_kpi.columns))


def test_disponibilidade_between_0_and_100(sample_processed_df):
    df_kpi = calculate_kpis(sample_processed_df)
    disponiveis = df_kpi["disponibilidade_pct"].dropna()
    assert (disponiveis >= 0).all() and (disponiveis <= 100).all()


def test_numero_falhas_matches_source_data(sample_processed_df):
    df_kpi = calculate_kpis(sample_processed_df)
    falhas_reais = sample_processed_df.groupby("equipamento")["falhou"].sum()
    for _, row in df_kpi.iterrows():
        assert row["numero_falhas"] == falhas_reais[row["equipamento"]]
