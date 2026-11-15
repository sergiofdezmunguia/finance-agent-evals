"""La base sintética importada en Personal OS cuadra con la especificación (truth.py).

Si algo de aquí falla, o el generador o Personal OS cuentan distinto: hay que entenderlo antes
de evaluar al agente con esa pregunta.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from finance_agent import pos_server, sandbox, truth
from finance_agent.evaluation.cases import CASES
from finance_agent.synthetic import ELECTRICITY, MONTHS, SANTANDER, TRADES


@pytest.fixture
def call(pos_env):
    server = pos_server.build()

    def _call(name, **args):
        result = asyncio.run(server.call_tool(name, args))
        assert not result.is_error, result
        return result.structured_content

    return _call


def test_build_writes_only_inside_sandbox(synthetic_root: Path):
    assert (synthetic_root / sandbox.MARKER).exists()
    assert (synthetic_root / "data" / "pos.db").exists()
    for real in sandbox.REAL_DIRS:
        assert not str(synthetic_root.resolve()).startswith(str(real))


def test_no_real_identifiers_in_spec():
    for m in SANTANDER:
        assert "XXXXXXXX9999" in m.description or "Tarjeta" not in m.description
    assert all(t.isin.startswith("XF000FAKE") for t in TRADES)


@pytest.mark.parametrize("month", MONTHS)
def test_month_totals_match(call, month):
    s = call("finance_summary", month=month)
    assert -(s["expense_cents"] + s["uncategorized_cents"]) == truth.expense_total(month)
    assert s["income_cents"] == truth.income_total(month)
    assert s["net_cents"] == truth.net(month)
    pos_parents = {c["slug"]: -c["total_cents"] for c in s["by_category"]
                   if c["kind"] == "expense"}  # fmt: skip
    assert pos_parents == truth.by_parent(month)


def test_uncategorized_october(call):
    txs = call("list_transactions", month="2026-10", uncategorized=True)["transactions"]
    assert sorted(t["amount_cents"] for t in txs) == sorted(
        m.cents for m in truth.uncategorized("2026-10")
    )


def test_recurring_rises_and_duplicate(call):
    rec = call("finance_recurring")
    rises = {r["merchant"].split()[0].lower(): (r["previous_cents"], r["charges"][-1][1])
             for r in rec["recurring"] if r["previous_cents"]}  # fmt: skip
    assert rises == {"netflix": (1299, 1499), "gimnasio": (3990, 4490)}
    assert [(d["day"], d["cents"]) for d in rec["duplicates"]] == [("2026-11-08", 3600)]


def test_investments_match(call):
    inv = call("investments_overview", months=7)
    by_month = {c["month"]: c for c in inv["contributions"]}
    for m in MONTHS:
        assert by_month[m]["plan_cents"] == truth.plan_contributed([m])
    assert sum(c["manual_cents"] for c in inv["contributions"]) == truth.manual_invested()
    world = {m: by_month[m]["by_isin"]["XF000FAKE001"] for m in MONTHS}
    assert world["2026-08"] == 10000 and world["2026-09"] == 15000


def test_electricity_and_search(call):
    txs = call("list_transactions", search="electrica", limit=500)["transactions"]
    assert {t["date"][:7]: -t["amount_cents"] for t in txs} == ELECTRICITY
    merc = call("list_transactions", search="mercadona", limit=500)
    assert merc["count"] == len(truth.search("mercadona"))


def test_cases_are_well_formed():
    ids = [c.id for c in CASES]
    assert len(ids) == len(set(ids))
    assert 15 <= len(CASES) <= 30
    for c in CASES:
        assert c.abstain or c.values, c.id
        assert c.tools, c.id


def test_no_data_months_are_empty(call):
    s = call("finance_summary", month="2025-12")
    assert s["transactions"] == 0
