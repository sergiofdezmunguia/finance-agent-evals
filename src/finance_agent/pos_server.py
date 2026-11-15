"""Lanza el servidor MCP de Personal OS (stdio) contra la base sintética, con el reloj fijado.

Es el mismo `build_server` que `uv run pos-mcp`, sin modificar Personal OS: solo se le inyecta
un `open_app` con `FixedClock` para que «hoy» sea el de la base sintética y la evaluación sea
reproducible. Antes de arrancar comprueba que el entorno no apunta a datos reales.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime

from finance_agent import sandbox
from finance_agent.synthetic import TODAY


def fixed_now(today: str = TODAY) -> datetime:
    y, m, d = map(int, today.split("-"))
    return datetime(y, m, d, 12, 0, tzinfo=UTC)


def build(today: str = TODAY):
    sandbox.check(os.environ)  # antes de importar nada que abra la base
    from personal_os import bootstrap
    from personal_os.core.clock import FixedClock
    from personal_os.mcp_server.server import build_server

    clock = FixedClock(fixed_now(today))
    return build_server(open_app=lambda: bootstrap.open_app(clock=clock))


def main() -> None:
    build(os.environ.get("FINANCE_AGENT_TODAY", TODAY)).run("stdio")


if __name__ == "__main__":
    main()
