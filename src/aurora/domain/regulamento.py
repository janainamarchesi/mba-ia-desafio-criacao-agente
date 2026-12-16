"""Consulta ao regulamento por artigo — nunca o texto inteiro."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache

from aurora import config

ARTIGO_RE = re.compile(r"\*\*Art\.\s*(\d+)[ºo.]?\*\*")
CAPITULO_RE = re.compile(r"^##\s+(.+)$", re.MULTILINE)
MAX_ARTIGOS = 2
MAX_CARACTERES = 1200
STOPWORDS = {
    "que", "para", "qual", "quais", "como", "onde", "quando", "horas", "hora",
    "dia", "dias", "funciona", "funcionam", "pode", "posso", "sobre", "the",
}


@dataclass(frozen=True)
class Artigo:
    numero: int
    capitulo: str
    texto: str


def _normalizar(texto: str) -> str:
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn"
    )
    return sem_acento


def _termos(consulta: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+", _normalizar(consulta))
    return [t for t in tokens if len(t) >= 3 and t not in STOPWORDS]


@lru_cache(maxsize=1)
def artigos() -> tuple[Artigo, ...]:
    texto = (config.DADOS_DIR / "regulamento.md").read_text(encoding="utf-8")
    capitulos = [(m.start(), m.group(1).strip()) for m in CAPITULO_RE.finditer(texto)]
    marcas = list(ARTIGO_RE.finditer(texto))
    resultado: list[Artigo] = []
    for indice, marca in enumerate(marcas):
        inicio = marca.end()
        fim = marcas[indice + 1].start() if indice + 1 < len(marcas) else len(texto)
        # O artigo termina no próximo título de capítulo, mesmo sem novo artigo:
        # sem isso, o último artigo de um capítulo carrega o título do seguinte.
        for posicao, _titulo in capitulos:
            if marca.start() < posicao < fim:
                fim = posicao
                break
        capitulo = ""
        for posicao, titulo in capitulos:
            if posicao < marca.start():
                capitulo = titulo
        corpo = texto[inicio:fim].strip()
        resultado.append(Artigo(numero=int(marca.group(1)), capitulo=capitulo, texto=corpo))
    return tuple(resultado)


def buscar(consulta: str) -> dict:
    termos = _termos(consulta)
    if not termos:
        return {"encontrado": False}

    por_capitulo: dict[str, list[tuple[int, Artigo]]] = {}
    for artigo in artigos():
        alvo = _normalizar(artigo.texto)
        pontos = sum(1 for termo in set(termos) if termo in alvo)
        if pontos:
            por_capitulo.setdefault(artigo.capitulo, []).append((pontos, artigo))

    if not por_capitulo:
        return {"encontrado": False}

    # Só o capítulo mais relevante responde: completar a lista com artigos de
    # outro capítulo levaria trecho de outro assunto para os eventos da sessão.
    def relevancia(itens: list[tuple[int, Artigo]]) -> tuple[int, int]:
        return (max(p for p, _ in itens), sum(p for p, _ in itens))

    capitulo_escolhido = max(por_capitulo, key=lambda chave: relevancia(por_capitulo[chave]))
    pontuados = sorted(por_capitulo[capitulo_escolhido], key=lambda item: (-item[0], item[1].numero))
    selecionados = pontuados[:MAX_ARTIGOS]
    return {
        "encontrado": True,
        "artigos": [
            {"numero": artigo.numero, "texto": artigo.texto[:MAX_CARACTERES]}
            for _, artigo in selecionados
        ],
    }
