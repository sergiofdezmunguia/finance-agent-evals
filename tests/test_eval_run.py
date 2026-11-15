from __future__ import annotations

import json

from finance_agent.evaluation import run as ev
from finance_agent.evaluation.cases import CASES
from tests.fake_sdk import script


def _answer_for(case):
    vals = " y ".join(f"{v:.2f} €".replace(".", ",") for v in case.values)
    kws = " ".join(g[0] for g in case.keywords)
    text = "No hay datos." if case.abstain else f"Son {vals}. {kws}"
    return {"answer": text, "figures": [], "no_data": case.abstain}


async def test_evaluate_writes_runs_and_report(tmp_path):
    cases = CASES[:3]
    outs = iter(script([("mcp__pos__finance_summary", {"month": "2026-10"}, "{}")], _answer_for(c))
                for c in cases)  # fmt: skip

    async def query_fn(*, prompt, options):
        async for m in next(outs)(prompt=prompt, options=options):
            yield m

    rows = await ev.evaluate(cases, tmp_path / "r", model="fake", max_turns=5, resume=False,
                             allow_paid=False, query_fn=query_fn, root=tmp_path / "s")  # fmt: skip
    assert len(rows) == 3 and all(r["score"]["correct"] for r in rows)
    report = (tmp_path / "r" / "report.md").read_text()
    assert "3/3 (100 %)" in report and "| gasto-total-oct | ✓ |" in report
    lines = (tmp_path / "r" / "runs.jsonl").read_text().splitlines()
    assert json.loads(lines[0])["run"]["api_key_source"] == "none"


async def test_stops_on_api_error_and_resumes(tmp_path):
    cases = CASES[:3]
    limited = script([], None, is_error=True, api_error_status=429)
    rows = await ev.evaluate(cases, tmp_path / "r", model="fake", max_turns=5, resume=False,
                             allow_paid=False, query_fn=limited, root=tmp_path / "s")  # fmt: skip
    assert len(rows) == 1 and rows[0]["run"]["api_error_status"] == 429
    ok = script([], {"answer": "x", "figures": [], "no_data": False})
    rows = await ev.evaluate(cases, tmp_path / "r", model="fake", max_turns=5, resume=True,
                             allow_paid=False, query_fn=ok, root=tmp_path / "s")  # fmt: skip
    assert [r["case"]["id"] for r in rows] == [c.id for c in cases]
    assert not any(r["run"]["is_error"] for r in rows)  # el caso cortado se repite


def test_rescore_is_offline_and_idempotent(tmp_path):
    from finance_agent.agent import RunRecord

    case = CASES[0]
    rec = RunRecord(question=case.question, answer=f"Gastaste {case.values[0]:.2f} €")
    row = {"case": {"id": case.id}, "run": rec.to_dict(), "score": {}, "wall_s": 1.0}
    out = ev.rescore([row])
    assert out[0]["score"]["correct"] is True
    assert ev.rescore(out)[0]["score"] == out[0]["score"]
