import pandas as pd
import pytest


@pytest.fixture
def db_module(tmp_path, monkeypatch):
    """Recarrega o módulo de banco apontando para um arquivo SQLite temporário,
    para não misturar dados de teste com o banco real do projeto.
    """
    import importlib

    import config.settings as settings
    monkeypatch.setattr(settings, "DATABASE_FILE", tmp_path / "test.db")

    from src.database import db
    importlib.reload(db)
    monkeypatch.setattr(db, "DATABASE_FILE", tmp_path / "test.db")
    return db


def test_init_db_creates_tables(db_module):
    db_module.init_db()
    counts = db_module.get_table_counts()
    for tabela in ["equipamentos", "historico_manutencao", "indicadores", "previsoes", "alertas", "modelos"]:
        assert counts[tabela] == 0


def test_replace_table_from_dataframe(db_module):
    db_module.init_db()
    df = pd.DataFrame([{"equipamento": "P-101", "tipo_equipamento": "Bomba", "area": "A", "criticidade": "Alta"}])
    db_module.replace_table_from_dataframe("equipamentos", df)
    lido = db_module.read_table("equipamentos")
    assert len(lido) == 1
    assert lido.iloc[0]["equipamento"] == "P-101"


def test_replace_table_overwrites_not_duplicates(db_module):
    db_module.init_db()
    df1 = pd.DataFrame([{"equipamento": "P-101", "tipo_equipamento": "Bomba", "area": "A", "criticidade": "Alta"}])
    df2 = pd.DataFrame([{"equipamento": "P-102", "tipo_equipamento": "Motor", "area": "B", "criticidade": "Baixa"}])
    db_module.replace_table_from_dataframe("equipamentos", df1)
    db_module.replace_table_from_dataframe("equipamentos", df2)
    lido = db_module.read_table("equipamentos")
    assert len(lido) == 1
    assert lido.iloc[0]["equipamento"] == "P-102"
