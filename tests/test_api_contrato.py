"""Contrato HTTP e rotas de verificação, sem chamadas ao modelo."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from aurora.api import app
from aurora.domain import db


@pytest.fixture
def cliente():
    db.reset_all()
    with TestClient(app) as c:
        yield c


def test_estado_inicial_nas_rotas_de_verificacao(cliente: TestClient) -> None:
    assert cliente.get("/apartamentos/101/reservas").json() == [
        {"codigo": "RSV-1377", "area": "quadra", "data": "2030-03-09"}
    ]
    assert cliente.get("/apartamentos/302/visitantes").json() == [
        {"nome": "Marina Duarte", "data": "2030-03-16"}
    ]


def test_criar_sessao_e_404(cliente: TestClient) -> None:
    resposta = cliente.post("/sessoes", json={"apartamento": "101"})
    assert resposta.status_code == 201
    assert set(resposta.json()) == {"session_id"}

    assert cliente.get("/sessoes/inexistente/eventos").status_code == 404
    assert cliente.post("/sessoes/inexistente/mensagens", json={"texto": "oi"}).status_code == 404
    assert cliente.post(
        "/sessoes/inexistente/confirmacoes", json={"id": "x", "confirmado": True}
    ).status_code == 404


def test_apartamento_invalido(cliente: TestClient) -> None:
    assert cliente.post("/sessoes", json={"apartamento": "999"}).status_code == 422
    assert cliente.get("/apartamentos/999/reservas").status_code == 404
    assert cliente.get("/apartamentos/999/visitantes").status_code == 404


def test_confirmacao_inexistente_recebe_409(cliente: TestClient) -> None:
    sid = cliente.post("/sessoes", json={"apartamento": "101"}).json()["session_id"]
    resposta = cliente.post(
        f"/sessoes/{sid}/confirmacoes", json={"id": "id-inexistente", "confirmado": True}
    )
    assert resposta.status_code == 409
    assert resposta.json()["erro"]["codigo"] == "AURORA_CONFIRMACAO_NAO_PENDENTE"


def test_eventos_de_sessao_nova_estao_vazios(cliente: TestClient) -> None:
    sid = cliente.post("/sessoes", json={"apartamento": "101"}).json()["session_id"]
    resposta = cliente.get(f"/sessoes/{sid}/eventos")
    assert resposta.status_code == 200
    assert resposta.json() == []
