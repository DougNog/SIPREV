"""
src/dashboard/chatbot.py
===========================
Camada de compatibilidade: as funções antigas do chatbot continuam
existindo, mas agora delegam para o novo assistente em `src/assistant`
(modo local avançado + modo IA opcional).

Para código novo, use diretamente:
    from src.assistant import Assistente
"""

from __future__ import annotations

import unicodedata

from src.assistant import EXEMPLOS_PERGUNTAS, AssistenteLocal, BaseConhecimento
from src.assistant import gerar_relatorio_executivo as _relatorio
from src.assistant.nlu import extrair_tags, normalizar


def _normalizar(texto: str) -> str:
    """Minúsculas e sem acentos (mantém a pontuação, como na versão antiga)."""
    texto = (texto or "").lower().strip()
    texto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in texto if not unicodedata.combining(c))


def _extrair_equipamento(pergunta_normalizada: str, tags_conhecidas: list[str]) -> str | None:
    tags = extrair_tags(normalizar(pergunta_normalizada), tags_conhecidas)
    return tags[0] if tags else None


def gerar_relatorio_executivo(dados: dict) -> str:
    return _relatorio(BaseConhecimento(dados))


def responder_pergunta(pergunta: str, dados: dict) -> str:
    """Responde em texto (modo local)."""
    return AssistenteLocal(dados).responder(pergunta).texto


__all__ = ["EXEMPLOS_PERGUNTAS", "gerar_relatorio_executivo", "responder_pergunta"]
