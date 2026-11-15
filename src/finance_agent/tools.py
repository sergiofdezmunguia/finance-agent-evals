"""Herramientas propias del agente (en proceso, vía `create_sdk_mcp_server`).

- `calc`: aritmética exacta (Decimal) para sumar, restar o comparar importes. El modelo no
  suma de cabeza: si una cifra sale de una cuenta, sale de aquí y queda en el registro.
- `read_note`: notas de dominio en `context/*.md`, cargadas solo cuando hacen falta (el
  prompt de sistema solo lleva sus nombres; patrón «contexto en ficheros» del workshop).
"""

from __future__ import annotations

import ast
import operator
from decimal import Decimal, DivisionByZero, InvalidOperation
from pathlib import Path
from typing import Any

from claude_agent_sdk import create_sdk_mcp_server, tool

CONTEXT_DIR = Path(__file__).resolve().parent / "context"
SERVER_NAME = "fa"

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
MAX_LEN = 2000


class CalcError(ValueError):
    pass


def evaluate(expression: str) -> Decimal:
    """Evalúa + - * / y paréntesis sobre números decimales. Nada más (ni nombres ni
    llamadas): no es `eval`."""
    if len(expression) > MAX_LEN:
        raise CalcError("Expresión demasiado larga")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise CalcError(f"Expresión no válida: {exc.msg}") from exc

    def ev(node: ast.AST) -> Decimal:
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return Decimal(str(node.value))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub | ast.UAdd):
            v = ev(node.operand)
            return -v if isinstance(node.op, ast.USub) else v
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.left), ev(node.right))
        raise CalcError("Solo se admiten números, + - * / y paréntesis")

    try:
        return ev(tree)
    except (DivisionByZero, InvalidOperation) as exc:
        raise CalcError("División por cero u operación no válida") from exc


def list_notes() -> list[str]:
    return sorted(p.stem for p in CONTEXT_DIR.glob("*.md"))


def read_note_text(name: str) -> str:
    if name not in list_notes():  # también impide rutas («../»)
        raise KeyError(f"No existe la nota «{name}». Disponibles: {', '.join(list_notes())}")
    return (CONTEXT_DIR / f"{name}.md").read_text(encoding="utf-8")


def _text(value: str, *, error: bool = False) -> dict[str, Any]:
    out: dict[str, Any] = {"content": [{"type": "text", "text": value}]}
    if error:
        out["is_error"] = True
    return out


@tool(
    "calc",
    "Calcula una expresión aritmética exacta con números decimales: + - * / y paréntesis "
    "con punto decimal (p. ej. «-61.10 - 45.30 + 12» o «(4490 - 3990) / 100»). Úsala para TODA suma, resta o "
    "diferencia que vayas a dar como cifra. Devuelve el resultado exacto.",
    {"expression": str},
    annotations=None,
)
async def calc(args: dict[str, Any]) -> dict[str, Any]:
    try:
        value = evaluate(str(args.get("expression", "")))
    except CalcError as exc:
        return _text(str(exc), error=True)
    return _text(f"{args.get('expression')} = {value.normalize():f}")


@tool(
    "read_note",
    "Lee una nota de contexto del dominio (definiciones, cómo verificar cifras). Nombres "
    "disponibles en el prompt de sistema.",
    {"name": str},
)
async def read_note(args: dict[str, Any]) -> dict[str, Any]:
    try:
        return _text(read_note_text(str(args.get("name", ""))))
    except KeyError as exc:
        return _text(str(exc.args[0]), error=True)


def server():
    return create_sdk_mcp_server(SERVER_NAME, tools=[calc, read_note])


TOOL_NAMES = [f"mcp__{SERVER_NAME}__calc", f"mcp__{SERVER_NAME}__read_note"]
