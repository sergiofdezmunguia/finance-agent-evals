"""Lee transcripciones guardadas para el análisis de errores (a mano, como manda el método).

    uv run python -m finance_agent.evaluation.transcripts results/cap-v2-haiku-base --failed
    uv run python -m finance_agent.evaluation.transcripts results/x --only gasto-abril

Muestra por ejecución: pregunta, llamadas a herramientas (con un trozo del resultado),
respuesta, `status` y comprobaciones que fallan. Las anotaciones del análisis (códigos de fallo
puestos a mano) se guardan aparte en `results/error-analysis/codes.csv`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def show(row: dict, width: int = 160) -> str:
    item = row.get("task") or row.get("case")
    run = row["run"]
    g = row.get("grade") or row.get("score") or {}
    ok = g.get("passed", g.get("correct"))
    out = [f"=== {item['id']} (t{row.get('trial', 0)}) {'✓' if ok else '✗'} — {item['question']}"]
    for tc in run["tool_calls"]:
        res = tc["result"].replace("\n", " ")[:width]
        out.append(f"  → {tc['name'].split('__')[-1]}({json.dumps(tc['input'], ensure_ascii=False)})"
                   f"{' ERROR' if tc['is_error'] else ''}\n      {res}")  # fmt: skip
    s = run.get("structured") or {}
    out.append(f"  status={s.get('status')} no_data={s.get('no_data')}")
    out.append("  RESPUESTA: " + run["answer"].replace("\n", "\n             "))
    for f in s.get("figures", []):
        out.append(f"    · {f.get('label')}: {f.get('value_eur')} ← {f.get('source')}")
    for f in g.get("failed", []):
        out.append(f"  ✗ {f['label']} [{f['code']}]")
    return "\n".join(out)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("dir", type=Path)
    p.add_argument("--failed", action="store_true")
    p.add_argument("--only", default="")
    a = p.parse_args()
    rows = [json.loads(x) for x in (a.dir / "runs.jsonl").read_text().splitlines() if x]
    for r in rows:
        item = r.get("task") or r.get("case")
        g = r.get("grade") or r.get("score") or {}
        if a.failed and g.get("passed", g.get("correct")):
            continue
        if a.only and item["id"] not in a.only.split(","):
            continue
        print(show(r), end="\n\n")


if __name__ == "__main__":
    main()
