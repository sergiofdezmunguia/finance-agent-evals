"""Soluciones de referencia de las evals de capacidad.

Ejecuta la `reference` de cada tarea contra el servidor MCP de Personal OS (las mismas
herramientas de solo lectura que el agente) sobre la base «v2» y guarda las respuestas en
`tests/data/reference_answers_v2.json`. Así:

- se demuestra que cada tarea es resoluble con las herramientas del agente;
- la CI (sin Personal OS ni API) comprueba que los correctores aprueban esas respuestas y
  suspenden las trampas.

    uv run python -m finance_agent.evaluation.references          # regenera el fichero
"""

from __future__ import annotations

import asyncio
import dataclasses
import json
import os
from pathlib import Path
from typing import Any

from finance_agent import sandbox, synthetic
from finance_agent.evaluation import capability

FIXTURE = sandbox.PROJECT_ROOT / "tests" / "data" / "reference_answers_v2.json"


def make_call(root: Path):
    """`call(name, **args)` contra la base de `root`, en proceso (sin modelo)."""
    from finance_agent import pos_server

    env = sandbox.env_for(root)
    for k in ("POS_DATA_DIR", "POS_CONFIG_DIR", "FINANCE_AGENT_SANDBOX_ROOT"):
        if k in env:
            os.environ[k] = env[k]
    server = pos_server.build()

    def call(name: str, **args: Any) -> dict[str, Any]:
        res = asyncio.run(server.call_tool(name, args))
        assert not res.is_error, res
        return res.structured_content

    return call


def run_references(root: Path) -> dict[str, dict[str, Any]]:
    call = make_call(root)
    return {t.id: dataclasses.asdict(t.reference(call)) for t in capability.TASKS}


def main() -> None:
    root = synthetic.ROOTS["v2"]
    if not (root / "data" / "pos.db").exists():
        synthetic.build(root, "v2")
    refs = run_references(root)
    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE.write_text(json.dumps(refs, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(refs)} respuestas de referencia → {FIXTURE}")


if __name__ == "__main__":
    main()
