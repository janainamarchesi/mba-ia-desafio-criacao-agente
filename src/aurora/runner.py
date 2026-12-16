"""Montagem do runtime do ADK: App resumível, sessão persistente e Runner."""

from __future__ import annotations

from google.adk.apps import App, ResumabilityConfig
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService

from aurora import config
from aurora.agents.root import agente_principal


def criar_app() -> App:
    return App(
        name=config.APP_NAME,
        root_agent=agente_principal,
        resumability_config=ResumabilityConfig(is_resumable=True),
    )


def criar_session_service() -> DatabaseSessionService:
    url = f"sqlite+aiosqlite:///{config.SESSIONS_DB_PATH.as_posix()}"
    return DatabaseSessionService(db_url=url)


def criar_runner(service: DatabaseSessionService) -> Runner:
    return Runner(app=criar_app(), session_service=service)
