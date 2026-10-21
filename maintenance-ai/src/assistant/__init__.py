"""
src/assistant
================
Assistente de manutenção do Maintenance AI, em modo HÍBRIDO:

  - Modo IA (Groq): ativado quando existe GROQ_API_KEY. Entende
    perguntas livres e decide quais consultas fazer nos dados.
  - Modo local: sempre disponível, 100% offline e sem custo. É usado
    quando não há chave, quando o usuário escolhe "somente local" ou
    quando a API falha (fallback automático).

Uso:
    from src.assistant import Assistente
    assistente = Assistente(dados)
    resposta = assistente.responder("Qual o risco do M-201?")
    print(resposta.texto)
"""

from __future__ import annotations

from src.assistant.base import BaseConhecimento
from src.assistant.ia import MODELO_PADRAO, MODELOS, AssistenteIA, chave_api_configurada
from src.assistant.local import EXEMPLOS_PERGUNTAS, AssistenteLocal, gerar_relatorio_executivo
from src.assistant.resposta import Grafico, Resposta
from src.utils.logger import get_logger

logger = get_logger(__name__)


class Assistente:
    def __init__(self, dados: dict, usar_ia: bool = True, api_key: str | None = None,
                 modelo: str | None = None, cliente_ia=None):
        self.local = AssistenteLocal(dados)
        self.ia = None
        self.erro_ia = None
        if usar_ia and (cliente_ia is not None or chave_api_configurada(api_key)):
            try:
                self.ia = AssistenteIA(dados, api_key=api_key, modelo=modelo, cliente=cliente_ia)
            except Exception as exc:  # pacote ausente, chave inválida etc.
                self.erro_ia = str(exc)
                logger.warning(f"Modo IA indisponível, usando modo local: {exc}")

    @property
    def modo(self) -> str:
        return "ia" if self.ia is not None else "local"

    @property
    def base(self) -> BaseConhecimento:
        return self.local.base

    def responder(self, pergunta: str, contexto: dict | None = None, historico: list[dict] | None = None) -> Resposta:
        if self.ia is not None:
            try:
                return self.ia.responder(pergunta, contexto, historico)
            except Exception as exc:
                logger.warning(f"Falha na IA, respondendo no modo local: {exc}")
                resposta = self.local.responder(pergunta, contexto)
                resposta.texto = "_A IA não respondeu agora; resposta gerada no modo local._\n\n" + resposta.texto
                return resposta
        return self.local.responder(pergunta, contexto)

    def relatorio(self) -> str:
        return gerar_relatorio_executivo(self.local.base)


__all__ = ["Assistente", "AssistenteLocal", "AssistenteIA", "BaseConhecimento", "Resposta", "Grafico",
           "EXEMPLOS_PERGUNTAS", "gerar_relatorio_executivo", "MODELOS", "MODELO_PADRAO"]
