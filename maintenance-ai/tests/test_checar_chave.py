from src.assistant import checar_chave as cc


def _secrets(tmp_path, monkeypatch, texto):
    arq = tmp_path / "secrets.toml"
    arq.write_text(texto, encoding="utf-8")
    monkeypatch.setattr(cc, "SECRETS", arq)
    return arq


def test_sem_chave(tmp_path, monkeypatch):
    _secrets(tmp_path, monkeypatch, '# GROQ_API_KEY = "x"\n')
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert cc.main() == 1


def test_chave_recusada_no_secrets_e_comentada(tmp_path, monkeypatch):
    arq = _secrets(tmp_path, monkeypatch, 'GROQ_API_KEY = "gsk_velha"\n')
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(cc, "chave_valida", lambda k: False)
    assert cc.main() == 1  # linha comentada -> bat pede chave nova
    assert arq.read_text(encoding="utf-8").startswith("# chave recusada")


def test_recusada_no_secrets_mas_windows_ok(tmp_path, monkeypatch):
    _secrets(tmp_path, monkeypatch, 'GROQ_API_KEY = "gsk_velha"\n')
    monkeypatch.setenv("GROQ_API_KEY", "gsk_nova")
    monkeypatch.setattr(cc, "chave_valida", lambda k: k == "gsk_nova")
    assert cc.main() == 0


def test_recusada_no_windows(tmp_path, monkeypatch):
    _secrets(tmp_path, monkeypatch, "")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_velha")
    monkeypatch.setattr(cc, "chave_valida", lambda k: False)
    assert cc.main() == 2


def test_sem_internet_nao_incomoda(tmp_path, monkeypatch):
    _secrets(tmp_path, monkeypatch, 'GROQ_API_KEY = "gsk_x"\n')
    monkeypatch.setattr(cc, "chave_valida", lambda k: None)
    assert cc.main() == 0
