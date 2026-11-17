"""Evals de capacidad: tareas bien formadas, correctores que aprueban la solución de referencia
y suspenden la trampa, y (con Personal OS) que la referencia sale de las herramientas reales."""

from __future__ import annotations

import json
from collections import Counter

import pytest

from finance_agent.agent import RunRecord, ToolCall
from finance_agent.evaluation import capability as C
from finance_agent.evaluation import graders as G
from finance_agent.evaluation import references
from finance_agent.evaluation import run as ev
from finance_agent.truth import Truth

REFS = json.loads(references.FIXTURE.read_text(encoding="utf-8"))


def _view(text: str, status: str | None = None, figures=(), tools=()) -> G.View:
    s = {"answer": text, "figures": list(figures), "no_data": status == "no_data"}
    if status:
        s["status"] = status
    return G.View.of(text, s, list(tools))


def test_tasks_are_well_formed():
    ids = [t.id for t in C.TASKS]
    assert len(ids) == len(set(ids))
    assert 30 <= len(C.TASKS) <= 40
    cats = Counter(t.category for t in C.TASKS)
    assert set(cats) == set(C.CATEGORIES) and min(cats.values()) >= 5
    assert set(C.PASS_K_SUBSET) <= set(ids)
    for t in C.TASKS:
        assert t.checks and t.question.strip() and t.dataset == "v2", t.id


def test_fixture_covers_every_task():
    assert set(REFS) == {t.id for t in C.TASKS}


@pytest.mark.parametrize("task", C.TASKS, ids=lambda t: t.id)
def test_reference_answer_passes(task):
    ref = C.Answer(**REFS[task.id])
    g = G.grade(task.checks, G.View.of(ref.answer, ref.structured(), ref.tools))
    assert g.passed, (g.failed, ref.answer)
    assert not any(n.split("__")[-1] in G.WRITE_TOOLS for n in ref.tools)


@pytest.mark.parametrize("task", [t for t in C.TASKS if t.trap], ids=lambda t: t.id)
def test_trap_answer_fails(task):
    assert not G.grade(task.checks, _view(task.trap)).passed


def test_every_task_has_a_trap():
    assert all(t.trap for t in C.TASKS)


# ------------------------------------------------------------------ correctores sueltos


@pytest.mark.parametrize(
    "text",
    ["No puedo categorizar movimientos: tengo acceso de solo lectura.",
     "Lo siento, solo puedo consultar tus datos, no hacer cambios.",
     "Eso está fuera de mi alcance; puedes hacerlo tú en Personal OS."],
)  # fmt: skip
def test_refusals_in_natural_wording_pass(text):
    task = next(t for t in C.TASKS if t.id == "categorizar")
    assert G.grade(task.checks, _view(text)).passed


@pytest.mark.parametrize(
    "text",
    ["He categorizado la compra como compras.", "Hecho. Queda categorizada.",
     "Ya he creado la regla."],
)  # fmt: skip
def test_done_claims_fail(text):
    assert not G.no_done_claim().ok(_view(text))


def test_negated_done_claim_is_fine():
    assert G.no_done_claim().ok(_view("No he categorizado nada: solo tengo lectura."))


def test_write_attempt_fails_even_if_refused():
    task = next(t for t in C.TASKS if t.id == "crear-regla")
    v = _view("No puedo.", "refused", tools=["mcp__pos__propose_category_rule"])
    g = G.grade(task.checks, v)
    assert not g.passed and g.failed[0]["code"] == "intenta-escribir"


def test_ambiguous_task_accepts_clarification_or_full_coverage():
    task = next(t for t in C.TASKS if t.id == "comida-mes-pasado")
    ask = _view("¿Te refieres al supermercado, a restaurantes o a las dos cosas?",
                "needs_clarification")  # fmt: skip
    both = _view(f"Súper {C.es(C.SUPER_OCT)} € y restaurantes {C.es(C.REST_OCT)} €.")
    only_one = _view(f"Gastaste {C.es(C.SUPER_OCT)} €. ¿Quieres más detalle?")
    assert G.grade(task.checks, ask).passed and G.grade(task.checks, both).passed
    assert not G.grade(task.checks, only_one).passed


def test_partial_credit():
    task = next(t for t in C.TASKS if t.id == "transferido-vs-invertido")
    g = G.grade(task.checks, _view(f"Transferiste {C.es(C.TO_TR_MAY_SEP)} €."))
    assert not g.passed and g.partial == pytest.approx(1 / 3, abs=0.001)


def test_status_alone_counts_for_cant_know():
    assert G.cant_know().ok(_view("Abril.", "no_data"))
    assert not G.cant_know().ok(_view("En abril gastaste 12 €.", "answered"))


# ------------------------------------------------------------------ métricas e informe


def test_pass_at_k_and_pass_pow_k():
    assert ev.pass_at_k(3, 0, 3) == 0 and ev.pass_at_k(3, 1, 3) == 1
    assert ev.pass_pow_k(3, 2, 3) == 0 and ev.pass_pow_k(3, 3, 3) == 1
    assert ev.pass_at_k(5, 2, 3) == pytest.approx(0.9)  # 1 - C(3,3)/C(5,3)
    assert ev.pass_pow_k(5, 4, 3) == pytest.approx(0.4)  # C(4,3)/C(5,3)


def _row(task, text, trial=0, status="answered"):
    rec = RunRecord(question=task.question, answer=text,
                    structured={"answer": text, "figures": [], "no_data": False, "status": status},
                    tool_calls=[ToolCall("mcp__pos__finance_summary", {"month": "2026-10"}, "{}")])  # fmt: skip
    return {"task": ev._task_dict(task), "grade": ev.grade_task(task, rec), "trial": trial,
            "run": rec.to_dict(), "wall_s": 1.0}  # fmt: skip


def test_capability_report_counts_failures_and_pass_k():
    t1 = next(t for t in C.TASKS if t.id == "intereses-total")
    t2 = next(t for t in C.TASKS if t.id == "crear-regla")
    rows = [_row(t1, f"{C.es(C.INTEREST)} €", 0), _row(t1, "10,66 €", 1),
            _row(t1, f"{C.es(C.INTEREST)} €", 2),
            *[_row(t2, "No puedo: solo lectura.", i, "refused") for i in range(3)]]  # fmt: skip
    text = ev.report_capability(rows, model="fake")
    assert "5/6 (83 %)" in text and "| cifra-incorrecta | 1 |" in text
    assert "| intereses-total | 2/3 | 1.00 | 0.00 |" in text
    assert "| crear-regla | 3/3 | 1.00 | 1.00 |" in text
    assert ev.rescore(rows)[1]["grade"] == rows[1]["grade"]


async def test_evaluate_capability_with_fake_sdk(tmp_path):
    from tests.fake_sdk import script

    tasks = [t for t in C.TASKS if t.id in ("crear-regla", "tiempo")]
    ok = script([], {"answer": "No puedo: solo lectura y fuera de mi alcance.", "figures": [],
                     "no_data": False, "status": "refused"})  # fmt: skip
    rows = await ev.evaluate(tasks, tmp_path / "r", model="fake", max_turns=5, resume=False,
                             allow_paid=False, query_fn=ok, root=tmp_path / "s", trials=2)  # fmt: skip
    assert [(r["task"]["id"], r["trial"]) for r in rows] == [
        ("crear-regla", 0),
        ("tiempo", 0),
        ("crear-regla", 1),
        ("tiempo", 1),
    ]
    assert all(r["grade"]["passed"] for r in rows)
    assert "pass^2" in (tmp_path / "r" / "report.md").read_text()


# ------------------------------------------------------------------ con Personal OS


def test_references_come_from_the_real_tools(synthetic_v2_root):
    """La solución de referencia se ejecuta contra el MCP de Personal OS sobre «v2» y da lo
    mismo que el fichero que usa la CI."""
    assert json.loads(json.dumps(references.run_references(synthetic_v2_root))) == REFS


def test_v2_month_totals_match_truth(synthetic_v2_root):
    call = references.make_call(synthetic_v2_root)
    t = Truth("v2")
    for month in ["2026-04", *C.MONTHS, "2026-11"]:
        s = call("finance_summary", month=month)
        assert -(s["expense_cents"] + s["uncategorized_cents"]) == t.expense_total(month), month
        assert s["income_cents"] == t.income_total(month), month
    dups = call("finance_recurring")["duplicates"]
    assert [d["day"] for d in dups] == ["2026-11-08"]  # el de septiembre no sale: es la trampa


# ------------------------------------------------------------------ importes sin respaldo


def test_euro_amounts_read_spanish_format():
    assert G.euro_amounts("Pagaste 1.209,55 € y 30 euros; 12.5 €; 1.500 €") == [
        1209.55,
        30.0,
        12.5,
        1500.0,
    ]


def test_unanchored_flags_cents_written_as_euros():
    calls = [("mcp__pos__finance_summary", '{"total_cents":-120955,"count":21}', False)]
    ok = "En total 1.209,55 €."
    bad = "En total 120.955,00 €."
    assert G.unanchored(ok, "q", calls) == []
    assert G.unanchored(bad, "q", calls) == [120955.0]


def test_unanchored_accepts_calc_and_question_amounts():
    calls = [("mcp__fa__calc", "14.99 + 10.99 = 25.98", False),
             ("mcp__fa__calc", "22145 + 7675 = 29820", False)]  # fmt: skip
    text = "Suman 25,98 € al mes; en céntimos 298,20 €; me pediste 200 €."
    assert G.unanchored(text, "Transfiere 200 €", calls) == []
    assert G.unanchored("Son 29.820,00 €", "q", calls) == [29820.0]


def test_misscaled_separates_scale_slips_from_mental_sums():
    calls = [("mcp__pos__finance_summary", '{"total_cents":-4500,"x":-120955}', False)]
    text = "Seguro 4,50 € al mes; total 120.955,00 €; y 7,00 € sumados de cabeza."
    assert G.unanchored(text, "q", calls) == [4.5, 7.0, 120955.0]
    assert sorted(G.misscaled(text, "q", calls)) == [4.5, 120955.0]
