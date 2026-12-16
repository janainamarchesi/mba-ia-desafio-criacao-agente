"""Modelos Gemini com limite de taxa e retry para falhas transitórias."""

from __future__ import annotations

import asyncio
import time
from collections import deque

from google.adk.models.google_llm import Gemini
from google.genai import types

# O free tier do AI Studio permite 15 requisições por minuto por modelo.
# Ficamos abaixo disso para que o fluxo do avaliador nunca receba 429.
LIMITE_POR_MINUTO = 12
JANELA_SEGUNDOS = 60.0

_marcas: deque[float] = deque()
_limite = asyncio.Lock()


async def _aguardar_vaga() -> None:
    async with _limite:
        agora = time.monotonic()
        while _marcas and agora - _marcas[0] >= JANELA_SEGUNDOS:
            _marcas.popleft()
        if len(_marcas) >= LIMITE_POR_MINUTO:
            espera = JANELA_SEGUNDOS - (agora - _marcas[0])
            if espera > 0:
                await asyncio.sleep(espera)
            agora = time.monotonic()
            while _marcas and agora - _marcas[0] >= JANELA_SEGUNDOS:
                _marcas.popleft()
        _marcas.append(time.monotonic())


class ModeloLimitado(Gemini):
    """Gemini com ritmo controlado antes de cada chamada."""

    async def generate_content_async(self, llm_request, stream: bool = False):
        await _aguardar_vaga()
        async for resposta in super().generate_content_async(llm_request, stream):
            yield resposta


def modelo(nome: str) -> ModeloLimitado:
    """Modelo com ritmo e retry exponencial para 429 e 5xx.

    O retry acontece na chamada HTTP ao modelo, antes de qualquer execução de
    tool — portanto não duplica efeito de domínio.
    """
    return ModeloLimitado(
        model=nome,
        retry_options=types.HttpRetryOptions(
            attempts=8,
            initial_delay=3.0,
            max_delay=30.0,
            exp_base=2.0,
            jitter=1.0,
            http_status_codes=[429, 500, 502, 503, 504],
        ),
    )
