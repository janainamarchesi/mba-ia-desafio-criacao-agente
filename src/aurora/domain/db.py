"""Persistência SQLite do domínio e do estado inicial do condomínio."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from aurora import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reservas (
    codigo TEXT PRIMARY KEY,
    apartamento TEXT NOT NULL,
    area TEXT NOT NULL,
    data TEXT NOT NULL,
    ativa INTEGER NOT NULL DEFAULT 1,
    taxa REAL NOT NULL DEFAULT 0,
    criada_em TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_reserva_ativa
    ON reservas (area, data) WHERE ativa = 1;

CREATE TABLE IF NOT EXISTS visitantes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    apartamento TEXT NOT NULL,
    nome TEXT NOT NULL,
    data TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS codigos_emitidos (
    codigo TEXT PRIMARY KEY,
    criado_em TEXT NOT NULL
);
"""


def agora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    config.VAR_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(
        config.DB_PATH, timeout=5.0, isolation_level=None, check_same_thread=False
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def _seed(conn: sqlite3.Connection) -> None:
    """Grava o estado inicial uma única vez, marcado em `meta`."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        existente = conn.execute(
            "SELECT valor FROM meta WHERE chave = 'seed_v1'"
        ).fetchone()
        if existente:
            conn.execute("COMMIT")
            return

        for reserva in config.reservas_iniciais():
            taxa = config.taxa_da_area(reserva["area"])
            conn.execute(
                "INSERT INTO reservas (codigo, apartamento, area, data, ativa, taxa, criada_em) "
                "VALUES (?, ?, ?, ?, 1, ?, ?)",
                (
                    reserva["codigo"],
                    reserva["apartamento"],
                    reserva["area"],
                    reserva["data"],
                    taxa,
                    agora(),
                ),
            )
            conn.execute(
                "INSERT OR IGNORE INTO codigos_emitidos (codigo, criado_em) VALUES (?, ?)",
                (reserva["codigo"], agora()),
            )

        for visitante in config.visitantes_iniciais():
            conn.execute(
                "INSERT INTO visitantes (apartamento, nome, data) VALUES (?, ?, ?)",
                (visitante["apartamento"], visitante["nome"], visitante["data"]),
            )

        conn.execute("INSERT INTO meta (chave, valor) VALUES ('seed_v1', ?)", (agora(),))
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise


def init_db() -> None:
    config.VAR_DIR.mkdir(parents=True, exist_ok=True)
    conn = connect()
    try:
        conn.executescript(SCHEMA)
        _seed(conn)
    finally:
        conn.close()


def _apagar(caminho: Path) -> None:
    try:
        caminho.unlink(missing_ok=True)
    except PermissionError:
        # Em teste, o serviço de sessão pode ainda manter o arquivo aberto neste
        # processo. A restauração real roda em processo próprio e não cai aqui.
        pass


def reset_all() -> None:
    """Restaura o estado inicial: apaga domínio e sessões e re-semeia."""
    for suffix in ("", "-wal", "-shm"):
        _apagar(Path(f"{config.DB_PATH}{suffix}"))
        _apagar(Path(f"{config.SESSIONS_DB_PATH}{suffix}"))
    init_db()
