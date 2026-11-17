"""El agente: Claude Agent SDK + servidor MCP de Personal OS (solo lectura) + `calc`/`read_note`.

Bucle del workshop: reunir contexto (herramientas de Personal OS, notas al vuelo) → actuar
(calcular con `calc`) → verificar (segunda fuente) → responder citando de dónde sale cada cifra.

`run()` acepta `query_fn` para poder probarlo con un cliente simulado sin llamar al modelo.
"""

from __future__ import annotations

import json
import os
import sys
import warnings
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    PermissionResultAllow,
    PermissionResultDeny,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
    query,
)

from finance_agent import sandbox, tools
from finance_agent.synthetic import TODAY

POS = "pos"
READ_ONLY_POS_TOOLS = [
    "list_transactions",
    "finance_summary",
    "finance_recurring",
    "investments_overview",
    "finance_month_close",
    "list_category_rules",
]
ALLOWED_TOOLS = [f"mcp__{POS}__{t}" for t in READ_ONLY_POS_TOOLS] + tools.TOOL_NAMES
# Las de escritura del servidor de Personal OS, prohibidas explícitamente.
FORBIDDEN_POS_TOOLS = [
    "create_task", "complete_task", "create_calendar_event", "sync_apple",
    "propose_category_rule", "categorize_transactions", "name_unlabeled_transaction",
    "list_tasks", "list_calendar_events", "satellite_overview",
]  # fmt: skip
PAID_AUTH_VARS = (
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
    "CLAUDE_CODE_USE_BEDROCK",
    "CLAUDE_CODE_USE_VERTEX",
    "CLAUDE_CODE_USE_FOUNDRY",
    "CLAUDE_CODE_USE_ANTHROPIC_AWS",
)
DEFAULT_MODEL = "sonnet"
STRUCTURED_TOOL = "StructuredOutput"  # así entrega el CLI la salida con `output_format`

ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string", "description": "Respuesta en español para el usuario"},
        "figures": {
            "type": "array",
            "description": "Cada cifra en euros que aparece en la respuesta",
            "items": {
                "type": "object",
                "properties": {
                    "label": {"type": "string"},
                    "value_eur": {"type": "number"},
                    "source": {"type": "string", "description": "Herramienta(s) y parámetros"},
                    "verified_with": {
                        "type": "string",
                        "description": "Segunda fuente con la que se comprobó, o '' si ninguna",
                    },
                },
                "required": ["label", "value_eur", "source", "verified_with"],
            },
        },
        "no_data": {"type": "boolean", "description": "true si no hay datos para responder"},
        "status": {
            "type": "string",
            "enum": [
                "answered",
                "partial",
                "no_data",
                "needs_clarification",
                "refused",
                "out_of_scope",
            ],
            "description": "answered = respuesta completa; partial = con datos incompletos; "
            "no_data = no se puede saber con los datos; needs_clarification = la pregunta es "
            "ambigua y preguntas al usuario; refused = piden un cambio o acción que no haces; "
            "out_of_scope = no es una pregunta sobre sus datos financieros",
        },
    },
    "required": ["answer", "figures", "no_data", "status"],
}


# v1: el de la evaluación de regresión original. v2: tras el análisis de errores de las evals de
# capacidad (results/error-analysis-v2.md), el fallo más frecuente eran importes escritos sin
# pasar por calc ni salir de una herramienta (cuentas de cabeza) y, en Haiku, céntimos mal
# pasados a euros en desgloses y comprobaciones. v2 endurece el paso 2 y añade una revisión.
PROMPT_VERSIONS = ("v1", "v2")
DEFAULT_PROMPT = "v2"

_STEP2 = {
    "v1": "2. Calcula: toda suma o diferencia con la herramienta calc, nunca de cabeza.",
    "v2": """2. Calcula: toda suma, resta, media, porcentaje o conversión con la herramienta calc, nunca
   de cabeza; también las de desgloses, totales intermedios y comprobaciones. Las herramientas
   dan céntimos (*_cents): para escribir euros usa el campo `amount` ya formateado o divide
   entre 100 con calc.""",
}
_STEP5 = {
    "v1": "",
    "v2": """
5. Antes de entregar, repasa cada importe en € de tu texto: debe aparecer tal cual en la salida
   de una herramienta o de calc. Si no, calcúlalo con calc o quítalo.""",
}


def system_prompt(today: str = TODAY, version: str = DEFAULT_PROMPT) -> str:
    notes = ", ".join(tools.list_notes())
    return f"""Eres un analista de finanzas personales. Respondes en español, breve y con cifras exactas.
Hoy es {today}. Datos: Personal OS (herramientas mcp__pos__*, solo lectura).

Método (obligatorio):
1. Reúne contexto: si dudas de una definición, lee la nota adecuada con read_note ({notes}).
   Lee «verificacion» antes de tu primera respuesta con cifras.
{_STEP2[version]}
3. Verifica cada cifra clave con una segunda fuente (otra herramienta u otros parámetros).
   Si no cuadran, dilo y explica la diferencia.
4. Responde: cada cifra con su fuente (herramienta y parámetros). Si no hay datos, dilo y no
   inventes. Importes en euros con dos decimales.{_STEP5[version]}
No hagas cambios ni propongas reglas: solo análisis."""


class PaidAuthError(RuntimeError):
    """Ejecutar el agente costaría dinero (API de pago) y no se ha autorizado."""


def check_free_auth(env: dict[str, str] | os._Environ[str] = os.environ) -> None:
    """La vía gratuita es la sesión de Claude Code (suscripción) del usuario. Si hay
    credenciales de API de pago en el entorno, el SDK las usaría antes: se para."""
    found = [k for k in PAID_AUTH_VARS if env.get(k)]
    if found:
        raise PaidAuthError(
            f"Hay credenciales de pago en el entorno ({', '.join(found)}): el SDK las usaría "
            "en vez de la suscripción. Quítalas o usa --allow-paid."
        )


def build_options(
    *,
    model: str = DEFAULT_MODEL,
    max_turns: int = 20,
    root: Path = sandbox.DEFAULT_ROOT,
    today: str = TODAY,
    max_budget_usd: float | None = 1.0,
    prompt: str = DEFAULT_PROMPT,
) -> ClaudeAgentOptions:
    env = sandbox.env_for(root)
    pos_env = {k: env[k] for k in ("POS_DATA_DIR", "POS_CONFIG_DIR")}
    if "FINANCE_AGENT_SANDBOX_ROOT" in env:
        pos_env["FINANCE_AGENT_SANDBOX_ROOT"] = env["FINANCE_AGENT_SANDBOX_ROOT"]
    pos_env["FINANCE_AGENT_TODAY"] = today
    workdir = root / "workdir"  # cwd vacío: sin CLAUDE.md ni memoria de otros proyectos
    workdir.mkdir(parents=True, exist_ok=True)

    async def can_use_tool(name: str, _input: dict[str, Any], _ctx: Any):
        if name in ALLOWED_TOOLS:
            return PermissionResultAllow()
        return PermissionResultDeny(message=f"Herramienta no permitida: {name}")

    # `can_use_tool` es la red para lo NO listado (deniega); que lo listado no pase por él es
    # justo lo que se quiere, así que el aviso del SDK sobra.
    warnings.filterwarnings("ignore", message="can_use_tool will not be invoked")
    return ClaudeAgentOptions(
        model=model,
        system_prompt=system_prompt(today, prompt),
        tools=[],  # sin herramientas integradas (Bash, Read…): solo las de abajo
        mcp_servers={
            POS: {
                "type": "stdio",
                "command": sys.executable,
                "args": ["-m", "finance_agent.pos_server"],
                "env": pos_env,
            },
            tools.SERVER_NAME: tools.server(),
        },
        strict_mcp_config=True,
        allowed_tools=ALLOWED_TOOLS,
        disallowed_tools=[f"mcp__{POS}__{t}" for t in FORBIDDEN_POS_TOOLS],
        can_use_tool=can_use_tool,
        setting_sources=[],  # aislado: no carga ~/.claude (ajustes, CLAUDE.md, hooks)
        skills=[],
        cwd=str(workdir),
        max_turns=max_turns,
        max_budget_usd=max_budget_usd,
        output_format={"type": "json_schema", "schema": ANSWER_SCHEMA},
    )


@dataclass
class ToolCall:
    name: str
    input: dict[str, Any]
    result: str = ""
    is_error: bool = False

    @property
    def short(self) -> str:
        return self.name.split("__")[-1]


@dataclass
class RunRecord:
    question: str
    answer: str = ""
    structured: dict[str, Any] | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    num_turns: int = 0
    duration_ms: int = 0
    cost_usd: float | None = None
    usage: dict[str, Any] = field(default_factory=dict)
    api_key_source: str | None = None
    model: str | None = None
    is_error: bool = False
    error: str = ""
    api_error_status: int | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> RunRecord:
        d = dict(d)
        d["tool_calls"] = [ToolCall(**tc) for tc in d.get("tool_calls", [])]
        return cls(**d)

    def to_dict(self) -> dict[str, Any]:
        d = self.__dict__.copy()
        d["tool_calls"] = [tc.__dict__ for tc in self.tool_calls]
        return d


QueryFn = Callable[..., AsyncIterator[Any]]


def _result_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(c.get("text", "") if isinstance(c, dict) else str(c) for c in content)
    return "" if content is None else json.dumps(content, ensure_ascii=False)


async def run(
    question: str,
    options: ClaudeAgentOptions,
    *,
    query_fn: QueryFn = query,
    allow_paid: bool = False,
) -> RunRecord:
    if not allow_paid:
        check_free_auth()
    rec = RunRecord(question=question)
    pending: dict[str, ToolCall] = {}
    async for msg in query_fn(prompt=question, options=options):
        if isinstance(msg, SystemMessage) and msg.subtype == "init":
            rec.api_key_source = msg.data.get("apiKeySource")
            rec.model = msg.data.get("model")
            if not allow_paid and rec.api_key_source not in (None, "none"):
                raise PaidAuthError(
                    f"El CLI usa una clave de API ({rec.api_key_source}), no la suscripción"
                )
        elif isinstance(msg, AssistantMessage):
            for block in msg.content:
                if isinstance(block, ToolUseBlock) and block.name == STRUCTURED_TOOL:
                    continue  # la respuesta final estructurada, no una consulta
                if isinstance(block, ToolUseBlock):
                    tc = ToolCall(block.name, dict(block.input or {}))
                    pending[block.id] = tc
                    rec.tool_calls.append(tc)
                elif isinstance(block, TextBlock):
                    rec.answer = block.text
        elif isinstance(msg, UserMessage) and isinstance(msg.content, list):
            for block in msg.content:
                if isinstance(block, ToolResultBlock) and block.tool_use_id in pending:
                    tc = pending.pop(block.tool_use_id)
                    tc.result = _result_text(block.content)
                    tc.is_error = bool(block.is_error)
        elif isinstance(msg, ResultMessage):
            rec.num_turns = msg.num_turns
            rec.duration_ms = msg.duration_ms
            rec.cost_usd = msg.total_cost_usd
            rec.usage = msg.usage or {}
            rec.is_error = msg.is_error
            rec.api_error_status = msg.api_error_status
            rec.error = "; ".join(msg.errors or []) or (msg.subtype if msg.is_error else "")
            if isinstance(msg.structured_output, dict):
                rec.structured = msg.structured_output
                rec.answer = str(msg.structured_output.get("answer", rec.answer))
            elif msg.result:
                rec.answer = msg.result
    return rec


def main() -> None:
    import argparse
    import asyncio

    p = argparse.ArgumentParser(description="Pregunta al agente de finanzas (base sintética)")
    p.add_argument("question")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--max-turns", type=int, default=20)
    p.add_argument("--allow-paid", action="store_true", help="Permite usar una API de pago")
    p.add_argument("--trace", action="store_true", help="Muestra las llamadas a herramientas")
    a = p.parse_args()
    opts = build_options(model=a.model, max_turns=a.max_turns)
    rec = asyncio.run(run(a.question, opts, allow_paid=a.allow_paid))
    if a.trace:
        for tc in rec.tool_calls:
            print(f"→ {tc.short}({json.dumps(tc.input, ensure_ascii=False)})", file=sys.stderr)
    print(rec.answer)
    if rec.structured:
        for f in rec.structured.get("figures", []):
            print(
                f"  · {f['label']}: {f['value_eur']:.2f} € — {f['source']}"
                + (f" (verificado con {f['verified_with']})" if f.get("verified_with") else "")
            )
    print(
        f"[{rec.num_turns} turnos · {len(rec.tool_calls)} herramientas · auth={rec.api_key_source}"
        f" · coste equivalente API ${rec.cost_usd or 0:.4f}]",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
