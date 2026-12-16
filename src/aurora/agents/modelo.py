"""Construção dos modelos Gemini com retry para cota e falhas transitórias."""

from __future__ import annotations

from google.adk.models.google_llm import Gemini
from google.genai import types


def modelo(nome: str) -> Gemini:
    """Modelo com retry exponencial para 429 e 5xx.

    O retry acontece na chamada HTTP ao modelo, antes de qualquer execução de
    tool — portanto não duplica efeito de domínio.
    """
    return Gemini(
        model=nome,
        retry_options=types.HttpRetryOptions(
            attempts=6,
            initial_delay=5.0,
            max_delay=60.0,
            exp_base=2.0,
            jitter=1.0,
            http_status_codes=[429, 500, 502, 503, 504],
        ),
    )
