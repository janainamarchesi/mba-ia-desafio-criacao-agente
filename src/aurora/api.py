"""API HTTP do assistente do Residencial Aurora."""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from google.genai import types
from pydantic import BaseModel, Field

from aurora import config
from aurora.domain import db, reservas as dominio_reservas, visitantes as dominio_visitantes
from aurora.runner import criar_runner, criar_session_service

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("aurora")

USER_ID = "morador"
_locks: dict[str, asyncio.Lock] = {}


def _lock_da_sessao(session_id: str) -> asyncio.Lock:
    lock = _locks.get(session_id)
    if lock is None:
        lock = asyncio.Lock()
        _locks[session_id] = lock
    return lock


class SessaoIn(BaseModel):
    apartamento: str = Field(min_length=1)


class MensagemIn(BaseModel):
    texto: str = Field(min_length=1)


class ConfirmacaoIn(BaseModel):
    id: str
    confirmado: bool = False


def _erro(status: int, codigo: str, mensagem: str, invocation_id: str | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={
            "erro": {
                "codigo": codigo,
                "mensagem": mensagem,
                "invocation_id": invocation_id,
            }
        },
    )


async def _sessao(request: Request, session_id: str):
    return await request.app.state.sessions.get_session(
        app_name=config.APP_NAME, user_id=USER_ID, session_id=session_id
    )


def _pendentes(eventos: list[Any]) -> list[dict[str, Any]]:
    """Deriva confirmações pendentes: chamada sem FunctionResponse correspondente."""
    pendentes: dict[str, dict[str, Any]] = {}
    for evento in eventos:
        for chamada in evento.get_function_calls() or []:
            if chamada.name != "adk_request_confirmation":
                continue
            args = chamada.args or {}
            original = args.get("originalFunctionCall") or {}
            detalhes = dict(original.get("args") or {})
            # Canoniza o que o modelo pode variar: nome da área e formato da data.
            if "area" in detalhes:
                detalhes["area"] = config.resolver_area(detalhes["area"]) or detalhes["area"]
            if "data" in detalhes:
                detalhes["data"] = dominio_reservas.normalizar_data(detalhes["data"]) or detalhes["data"]
            pendentes[chamada.id] = {
                "id": chamada.id,
                "acao": original.get("name", ""),
                "detalhes": detalhes,
            }
        for resposta in evento.get_function_responses() or []:
            if resposta.name == "adk_request_confirmation":
                pendentes.pop(resposta.id, None)

    # O modelo pode pedir a mesma ação duas vezes no mesmo turno. Só a chamada
    # mais recente é retomável pelo ADK; expor a antiga faria a aprovação não
    # executar nada. Mantém-se uma pendência por ação + detalhes.
    ativas: dict[tuple[str, str], dict[str, Any]] = {}
    for item in pendentes.values():
        chave = (item["acao"], json.dumps(item["detalhes"], sort_keys=True))
        ativas[chave] = item
    return list(ativas.values())


async def _rodar(request: Request, session_id: str, mensagem: types.Content) -> tuple[str, str | None]:
    """Executa um turno e devolve somente o texto produzido nesta invocação.

    Um turno que não produz nenhum evento de agente (sem texto, sem tool, sem
    confirmação) é repetido uma vez: o modelo ocasionalmente devolve uma
    resposta vazia e o turno não pode "passar" sem ter acontecido nada.
    """
    runner = request.app.state.runner
    textos: list[str] = []
    invocation_id: str | None = None

    for tentativa in range(2):
        produziu_evento = False
        async for evento in runner.run_async(
            user_id=USER_ID, session_id=session_id, new_message=mensagem
        ):
            if getattr(evento, "invocation_id", None):
                invocation_id = evento.invocation_id
            if evento.author != "user" and evento.content:
                produziu_evento = True
                for parte in evento.content.parts or []:
                    if getattr(parte, "text", None) and not getattr(parte, "thought", False):
                        textos.append(parte.text)
        if produziu_evento:
            break
        logger.warning("turno_vazio session_id=%s tentativa=%s", session_id, tentativa + 1)

    return "".join(textos).strip(), invocation_id


async def _corpo_da_sessao(request: Request, session_id: str, resposta: str) -> dict[str, Any]:
    sessao = await _sessao(request, session_id)
    eventos = list(sessao.events) if sessao else []
    return {
        "resposta": resposta,
        "confirmacoes_pendentes": _pendentes(eventos),
    }


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    db.init_db()
    service = criar_session_service()
    app.state.sessions = service
    app.state.runner = criar_runner(service)
    try:
        yield
    finally:
        await service.close()


app = FastAPI(title="Assistente Residencial Aurora", lifespan=lifespan)


@app.post("/sessoes", status_code=201)
async def criar_sessao(request: Request, corpo: SessaoIn):
    if not config.apartamento_existe(corpo.apartamento):
        return _erro(422, "AURORA_APARTAMENTO_INVALIDO", "apartamento não encontrado")
    sessao = await request.app.state.sessions.create_session(
        app_name=config.APP_NAME,
        user_id=USER_ID,
        session_id=str(uuid.uuid4()),
        state={"apartamento": corpo.apartamento},
    )
    logger.info("sessao_criada session_id=%s apartamento=%s", sessao.id, corpo.apartamento)
    return {"session_id": sessao.id}


@app.post("/sessoes/{session_id}/mensagens")
async def enviar_mensagem(request: Request, session_id: str, corpo: MensagemIn):
    if await _sessao(request, session_id) is None:
        return _erro(404, "AURORA_SESSAO_NAO_ENCONTRADA", "sessão não encontrada")

    mensagem = types.Content(role="user", parts=[types.Part(text=corpo.texto)])
    async with _lock_da_sessao(session_id):
        try:
            resposta, _ = await _rodar(request, session_id, mensagem)
        except Exception:  # noqa: BLE001
            logger.exception("modelo_falhou session_id=%s", session_id)
            return _erro(503, "AURORA_MODELO_INDISPONIVEL", "modelo indisponível")
        return await _corpo_da_sessao(request, session_id, resposta)


@app.post("/sessoes/{session_id}/confirmacoes")
async def responder_confirmacao(request: Request, session_id: str, corpo: ConfirmacaoIn):
    if await _sessao(request, session_id) is None:
        return _erro(404, "AURORA_SESSAO_NAO_ENCONTRADA", "sessão não encontrada")

    async with _lock_da_sessao(session_id):
        sessao = await _sessao(request, session_id)
        pendentes = {item["id"]: item for item in _pendentes(list(sessao.events))}
        if corpo.id not in pendentes:
            return _erro(
                409,
                "AURORA_CONFIRMACAO_NAO_PENDENTE",
                "não existe confirmação pendente com esse id nesta sessão",
            )

        resposta = types.FunctionResponse(
            id=corpo.id,
            name="adk_request_confirmation",
            response={"confirmed": corpo.confirmado},
        )
        decisao = types.Content(role="user", parts=[types.Part(function_response=resposta)])
        try:
            texto, _ = await _rodar(request, session_id, decisao)
        except Exception:  # noqa: BLE001
            logger.exception("confirmacao_falhou session_id=%s", session_id)
            return _erro(503, "AURORA_MODELO_INDISPONIVEL", "modelo indisponível")
        logger.info(
            "confirmacao_decidida session_id=%s confirmacao_id=%s confirmado=%s",
            session_id,
            corpo.id,
            corpo.confirmado,
        )
        return await _corpo_da_sessao(request, session_id, texto)


@app.get("/sessoes/{session_id}/eventos")
async def listar_eventos(request: Request, session_id: str):
    sessao = await _sessao(request, session_id)
    if sessao is None:
        return _erro(404, "AURORA_SESSAO_NAO_ENCONTRADA", "sessão não encontrada")
    return [evento.model_dump(mode="json", exclude_none=True) for evento in sessao.events]


@app.get("/apartamentos/{apartamento}/reservas")
async def listar_reservas(apartamento: str):
    if not config.apartamento_existe(apartamento):
        return _erro(404, "AURORA_APARTAMENTO_INVALIDO", "apartamento não encontrado")
    return dominio_reservas.listar_reservas(apartamento)


@app.get("/apartamentos/{apartamento}/visitantes")
async def listar_visitantes(apartamento: str):
    if not config.apartamento_existe(apartamento):
        return _erro(404, "AURORA_APARTAMENTO_INVALIDO", "apartamento não encontrado")
    return dominio_visitantes.listar_visitantes(apartamento)


def main() -> None:
    import uvicorn

    uvicorn.run("aurora.api:app", host="127.0.0.1", port=8000, log_level="info")


if __name__ == "__main__":
    main()
