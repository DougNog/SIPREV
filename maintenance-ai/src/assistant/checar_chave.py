"""
src/assistant/checar_chave.py
================================
Usado pelo iniciar.bat: confere se a chave da Groq que o painel vai usar
ainda funciona. Roda como script solto (sem importar o projeto) para ser rápido.

Código de saída: 0 = chave ok (ou sem internet para conferir),
                 1 = sem chave, 2 = chave recusada pela Groq.
"""

import os
import sys
import tomllib
from pathlib import Path

SECRETS = Path(__file__).resolve().parents[2] / ".streamlit" / "secrets.toml"


def chave_em_uso() -> tuple[str, bool]:
    """Mesma prioridade do painel (_chave_api): secrets.toml antes da variável do Windows."""
    try:
        chave = str(tomllib.loads(SECRETS.read_text(encoding="utf-8")).get("GROQ_API_KEY") or "").strip()
    except (OSError, tomllib.TOMLDecodeError):
        chave = ""
    if chave:
        return chave, True
    return os.environ.get("GROQ_API_KEY", "").strip(), False


def chave_valida(chave: str) -> bool | None:
    """True/False pela resposta da Groq; None se não deu para conferir (sem internet, proxy...)."""
    try:
        import truststore
        truststore.inject_into_ssl()
    except ImportError:
        pass
    try:
        import groq
        groq.Groq(api_key=chave, timeout=10, max_retries=0).models.list()
        return True
    except Exception as exc:
        if type(exc).__name__ == "AuthenticationError":
            return False
        return None  # não incomoda o usuário se só faltou conexão


def desativar_no_secrets() -> None:
    """Comenta a linha da chave recusada, senão ela continuaria tendo prioridade sobre a nova."""
    linhas = SECRETS.read_text(encoding="utf-8").splitlines(keepends=True)
    SECRETS.write_text(
        "".join("# chave recusada pela Groq: " + l if l.lstrip().startswith("GROQ_API_KEY") else l for l in linhas),
        encoding="utf-8",
    )


def main() -> int:
    chave, do_secrets = chave_em_uso()
    if not chave:
        return 1
    if chave_valida(chave) is False:
        if do_secrets:
            desativar_no_secrets()
            return main()  # pode haver outra chave (válida) salva no Windows
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
