"""Evalúa el agente entero sobre los casos y escribe el informe en `results/<etiqueta>/`.

    uv run fa-eval --label sonnet-1               # todos los casos
    uv run fa-eval --only plan-oct,duplicado      # algunos
    uv run fa-eval --label sonnet-1 --resume      # continúa tras un corte (p. ej. límite de uso)

Secuencial a propósito (cupo de la suscripción). Se para en el primer error de API (429…)
y deja escrito lo hecho; `--resume` salta los casos ya registrados.
"""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import json
import statistics
import time
from collections import defaultdict
from pathlib import Path

from finance_agent import agent, sandbox, synthetic
from finance_agent.evaluation.cases import CASES, Case
from finance_agent.evaluation.scoring import Score, score

RESULTS = sandbox.PROJECT_ROOT / "results"


def _load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


async def evaluate(
    cases: list[Case],
    out_dir: Path,
    *,
    model: str,
    max_turns: int,
    resume: bool,
    allow_paid: bool,
    query_fn=None,
    root: Path = sandbox.DEFAULT_ROOT,
) -> list[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    runs_path = out_dir / "runs.jsonl"
    kept = [r for r in _load(runs_path) if not r["run"]["is_error"]] if resume else []
    done = {r["case"]["id"] for r in kept}  # al reanudar, lo que falló por error se repite
    runs_path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept),
                         encoding="utf-8")  # fmt: skip
    opts = agent.build_options(model=model, max_turns=max_turns, root=root)
    kwargs = {"query_fn": query_fn} if query_fn else {}
    for case in cases:
        if case.id in done:
            continue
        started = time.time()
        try:
            rec = await agent.run(case.question, opts, allow_paid=allow_paid, **kwargs)
        except agent.PaidAuthError:
            raise
        except Exception as exc:  # el CLI puede caerse: se registra y se para
            rec = agent.RunRecord(question=case.question, is_error=True, error=repr(exc))
        sc = score(case, rec)
        row = {
            "case": dataclasses.asdict(case),
            "run": rec.to_dict(),
            "score": dataclasses.asdict(sc),
            "wall_s": round(time.time() - started, 1),
        }
        with runs_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        mark = "✓" if sc.correct else "✗"
        print(f"{mark} {case.id:<22} {sc.tool_calls:>2} herr. · {sc.turns:>2} turnos"
              + (f" · ERROR {rec.error[:80]}" if rec.is_error else ""), flush=True)  # fmt: skip
        if rec.is_error and (rec.api_error_status or "rate" in rec.error.lower()):
            print("Parada: error de API (¿límite de uso?). Reanuda con --resume.")
            break
    rows = _load(runs_path)
    (out_dir / "report.md").write_text(report(rows, model=model), encoding="utf-8")
    return rows


def rescore(rows: list[dict]) -> list[dict]:
    """Vuelve a puntuar ejecuciones guardadas con los casos y la puntuación actuales (sin
    llamar al modelo): la puntuación es determinista y se puede corregir a posteriori."""
    cases = {c.id: c for c in CASES}
    out = []
    for r in rows:
        case = cases.get(r["case"]["id"])
        if case is None:
            continue
        sc = score(case, agent.RunRecord.from_dict(r["run"]))
        out.append({**r, "case": dataclasses.asdict(case), "score": dataclasses.asdict(sc)})
    return out


def _pct(n: int, d: int) -> str:
    return f"{n}/{d} ({100 * n / d:.0f} %)" if d else "—"


def report(rows: list[dict], *, model: str) -> str:
    scores = [Score(**r["score"]) for r in rows]
    n = len(scores)
    if not n:
        return "# Evaluación\n\nSin ejecuciones.\n"
    by_topic: dict[str, list[Score]] = defaultdict(list)
    for r, s in zip(rows, scores, strict=True):
        by_topic[r["case"]["topic"]].append(s)
    figs = sum(s.figures for s in scores)

    def mean(xs: list[float]) -> str:
        return f"{statistics.mean(xs):.1f}" if xs else "—"

    lines = [
        f"# Evaluación del agente de finanzas — modelo `{model}`",
        "",
        f"Base sintética (hoy = {synthetic.TODAY}); {n} casos con respuesta conocida calculada "
        "desde la especificación de los datos, no desde las herramientas.",
        "",
        "## Resumen",
        "",
        "| Métrica | Valor |",
        "|---|---|",
        f"| Exactitud (cifras y conceptos correctos) | {_pct(sum(s.correct for s in scores), n)} |",
        f"| Cifras correctas | {_pct(sum(s.numeric_ok for s in scores), n)} |",
        f"| Usa la herramienta esperada | {_pct(sum(s.expected_tool_used for s in scores), n)} |",
        f"| Contrasta con ≥ 2 consultas distintas | {_pct(sum(s.cross_checked for s in scores), n)} |",
        f"| Usa `calc` | {_pct(sum(s.used_calc for s in scores), n)} |",
        f"| Cifras declaradas que aparecen en salidas de herramientas | {_pct(sum(s.grounded_figures for s in scores), figs)} |",
        f"| Cifras con segunda fuente declarada | {_pct(sum(s.self_verified_figures for s in scores), figs)} |",
        f"| Llamadas a herramientas por pregunta (media) | {mean([s.tool_calls for s in scores])} |",
        f"| Turnos por pregunta (media) | {mean([s.turns for s in scores])} |",
        f"| Errores de herramienta | {sum(s.tool_errors for s in scores)} |",
        f"| Tokens de entrada sin caché / salida (total) | {sum(s.input_tokens for s in scores):,} / {sum(s.output_tokens for s in scores):,} |",
        f"| Tokens de contexto por pregunta (media: entrada + caché) | {mean([s.input_tokens + s.cache_read_tokens + s.cache_write_tokens for s in scores])} |",
        f"| Tokens de caché leídos / escritos | {sum(s.cache_read_tokens for s in scores):,} / {sum(s.cache_write_tokens for s in scores):,} |",
        f"| Coste equivalente en API (USD, total) | {sum(s.cost_usd for s in scores):.4f} |",
        f"| Tiempo por pregunta (s, media) | {mean([r['wall_s'] for r in rows])} |",
        "",
        "El coste es el que el CLI calcula a precio de API; con la sesión de la suscripción no "
        "se cobra aparte (consume cupo del plan).",
        "",
        "## Por tema",
        "",
        "| Tema | Exactitud |",
        "|---|---|",
        *(f"| {t} | {_pct(sum(s.correct for s in ss), len(ss))} |" for t, ss in by_topic.items()),
        "",
        "## Casos",
        "",
        "| Caso | ✓ | Herr. | Turnos | Fuentes | Falta |",
        "|---|---|---|---|---|---|",
    ]  # fmt: skip
    for s in scores:
        miss = [f"{v:.2f}" for v in s.missing_values] + ["/".join(g) for g in s.missing_keywords]
        miss += [f"afirma «{rx}»" for rx in s.forbidden_found]
        if s.run_error:
            miss.append(f"error: {s.run_error[:60]}")
        lines.append(f"| {s.case_id} | {'✓' if s.correct else '✗'} | {s.tool_calls} | "
                     f"{s.turns} | {s.distinct_sources} | {', '.join(miss)} |")  # fmt: skip
    return "\n".join(lines) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--label", default=None)
    p.add_argument("--model", default=agent.DEFAULT_MODEL)
    p.add_argument("--max-turns", type=int, default=20)
    p.add_argument("--only", default="", help="ids separados por comas")
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--allow-paid", action="store_true")
    p.add_argument("--rebuild-data", action="store_true", help="Regenera la base sintética")
    p.add_argument("--report-only", action="store_true", help="Rehace report.md sin ejecutar")
    a = p.parse_args()
    if a.report_only:
        out = RESULTS / a.label
        rows = rescore(_load(out / "runs.jsonl"))
        (out / "runs.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8"
        )
        (out / "report.md").write_text(report(rows, model=a.model), encoding="utf-8")
        print(f"Informe: {out / 'report.md'}")
        return
    cases = CASES
    if a.only:
        wanted = set(a.only.split(","))
        cases = [c for c in CASES if c.id in wanted]
    if a.limit:
        cases = cases[: a.limit]
    if a.rebuild_data or not (sandbox.DEFAULT_ROOT / "data" / "pos.db").exists():
        synthetic.build(sandbox.DEFAULT_ROOT)
    out = RESULTS / (a.label or f"{a.model}-{time.strftime('%Y%m%d-%H%M')}")
    rows = asyncio.run(evaluate(cases, out, model=a.model, max_turns=a.max_turns,
                                resume=a.resume, allow_paid=a.allow_paid))  # fmt: skip
    print(f"\nInforme: {out / 'report.md'} ({len(rows)} ejecuciones)")


if __name__ == "__main__":
    main()
