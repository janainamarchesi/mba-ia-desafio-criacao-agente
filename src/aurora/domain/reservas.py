"""Regras de reserva: validação, exclusividade e códigos irrepetíveis."""

from __future__ import annotations

import re
import secrets
import sqlite3
from datetime import date

from aurora import config
from aurora.domain import db

DATA_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MAX_TENTATIVAS_CODIGO = 10


def data_valida(valor: str) -> bool:
    if not isinstance(valor, str) or not DATA_RE.match(valor):
        return False
    try:
        date.fromisoformat(valor)
        return True
    except ValueError:
        return False


def gerar_codigo() -> str:
    return f"RSV-{secrets.randbelow(90000) + 10000}"


def listar_reservas(apartamento: str) -> list[dict]:
    conn = db.connect()
    try:
        linhas = conn.execute(
            "SELECT codigo, area, data FROM reservas "
            "WHERE apartamento = ? AND ativa = 1 ORDER BY data, codigo",
            (apartamento,),
        ).fetchall()
    finally:
        conn.close()
    return [{"codigo": r["codigo"], "area": r["area"], "data": r["data"]} for r in linhas]


def disponivel(area: str, data: str) -> bool:
    """Só revela livre/ocupada; nunca de quem é a reserva."""
    conn = db.connect()
    try:
        linha = conn.execute(
            "SELECT 1 FROM reservas WHERE area = ? AND data = ? AND ativa = 1",
            (area, data),
        ).fetchone()
    finally:
        conn.close()
    return linha is None


def _erro(codigo: str) -> dict:
    return {"status": "erro", "codigo": codigo}


def criar_reserva(apartamento: str, area: str, data: str) -> dict:
    if area not in config.areas():
        return _erro("AURORA_AREA_INVALIDA")
    if not data_valida(data):
        return _erro("AURORA_DATA_INVALIDA")

    taxa = config.taxa_da_area(area)
    conn = db.connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        codigo = None
        for _ in range(MAX_TENTATIVAS_CODIGO):
            candidato = gerar_codigo()
            try:
                conn.execute(
                    "INSERT INTO codigos_emitidos (codigo, criado_em) VALUES (?, ?)",
                    (candidato, db.agora()),
                )
                codigo = candidato
                break
            except sqlite3.IntegrityError:
                continue
        if codigo is None:
            conn.execute("ROLLBACK")
            return _erro("AURORA_CODIGO_INDISPONIVEL")

        try:
            conn.execute(
                "INSERT INTO reservas (codigo, apartamento, area, data, ativa, taxa, criada_em) "
                "VALUES (?, ?, ?, ?, 1, ?, ?)",
                (codigo, apartamento, area, data, taxa, db.agora()),
            )
        except sqlite3.IntegrityError:
            conn.execute("ROLLBACK")
            return {"status": "conflito", "codigo": "AURORA_CONFLITO_AGENDA"}

        conn.execute("COMMIT")
        return {
            "status": "reservada",
            "codigo": codigo,
            "area": area,
            "data": data,
            "taxa": taxa,
            "cobranca": taxa > 0,
        }
    except Exception:
        try:
            conn.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        raise
    finally:
        conn.close()


def cancelar_reserva(apartamento: str, area: str, data: str) -> dict:
    if area not in config.areas():
        return _erro("AURORA_AREA_INVALIDA")
    if not data_valida(data):
        return _erro("AURORA_DATA_INVALIDA")

    conn = db.connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        cursor = conn.execute(
            "UPDATE reservas SET ativa = 0 "
            "WHERE apartamento = ? AND area = ? AND data = ? AND ativa = 1",
            (apartamento, area, data),
        )
        if cursor.rowcount == 0:
            conn.execute("COMMIT")
            return {"status": "nao_encontrada"}
        conn.execute("COMMIT")
        return {"status": "cancelada", "area": area, "data": data}
    except Exception:
        try:
            conn.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        raise
    finally:
        conn.close()
