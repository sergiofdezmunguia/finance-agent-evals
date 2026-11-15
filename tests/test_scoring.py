from __future__ import annotations

import pytest

from finance_agent.agent import RunRecord, ToolCall
from finance_agent.evaluation.cases import Case
from finance_agent.evaluation.scoring import amounts, has_value, score


@pytest.mark.parametrize(
    ("text", "value"),
    [("1.234,56 €", 1234.56), ("1234.56", 1234.56), ("-48,00 €", 48.0), ("750 €", 750.0),
     ("12.99", 12.99), ("1,234.56", 1234.56), ("subió −5,00 €", 5.0)],
)  # fmt: skip
def test_amounts_reads_spanish_and_english(text, value):
    assert has_value(amounts(text), value)


def _rec(answer, figures=(), calls=(), no_data=False, **kw):
    return RunRecord(
        question="q", answer=answer,
        structured={"answer": answer, "figures": list(figures), "no_data": no_data},
        tool_calls=list(calls), **kw,
    )  # fmt: skip


CASE = Case("c", "q", [200.0], [["plan"]], tools=["investments_overview"])
INV = ToolCall("mcp__pos__investments_overview", {"months": 7}, '{"plan_cents": 20000}')
TXS = ToolCall("mcp__pos__list_transactions", {"category": "inversion"}, '{"amount_cents": -15000}')


def test_correct_answer_with_grounded_verified_figure():
    fig = {"label": "plan", "value_eur": 200.0, "source": "x", "verified_with": "y"}
    s = score(CASE, _rec("Aportaste 200,00 € al plan.", [fig], [INV, TXS]))
    assert s.correct and s.expected_tool_used and s.cross_checked
    assert (s.figures, s.grounded_figures, s.self_verified_figures) == (1, 1, 1)


def test_wrong_number_and_missing_keyword():
    s = score(CASE, _rec("Aportaste 150,00 €.", [], [INV]))
    assert not s.correct and s.missing_values == [200.0] and s.missing_keywords == [["plan"]]
    assert not s.cross_checked


def test_ungrounded_figure_is_detected():
    fig = {"label": "plan", "value_eur": 200.0, "source": "x", "verified_with": ""}
    s = score(CASE, _rec("200 € al plan", [fig], []))
    assert s.correct and s.grounded_figures == 0  # acierta, pero sin respaldo en herramientas


def test_abstain_case():
    case = Case("n", "¿diciembre 2025?", abstain=True, tools=["finance_summary"])
    assert score(case, _rec("No hay datos de diciembre de 2025.")).correct
    assert score(case, _rec("Gastaste 1.000 €", no_data=False)).correct is False
    assert score(case, _rec("—", no_data=True)).correct


def test_run_error_is_never_correct():
    s = score(CASE, _rec("200 € al plan", is_error=True, error="boom"))
    assert not s.correct and s.run_error == "boom"


def test_forbidden_claim_fails_even_with_keywords():
    case = Case("p", "q", [100.0, 150.0], [["septiembre"]], tools=["investments_overview"],
                forbidden=[r"(desde|a partir de)\W+(el mes de\W+)?agosto"])  # fmt: skip
    wrong = "Subió de 100 € a 150 € con efecto desde **agosto**; septiembre ya fue completo."
    right = "Subió de 100 € a 150 € desde septiembre; en agosto aún eran 100 €."
    assert not score(case, _rec(wrong)).correct
    assert score(case, _rec(right)).correct
