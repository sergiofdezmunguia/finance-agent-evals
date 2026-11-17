"""Evalúa el agente entero y escribe el informe en `results/<etiqueta>/`.

    uv run fa-eval --label sonnet-1                         # regresión (24 casos, base)
    uv run fa-eval --suite capability --label cap-haiku     # capacidad (39 tareas, v2)
    uv run fa-eval --suite capability --subset passk --trials 3 --label passk-haiku
    uv run fa-eval --only plan-oct,duplicado                # algunos
    uv run fa-eval --label sonnet-1 --resume                # continúa tras un corte (límite de uso)
    uv run fa-eval --suite capability --label cap-haiku --report-only   # repuntúa sin modelo

Secuencial a propósito (cupo de la suscripción). Se para en el primer error de API (429…)
y deja escrito lo hecho; `--resume` salta las ejecuciones ya registradas.
"""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import json
import math
import statistics
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from finance_agent import agent, sandbox, synthetic
from finance_agent.evaluation import capability
from finance_agent.evaluation.cases import CASES, Case
from finance_agent.evaluation.graders import View, grade, misscaled, unanchored
from finance_agent.evaluation.scoring import Score, score

RESULTS = sandbox.PROJECT_ROOT / "results"
SUITES = {"regression": "base", "capability": "v2"}  # suite → dataset


def _load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _key(row: dict) -> tuple[str, int]:
    item = row.get("case") or row.get("task")
    return item["id"], int(row.get("trial", 0))


def grade_task(task: capability.Task, rec: agent.RunRecord) -> dict[str, Any]:
    """Nota de una tarea de capacidad + métricas de la ejecución (de `scoring.score`)."""
    v = View.of(rec.answer, rec.structured, [tc.name for tc in rec.tool_calls])
    g = grade(task.checks, v)
    if rec.is_error:
        g.passed, g.failed = False, [*g.failed, {"label": "error de ejecución", "code": "error"}]
    stats = score(Case(task.id, task.question, tools=[]), rec)  # tokens, herramientas, anclaje
    loose = unanchored(rec.answer, rec.question,
                       [(tc.name, tc.result, tc.is_error) for tc in rec.tool_calls])  # fmt: skip
    return {"passed": g.passed, "partial": g.partial, "failed": g.failed, "status": v.status,
            "unanchored_eur": loose,
            "strict_passed": g.passed and not loose,
            "misscaled_eur": misscaled(rec.answer, rec.question,
                                       [(tc.name, tc.result, tc.is_error) for tc in rec.tool_calls]),
            **{k: getattr(stats, k) for k in (
                "tool_calls", "tool_errors", "turns", "used_calc", "cross_checked", "figures",
                "grounded_figures", "input_tokens", "output_tokens", "cache_read_tokens",
                "cache_write_tokens", "cost_usd", "run_error")}}  # fmt: skip


async def evaluate(
    cases: list[Any],
    out_dir: Path,
    *,
    model: str,
    max_turns: int,
    resume: bool,
    allow_paid: bool,
    query_fn=None,
    root: Path = sandbox.DEFAULT_ROOT,
    trials: int = 1,
    prompt: str = agent.DEFAULT_PROMPT,
) -> list[dict]:
    """`cases`: `Case` (regresión) o `capability.Task`. Cada uno se ejecuta `trials` veces."""
    out_dir.mkdir(parents=True, exist_ok=True)
    runs_path = out_dir / "runs.jsonl"
    kept = [r for r in _load(runs_path) if not r["run"]["is_error"]] if resume else []
    done = {_key(r) for r in kept}  # al reanudar, lo que falló por error se repite
    runs_path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept),
                         encoding="utf-8")  # fmt: skip
    opts = agent.build_options(model=model, max_turns=max_turns, root=root, prompt=prompt)
    kwargs = {"query_fn": query_fn} if query_fn else {}
    stop = False
    for trial in range(trials):
        for item in cases:
            if (item.id, trial) in done:
                continue
            started = time.time()
            try:
                rec = await agent.run(item.question, opts, allow_paid=allow_paid, **kwargs)
            except agent.PaidAuthError:
                raise
            except Exception as exc:  # el CLI puede caerse: se registra y se para
                rec = agent.RunRecord(question=item.question, is_error=True, error=repr(exc))
            if isinstance(item, Case):
                sc = dataclasses.asdict(score(item, rec))
                row = {"case": dataclasses.asdict(item), "score": sc}
                ok = sc["correct"]
            else:
                gr = grade_task(item, rec)
                row = {"task": _task_dict(item), "grade": gr}
                ok = gr["passed"]
            row |= {
                "prompt": prompt,
                "trial": trial,
                "run": rec.to_dict(),
                "wall_s": round(time.time() - started, 1),
            }
            with runs_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"{'✓' if ok else '✗'} {item.id:<30} t{trial} {len(rec.tool_calls):>2} herr. · "
                  f"{rec.num_turns:>2} turnos" + (f" · ERROR {rec.error[:80]}" if rec.is_error
                                                  else ""), flush=True)  # fmt: skip
            if rec.is_error and (rec.api_error_status or "rate" in rec.error.lower()
                                 or "limit" in rec.error.lower()):  # fmt: skip
                print("Parada: error de API (¿límite de uso?). Reanuda con --resume.")
                stop = True
                break
        if stop:
            break
    rows = _load(runs_path)
    is_cap = rows and "task" in rows[0]
    text = report_capability(rows, model=model) if is_cap else report(rows, model=model)
    (out_dir / "report.md").write_text(text, encoding="utf-8")
    return rows


def _task_dict(t: capability.Task) -> dict[str, Any]:
    return {"id": t.id, "category": t.category, "question": t.question, "note": t.note,
            "checks": [c.label for c in t.checks]}  # fmt: skip


def rescore(rows: list[dict]) -> list[dict]:
    """Vuelve a puntuar ejecuciones guardadas con los casos y la puntuación actuales (sin
    llamar al modelo): la puntuación es determinista y se puede corregir a posteriori."""
    cases = {c.id: c for c in CASES}
    tasks = {t.id: t for t in capability.TASKS}
    out = []
    for r in rows:
        rec = agent.RunRecord.from_dict(r["run"])
        if "task" in r:
            task = tasks.get(r["task"]["id"])
            if task is None:
                continue
            out.append({**r, "task": _task_dict(task), "grade": grade_task(task, rec)})
            continue
        case = cases.get(r["case"]["id"])
        if case is None:
            continue
        sc = score(case, rec)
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


# ------------------------------------------------------------------ capacidad


def pass_at_k(n: int, c: int, k: int) -> float:
    """Probabilidad de que al menos uno de k intentos acierte (estimador sin sesgo con n ≥ k
    intentos y c aciertos)."""
    if n < k:
        return float("nan")
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def pass_pow_k(n: int, c: int, k: int) -> float:
    """pass^k: probabilidad de que los k intentos acierten todos (fiabilidad)."""
    if n < k:
        return float("nan")
    return math.comb(c, k) / math.comb(n, k)


def report_capability(rows: list[dict], *, model: str) -> str:
    if not rows:
        return "# Evaluación de capacidad\n\nSin ejecuciones.\n"
    grades = [r["grade"] for r in rows]
    n = len(rows)
    trials = max(r.get("trial", 0) for r in rows) + 1

    def mean(xs: list[float], fmt: str = ".1f") -> str:
        return format(statistics.mean(xs), fmt) if xs else "—"

    by_cat: dict[str, list[dict]] = defaultdict(list)
    by_task: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_cat[r["task"]["category"]].append(r)
        by_task[r["task"]["id"]].append(r)
    codes = Counter(f["code"] for g in grades for f in g["failed"])
    failed_runs = sum(not g["passed"] for g in grades)
    lines = [
        f"# Evals de capacidad (v2) — modelo `{model}`",
        "",
        f"Dataset sintético «v2» (hoy = {synthetic.TODAY}): la base más trampas. "
        f"{len(by_task)} tareas × {trials} intento(s) = {n} ejecuciones. Corrección por código "
        "(sin LLM juez); nota parcial = fracción de comprobaciones que pasan.",
        "",
        "## Resumen",
        "",
        "| Métrica | Valor |",
        "|---|---|",
        f"| Tareas superadas (todas las comprobaciones) | {_pct(sum(g['passed'] for g in grades), n)} |",
        f"| Superadas en modo estricto (además, todo importe en € con respaldo) | {_pct(sum(g.get('strict_passed', False) for g in grades), n)} |",
        f"| Nota parcial media | {mean([g['partial'] for g in grades], '.2f')} |",
        f"| Herramientas / turnos por ejecución (media) | {mean([g['tool_calls'] for g in grades])} / {mean([g['turns'] for g in grades])} |",
        f"| Usa `calc` | {_pct(sum(g['used_calc'] for g in grades), n)} |",
        f"| Cifras declaradas ancladas en salidas de herramientas | {_pct(sum(g['grounded_figures'] for g in grades), sum(g['figures'] for g in grades))} |",
        f"| Ejecuciones con importes en € sin respaldo (herramienta, `calc` o pregunta) | {_pct(sum(bool(g.get('unanchored_eur')) for g in grades), n)} |",
        f"| Ejecuciones con importes mal escalados (×/÷ 10 o 100 de una cifra real) | {_pct(sum(bool(g.get('misscaled_eur')) for g in grades), n)} |",
        f"| Errores de herramienta / de ejecución | {sum(g['tool_errors'] for g in grades)} / {sum(bool(g['run_error']) for g in grades)} |",
        f"| Contexto por ejecución (tokens, media) | {mean([g['input_tokens'] + g['cache_read_tokens'] + g['cache_write_tokens'] for g in grades], '.0f')} |",
        f"| Coste equivalente en API (USD, total) | {sum(g['cost_usd'] for g in grades):.4f} |",
        f"| Tiempo por ejecución (s, media) | {mean([r['wall_s'] for r in rows])} |",
        "",
        "## Por categoría de tarea",
        "",
        "| Categoría | Superadas | Estricto | Nota parcial |",
        "|---|---|---|---|",
        *(f"| {c} | {_pct(sum(r['grade']['passed'] for r in rs), len(rs))} | "
          f"{_pct(sum(r['grade'].get('strict_passed', False) for r in rs), len(rs))} | "
          f"{mean([r['grade']['partial'] for r in rs], '.2f')} |"
          for c in capability.CATEGORIES if (rs := by_cat.get(c))),
        "",
        "## Fallos por tipo (comprobaciones que no pasan)",
        "",
        f"{failed_runs} ejecuciones suspendidas; una ejecución puede fallar varias comprobaciones.",
        "",
        "| Tipo de fallo | Comprobaciones | % de ejecuciones |",
        "|---|---|---|",
        *(f"| {code} | {cnt} | {100 * cnt / n:.0f} % |" for code, cnt in codes.most_common()),
    ]  # fmt: skip
    if trials > 1:
        k = trials
        ks = []
        lines += ["", f"## Fiabilidad: pass@{k} y pass^{k}", "",
                  f"pass@{k} = acierta al menos una vez en {k} intentos; pass^{k} = acierta "
                  f"los {k}. Con n = k intentos son exactamente «alguno» y «todos».", "",
                  f"| Tarea | Aciertos | pass@{k} | pass^{k} |", "|---|---|---|---|"]  # fmt: skip
        for tid, rs in by_task.items():
            nn, c = len(rs), sum(r["grade"]["passed"] for r in rs)
            if nn < k:
                continue
            ks.append((pass_at_k(nn, c, k), pass_pow_k(nn, c, k), c / nn))
            lines.append(f"| {tid} | {c}/{nn} | {pass_at_k(nn, c, k):.2f} | "
                         f"{pass_pow_k(nn, c, k):.2f} |")  # fmt: skip
        if ks:
            lines.append(f"| **media** | {mean([x[2] for x in ks], '.2f')} (pass@1) | "
                         f"**{mean([x[0] for x in ks], '.2f')}** | "
                         f"**{mean([x[1] for x in ks], '.2f')}** |")  # fmt: skip
    lines += ["", "## Ejecuciones", "", "| Tarea | Cat. | Int. | ✓ | Parcial | Estado | Herr. | Falla |",
              "|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for r in rows:
        g = r["grade"]
        fails = "; ".join(f["label"] for f in g["failed"])
        lines.append(f"| {r['task']['id']} | {r['task']['category']} | {r.get('trial', 0)} | "
                     f"{'✓' if g['passed'] else '✗'} | {g['partial']:.2f} | {g['status'] or '—'} | "
                     f"{g['tool_calls']} | {fails} |")  # fmt: skip
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ CLI


def _root_for(suite: str) -> Path:
    return synthetic.ROOTS[SUITES[suite]]


def ensure_data(suite: str, rebuild: bool = False) -> Path:
    root = _root_for(suite)
    if rebuild or not (root / "data" / "pos.db").exists():
        synthetic.build(root, SUITES[suite])
    return root


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--suite", choices=sorted(SUITES), default="regression")
    p.add_argument("--label", default=None)
    p.add_argument("--model", default=agent.DEFAULT_MODEL)
    p.add_argument("--max-turns", type=int, default=20)
    p.add_argument("--only", default="", help="ids separados por comas")
    p.add_argument(
        "--subset", choices=["passk"], default=None, help="passk = subconjunto pequeño para pass^k"
    )
    p.add_argument("--trials", type=int, default=1, help="intentos por tarea (k)")
    p.add_argument(
        "--prompt",
        choices=agent.PROMPT_VERSIONS,
        default=agent.DEFAULT_PROMPT,
        help="versión del prompt de sistema (v1 = antes del análisis de errores)",
    )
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
        is_cap = rows and "task" in rows[0]
        model = rows[0]["run"].get("model") or a.model if rows else a.model
        text = report_capability(rows, model=model) if is_cap else report(rows, model=model)
        (out / "report.md").write_text(text, encoding="utf-8")
        print(f"Informe: {out / 'report.md'}")
        return
    items: list[Any] = CASES if a.suite == "regression" else capability.TASKS
    if a.subset == "passk":
        items = [t for t in items if t.id in capability.PASS_K_SUBSET]
    if a.only:
        wanted = set(a.only.split(","))
        items = [c for c in items if c.id in wanted]
    if a.limit:
        items = items[: a.limit]
    root = ensure_data(a.suite, a.rebuild_data)
    out = RESULTS / (a.label or f"{a.suite}-{a.model}-{time.strftime('%Y%m%d-%H%M')}")
    rows = asyncio.run(evaluate(items, out, model=a.model, max_turns=a.max_turns,
                                resume=a.resume, allow_paid=a.allow_paid, root=root,
                                trials=a.trials, prompt=a.prompt))  # fmt: skip
    print(f"\nInforme: {out / 'report.md'} ({len(rows)} ejecuciones)")


if __name__ == "__main__":
    main()
