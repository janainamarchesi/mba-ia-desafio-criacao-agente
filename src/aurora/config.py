"""Configuração e leitura dos dados imutáveis do condomínio."""

from __future__ import annotations

import json
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env", override=False)

DADOS_DIR = BASE_DIR / "dados"
VAR_DIR = Path(os.environ.get("AURORA_VAR_DIR", BASE_DIR / "var"))
DB_PATH = VAR_DIR / "aurora.db"
SESSIONS_DB_PATH = VAR_DIR / "sessions.db"

APP_NAME = "aurora"

MODEL_PRINCIPAL = os.environ.get("AURORA_MODEL_PRINCIPAL", "gemini-2.5-flash")
MODEL_RESERVAS = os.environ.get("AURORA_MODEL_RESERVAS", "gemini-2.5-flash")
MODEL_VISITANTES = os.environ.get("AURORA_MODEL_VISITANTES", "gemini-2.5-flash")
MODEL_REGULAMENTO = os.environ.get("AURORA_MODEL_REGULAMENTO", "gemini-2.5-flash")


def _ler_json(nome: str) -> list[dict[str, Any]]:
    with (DADOS_DIR / nome).open(encoding="utf-8") as fh:
        return json.load(fh)


@lru_cache(maxsize=1)
def apartamentos() -> dict[str, dict[str, Any]]:
    """numero -> registro. Lido do arquivo imutável, nunca do banco."""
    return {item["numero"]: item for item in _ler_json("apartamentos.json")}


@lru_cache(maxsize=1)
def areas() -> dict[str, dict[str, Any]]:
    """id -> {nome, taxa}. A taxa decide a cobrança e a confirmação."""
    return {item["id"]: item for item in _ler_json("areas.json")}


@lru_cache(maxsize=1)
def reservas_iniciais() -> list[dict[str, Any]]:
    return _ler_json("reservas.json")


@lru_cache(maxsize=1)
def visitantes_iniciais() -> list[dict[str, Any]]:
    return _ler_json("visitantes.json")


def apartamento_existe(numero: str) -> bool:
    return str(numero) in apartamentos()


def taxa_da_area(area: str) -> float:
    return float(areas()[area]["taxa"])


def _normalizar_texto(valor: str) -> str:
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFD", str(valor).lower()) if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"[\s_-]+", " ", sem_acento).strip()


def resolver_area(valor: str | None) -> str | None:
    """Converte id ou nome humano ('salão de festas', 'quadra') para o id da área."""
    if not valor:
        return None
    chave = _normalizar_texto(valor)
    parciais: list[str] = []
    for area_id, registro in areas().items():
        nomes = {_normalizar_texto(area_id), _normalizar_texto(registro["nome"])}
        if chave in nomes:
            return area_id
        if any(nome.startswith(chave) or chave.startswith(nome) for nome in nomes):
            parciais.append(area_id)
    if len(set(parciais)) == 1:
        return parciais[0]
    return None
