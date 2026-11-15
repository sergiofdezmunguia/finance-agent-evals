from __future__ import annotations

from decimal import Decimal

import pytest

from finance_agent import tools


@pytest.mark.parametrize(
    ("expr", "value"),
    [
        ("-61.10 - 45.30 + 12", Decimal("-94.40")),
        ("(4490 - 3990) / 100", Decimal("5")),
        ("0.1 + 0.2", Decimal("0.3")),  # exacto, no coma flotante
        ("-(2 * 3)", Decimal("-6")),
    ],
)
def test_calc_is_exact(expr, value):
    assert tools.evaluate(expr) == value


@pytest.mark.parametrize(
    "expr", ["__import__('os')", "open('x')", "2 ** 100000", "a + 1", "1 / 0", "'a' * 3", "1,5"]
)
def test_calc_rejects_anything_but_arithmetic(expr):
    with pytest.raises(tools.CalcError):
        tools.evaluate(expr)


async def test_calc_tool_reports_errors():
    out = await tools.calc.handler({"expression": "import os"})
    assert out["is_error"] is True
    ok = await tools.calc.handler({"expression": "1.5 + 1.5"})
    assert ok["content"][0]["text"].endswith("= 3")


def test_notes_are_listed_and_readable():
    assert {"glosario", "verificacion", "inversiones"} <= set(tools.list_notes())
    assert "céntimos" in tools.read_note_text("glosario")


@pytest.mark.parametrize("name", ["../agent", "/etc/passwd", "glosario.md", ""])
def test_read_note_rejects_paths(name):
    with pytest.raises(KeyError):
        tools.read_note_text(name)
