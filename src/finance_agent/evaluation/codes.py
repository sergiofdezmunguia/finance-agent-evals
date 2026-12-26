"""Cuenta los códigos de fallo puestos leyendo transcripciones (`results/error-analysis/codes.csv`).

uv run python -m finance_agent.evaluation.codes
"""

from __future__ import annotations

import csv
from collections import Counter, defaultdict

from finance_agent.sandbox import PROJECT_ROOT

CODES = PROJECT_ROOT / "results" / "error-analysis" / "codes.csv"


def table() -> str:
    rows = list(csv.DictReader(CODES.open(encoding="utf-8")))
    runs = sorted({r["run"] for r in rows})
    per: dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        per[r["code"]][r["run"]] += 1
    total = Counter({c: sum(v.values()) for c, v in per.items()})
    out = ["| Código | " + " | ".join(runs) + " | Total |", "|---" * (len(runs) + 2) + "|"]
    for code, n in total.most_common():
        out.append(f"| {code} | " + " | ".join(str(per[code][r]) for r in runs) + f" | {n} |")
    return "\n".join(out)


if __name__ == "__main__":
    print(table())
