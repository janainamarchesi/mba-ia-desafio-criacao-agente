"""Garantia 4: consulta por artigo, sem carregar o regulamento."""

from __future__ import annotations

from aurora.domain import regulamento


def test_piscina_domingo_traz_fechamento() -> None:
    resultado = regulamento.buscar("Até que horas a piscina funciona aos domingos?")
    assert resultado["encontrado"] is True
    textos = " ".join(a["texto"] for a in resultado["artigos"])
    assert "20h" in textos
    assert 22 in [a["numero"] for a in resultado["artigos"]]


def test_nao_devolve_capitulos_alheios() -> None:
    resultado = regulamento.buscar("piscina aos domingos")
    assert len(resultado["artigos"]) <= 2
    for artigo in resultado["artigos"]:
        alvo = artigo["texto"].lower()
        assert "piscina" in alvo or "domingo" in alvo


def test_consulta_sem_termo_util_nao_encontra() -> None:
    assert regulamento.buscar("qual é o horário?") == {"encontrado": False}


def test_texto_do_regulamento_nao_esta_nas_instrucoes() -> None:
    from aurora.agents import regulamento as agente_regulamento
    from aurora.agents import root

    for instrucao in (
        agente_regulamento.INSTRUCAO,
        root.INSTRUCAO,
    ):
        assert "Art. 22" not in instrucao
        assert "9h às 20h" not in instrucao
