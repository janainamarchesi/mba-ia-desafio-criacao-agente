"""Regras de reserva: validação, exclusividade e códigos irrepetíveis."""

from __future__ import annotations

import secrets
import sqlite3
from datetime import date, datetime

from aurora import config
from aurora.domain import db

MAX_TENTATIVAS_CODIGO = 10
FORMATOS_DATA = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y")


def normalizar_data(valor: str | None) -> str | None:
    """Aceita AAAA-MM-DD e formatos usuais (DD/MM/AAAA) e devolve ISO."""
    if not isinstance(valor, str):
        return None
    texto = valor.strip()
    for formato in FORMATOS_DATA:
        try:
            return datetime.strptime(texto, formato).date().isoformat()
        except ValueError:
            continue
    return None


def data_valida(valor: str) -> bool:
    return normalizar_data(valor) is not None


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
    data = normalizar_data(data)
    if data is None:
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
    data = normalizar_data(data)
    if data is None:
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
