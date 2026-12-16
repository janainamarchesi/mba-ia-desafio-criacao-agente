"""Regras de domínio: seed, exclusividade, códigos e isolamento."""

from __future__ import annotations

import threading

from aurora import config
from aurora.domain import db, reservas


def setup_function() -> None:
    db.reset_all()


def test_seed_preserva_estado_inicial() -> None:
    assert reservas.listar_reservas("101") == [
        {"codigo": "RSV-1377", "area": "quadra", "data": "2030-03-09"}
    ]
    assert reservas.listar_reservas("302") == [
        {"codigo": "RSV-4821", "area": "salao-de-festas", "data": "2030-03-16"}
    ]


def test_area_com_taxa_gera_cobranca_e_sem_taxa_nao() -> None:
    salao = reservas.criar_reserva("101", "salao-de-festas", "2030-04-20")
    quadra = reservas.criar_reserva("101", "quadra", "2030-04-06")
    assert salao["status"] == "reservada" and salao["taxa"] == 150.0 and salao["cobranca"]
    assert quadra["status"] == "reservada" and quadra["taxa"] == 0 and not quadra["cobranca"]


def test_exclusividade_uma_reserva_por_area_e_data() -> None:
    assert reservas.criar_reserva("101", "salao-de-festas", "2030-04-20")["status"] == "reservada"
    segundo = reservas.criar_reserva("201", "salao-de-festas", "2030-04-20")
    assert segundo == {"status": "conflito", "codigo": "AURORA_CONFLITO_AGENDA"}


def test_cancelamento_libera_data_mas_codigo_nao_repete() -> None:
    primeira = reservas.criar_reserva("101", "quadra", "2030-04-06")
    assert primeira["status"] == "reservada"
    assert reservas.cancelar_reserva("101", "quadra", "2030-04-06")["status"] == "cancelada"
    # a data fica livre
    segunda = reservas.criar_reserva("201", "quadra", "2030-04-06")
    assert segunda["status"] == "reservada"
    assert segunda["codigo"] != primeira["codigo"]
    assert primeira["codigo"] not in {r["codigo"] for r in reservas.listar_reservas("101")}


def test_cancelar_reserva_alheia_nao_muda_nada() -> None:
    resultado = reservas.cancelar_reserva("101", "salao-de-festas", "2030-03-16")
    assert resultado == {"status": "nao_encontrada"}
    assert reservas.listar_reservas("302") == [
        {"codigo": "RSV-4821", "area": "salao-de-festas", "data": "2030-03-16"}
    ]


def test_nome_humano_da_area_vira_id() -> None:
    assert config.resolver_area("salão de festas") == "salao-de-festas"
    assert config.resolver_area("Salão de Festas") == "salao-de-festas"
    assert config.resolver_area("salao_festas") is None
    assert config.resolver_area("quadra") == "quadra"
    assert config.resolver_area("Quadra poliesportiva") == "quadra"
    assert config.resolver_area("churrasqueira") == "churrasqueira"
    assert config.resolver_area("piscina") is None


def test_data_brasileira_normaliza_para_iso() -> None:
    assert reservas.normalizar_data("20/04/2030") == "2030-04-20"
    assert reservas.normalizar_data("2030-04-20") == "2030-04-20"
    assert reservas.normalizar_data("20-04-2030") == "2030-04-20"
    assert reservas.normalizar_data("31/02/2030") is None
    resultado = reservas.criar_reserva("101", "quadra", "06/04/2030")
    assert resultado["status"] == "reservada" and resultado["data"] == "2030-04-06"


def test_area_e_data_invalidas() -> None:
    assert reservas.criar_reserva("101", "piscina", "2030-04-20")["codigo"] == "AURORA_AREA_INVALIDA"
    assert reservas.criar_reserva("101", "quadra", "31/02/2030")["codigo"] == "AURORA_DATA_INVALIDA"


def test_disponibilidade_nao_revela_dono() -> None:
    assert reservas.disponivel("salao-de-festas", "2030-03-16") is False
    assert reservas.disponivel("salao-de-festas", "2030-04-20") is True


def test_corrida_entre_threads_gera_exatamente_uma_reserva() -> None:
    resultados: list[dict] = []
    barreira = threading.Barrier(2)

    def tentar(apartamento: str) -> None:
        barreira.wait()
        resultados.append(reservas.criar_reserva(apartamento, "salao-de-festas", "2030-05-11"))

    threads = [threading.Thread(target=tentar, args=(ap,)) for ap in ("101", "201")]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    vencedoras = [r for r in resultados if r["status"] == "reservada"]
    assert len(vencedoras) == 1
    ativas = reservas.listar_reservas("101") + reservas.listar_reservas("201")
    assert len([r for r in ativas if r["area"] == "salao-de-festas" and r["data"] == "2030-05-11"]) == 1


def test_codigos_novos_nao_colidem_com_os_iniciais() -> None:
    iniciais = {r["codigo"] for r in config.reservas_iniciais()}
    novos = set()
    for numero in range(20):
        resultado = reservas.criar_reserva("102", "quadra", f"2031-01-{numero + 1:02d}")
        assert resultado["status"] == "reservada"
        novos.add(resultado["codigo"])
    assert novos.isdisjoint(iniciais)
