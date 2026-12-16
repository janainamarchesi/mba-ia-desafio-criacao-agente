"""Comando de restauração: devolve o condomínio ao estado dos arquivos de dados."""

from __future__ import annotations

from aurora.domain import db


def main() -> None:
    db.reset_all()
    print("Dados restaurados: reservas, visitantes e sessões voltaram ao estado inicial.")


if __name__ == "__main__":
    main()
