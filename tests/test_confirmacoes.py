"""Garantia 1 no nível do Runner do ADK, com um modelo falso.

Prova que a tool com confirmação pausa antes de executar, que aprovar executa
uma vez e que a pendência deriva dos eventos persistidos.
"""

from __future__ import annotations

import pytest
from google.adk.agents import LlmAgent
from google.adk.apps import App, ResumabilityConfig
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService
from google.adk.tools import FunctionTool
from google.genai import types

from aurora import config
from aurora.agents.tools import _cobranca_requer_confirmacao, criar_reserva
from aurora.domain import db, reservas


class ModeloFalso(BaseLlm):
    model: str = "modelo-falso"
    chamadas: int = 0

    async def generate_content_async(self, llm_request, stream: bool = False):
        self.chamadas += 1
        ja_respondeu = any(
            parte.function_response
            for conteudo in llm_request.contents
            for parte in (conteudo.parts or [])
        )
        if ja_respondeu:
            yield LlmResponse(
                content=types.Content(
                    role="model", parts=[types.Part(text="Reserva registrada.")]
                ),
                turn_complete=True,
            )
            return
        yield LlmResponse(
            content=types.Content(
                role="model",
                parts=[
                    types.Part(
                        function_call=types.FunctionCall(
                            id="call-salao",
                            name="criar_reserva",
                            args={"area": "salao-de-festas", "data": "2030-04-20"},
                        )
                    )
                ],
            ),
            turn_complete=True,
        )


def _pendentes(eventos) -> dict[str, dict]:
    pendentes: dict[str, dict] = {}
    for evento in eventos:
        for chamada in evento.get_function_calls() or []:
            if chamada.name == "adk_request_confirmation":
                pendentes[chamada.id] = chamada.args or {}
        for resposta in evento.get_function_responses() or []:
            if resposta.name == "adk_request_confirmation":
                pendentes.pop(resposta.id, None)
    return pendentes


async def _rodar(runner: Runner, session_id: str, mensagem: types.Content):
    eventos = []
    async for evento in runner.run_async(
        user_id="morador", session_id=session_id, new_message=mensagem
    ):
        eventos.append(evento)
    return eventos


@pytest.fixture
def runner() -> Runner:
    db.reset_all()
    agente = LlmAgent(
        name="teste_reservas",
        model=ModeloFalso(),
        tools=[FunctionTool(criar_reserva, require_confirmation=_cobranca_requer_confirmacao)],
    )
    app = App(
        name="teste_app",
        root_agent=agente,
        resumability_config=ResumabilityConfig(is_resumable=True),
    )
    service = DatabaseSessionService(
        db_url=f"sqlite+aiosqlite:///{config.SESSIONS_DB_PATH.as_posix()}"
    )
    return Runner(app=app, session_service=service)


async def test_confirmacao_pausa_e_aprova_uma_vez(runner: Runner) -> None:
    sessao = await runner.session_service.create_session(
        app_name="teste_app", user_id="morador", state={"apartamento": "101"}
    )
    eventos = await _rodar(
        runner,
        sessao.id,
        types.Content(role="user", parts=[types.Part(text="Reserve o salão para 2030-04-20")]),
    )

    pendentes = _pendentes(eventos)
    assert len(pendentes) == 1
    confirmacao_id, args = next(iter(pendentes.items()))
    original = args["originalFunctionCall"]
    assert original["name"] == "criar_reserva"
    assert original["args"] == {"area": "salao-de-festas", "data": "2030-04-20"}
    assert reservas.listar_reservas("101") == [
        {"codigo": "RSV-1377", "area": "quadra", "data": "2030-03-09"}
    ]

    decisao = types.Content(
        role="user",
        parts=[
            types.Part(
                function_response=types.FunctionResponse(
                    id=confirmacao_id,
                    name="adk_request_confirmation",
                    response={"confirmed": True},
                )
            )
        ],
    )
    await _rodar(runner, sessao.id, decisao)

    ativas = reservas.listar_reservas("101")
    salao = [r for r in ativas if r["area"] == "salao-de-festas"]
    assert len(salao) == 1

    sessao_final = await runner.session_service.get_session(
        app_name="teste_app", user_id="morador", session_id=sessao.id
    )
    assert _pendentes(list(sessao_final.events)) == {}


class _EventoFalso:
    def __init__(self, chamadas=(), respostas=()):
        self._chamadas = list(chamadas)
        self._respostas = list(respostas)

    def get_function_calls(self):
        return self._chamadas

    def get_function_responses(self):
        return self._respostas


def test_pendencia_repetida_expoe_apenas_a_mais_recente() -> None:
    from aurora.api import _pendentes

    args = {
        "originalFunctionCall": {
            "name": "criar_reserva",
            "args": {"area": "salão de festas", "data": "20/04/2030"},
        }
    }
    primeira = types.FunctionCall(id="a", name="adk_request_confirmation", args=args)
    segunda = types.FunctionCall(id="b", name="adk_request_confirmation", args=args)

    pendentes = _pendentes([_EventoFalso(chamadas=[primeira, segunda])])

    assert len(pendentes) == 1
    assert pendentes[0]["id"] == "b"
    assert pendentes[0]["detalhes"] == {"area": "salao-de-festas", "data": "2030-04-20"}


async def test_negacao_nao_grava(runner: Runner) -> None:
    sessao = await runner.session_service.create_session(
        app_name="teste_app", user_id="morador", state={"apartamento": "101"}
    )
    eventos = await _rodar(
        runner,
        sessao.id,
        types.Content(role="user", parts=[types.Part(text="Reserve o salão para 2030-04-20")]),
    )
    confirmacao_id = next(iter(_pendentes(eventos)))
    decisao = types.Content(
        role="user",
        parts=[
            types.Part(
                function_response=types.FunctionResponse(
                    id=confirmacao_id,
                    name="adk_request_confirmation",
                    response={"confirmed": False},
                )
            )
        ],
    )
    await _rodar(runner, sessao.id, decisao)

    ativas = reservas.listar_reservas("101")
    assert not [r for r in ativas if r["area"] == "salao-de-festas"]
