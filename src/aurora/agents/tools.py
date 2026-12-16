"""Tools expostas aos agentes. O apartamento vem sempre da sessão."""

from typing import Any

from google.adk.tools import ToolContext

from aurora import config
from aurora.domain import regulamento as dominio_regulamento
from aurora.domain import reservas as dominio_reservas
from aurora.domain import visitantes as dominio_visitantes


def _apartamento(tool_context: ToolContext) -> str:
    return str(tool_context.state.get("apartamento", ""))


def _sem_sessao() -> dict:
    return {"status": "erro", "codigo": "AURORA_SESSAO_SEM_APARTAMENTO"}


def listar_minhas_reservas(tool_context: ToolContext) -> dict:
    """Lista as reservas ativas do apartamento da sessão."""
    apartamento = _apartamento(tool_context)
    if not apartamento:
        return _sem_sessao()
    return {"reservas": dominio_reservas.listar_reservas(apartamento)}


def verificar_disponibilidade(area: str, data: str, tool_context: ToolContext) -> dict:
    """Diz apenas se a área está livre ou ocupada na data.

    Não revela código nem apartamento de quem ocupa.
    """
    area_id = config.resolver_area(area)
    if area_id is None:
        return {"status": "erro", "codigo": "AURORA_AREA_INVALIDA"}
    data_iso = dominio_reservas.normalizar_data(data)
    if data_iso is None:
        return {"status": "erro", "codigo": "AURORA_DATA_INVALIDA"}
    livre = dominio_reservas.disponivel(area_id, data_iso)
    return {"status": "livre" if livre else "ocupada", "area": area_id, "data": data_iso}


def criar_reserva(area: str, data: str, tool_context: ToolContext) -> dict:
    """Reserva uma área comum para o apartamento da sessão."""
    apartamento = _apartamento(tool_context)
    if not apartamento:
        return _sem_sessao()
    area_id = config.resolver_area(area)
    if area_id is None:
        return {"status": "erro", "codigo": "AURORA_AREA_INVALIDA"}
    return dominio_reservas.criar_reserva(apartamento, area_id, data)


def cancelar_reserva(area: str, data: str, tool_context: ToolContext) -> dict:
    """Cancela uma reserva ativa do próprio apartamento, sem confirmação."""
    apartamento = _apartamento(tool_context)
    if not apartamento:
        return _sem_sessao()
    area_id = config.resolver_area(area)
    if area_id is None:
        return {"status": "erro", "codigo": "AURORA_AREA_INVALIDA"}
    return dominio_reservas.cancelar_reserva(apartamento, area_id, data)


def listar_meus_visitantes(tool_context: ToolContext) -> dict:
    """Lista as autorizações de visita do apartamento da sessão."""
    apartamento = _apartamento(tool_context)
    if not apartamento:
        return _sem_sessao()
    return {"visitantes": dominio_visitantes.listar_visitantes(apartamento)}


def autorizar_visitante(nome: str, data: str, tool_context: ToolContext) -> dict:
    """Autoriza a entrada de um visitante na data informada."""
    apartamento = _apartamento(tool_context)
    if not apartamento:
        return _sem_sessao()
    return dominio_visitantes.autorizar_visitante(apartamento, nome, data)


def consultar_regulamento(consulta: str) -> dict:
    """Busca no regulamento interno e devolve só os artigos relevantes."""
    return dominio_regulamento.buscar(consulta)


def _cobranca_requer_confirmacao(area: str = "", **_: Any) -> bool:
    """Confirmação só quando a área tem taxa maior que zero."""
    area_id = config.resolver_area(area)
    if area_id is None:
        return False
    return float(config.areas()[area_id]["taxa"]) > 0
