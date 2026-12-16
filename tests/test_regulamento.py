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


def test_texto_do_artigo_nao_carrega_titulo_de_capitulo() -> None:
    for artigo in regulamento.artigos():
        assert "## Capítulo" not in artigo.texto
        assert "Capítulo IV" not in artigo.texto


def test_artigo_20_nao_engole_o_capitulo_da_piscina() -> None:
    artigo_20 = next(a for a in regulamento.artigos() if a.numero == 20)
    assert "sinos de vento" in artigo_20.texto.lower()
    assert "piscina" not in artigo_20.texto.lower()


def test_busca_fica_restrita_ao_capitulo_mais_relevante() -> None:
    resultado = regulamento.buscar("piscina aos domingos")
    numeros = [a["numero"] for a in resultado["artigos"]]
    capitulos = {a.capitulo for a in regulamento.artigos() if a.numero in numeros}
    assert capitulos == {"Capítulo IV: Piscina"}

    ruido = regulamento.buscar("sinos de vento e ruído contínuo")
    numeros_ruido = [a["numero"] for a in ruido["artigos"]]
    capitulos_ruido = {a.capitulo for a in regulamento.artigos() if a.numero in numeros_ruido}
    assert capitulos_ruido == {"Capítulo III: Silêncio e boa convivência"}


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
