"""Autorizações de visita, sempre restritas ao apartamento da sessão."""

from __future__ import annotations

from aurora.domain import db
from aurora.domain.reservas import normalizar_data


def listar_visitantes(apartamento: str) -> list[dict]:
    conn = db.connect()
    try:
        linhas = conn.execute(
            "SELECT nome, data FROM visitantes WHERE apartamento = ? ORDER BY data, nome",
            (apartamento,),
        ).fetchall()
    finally:
        conn.close()
    return [{"nome": r["nome"], "data": r["data"]} for r in linhas]


def autorizar_visitante(apartamento: str, nome: str, data: str) -> dict:
    if not isinstance(nome, str) or not nome.strip():
        return {"status": "erro", "codigo": "AURORA_NOME_INVALIDO"}
    data = normalizar_data(data)
    if data is None:
        return {"status": "erro", "codigo": "AURORA_DATA_INVALIDA"}

    conn = db.connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            "INSERT INTO visitantes (apartamento, nome, data) VALUES (?, ?, ?)",
            (apartamento, nome.strip(), data),
        )
        conn.execute("COMMIT")
    finally:
        conn.close()
    return {"status": "autorizado", "nome": nome.strip(), "data": data}
