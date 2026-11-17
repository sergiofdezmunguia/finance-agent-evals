"""Muestra cada importe sin respaldo con su contexto (para codificarlo a mano)."""

from __future__ import annotations

import json
import sys

from finance_agent.evaluation.graders import unanchored


def es(v: float) -> str:
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def main() -> None:
    for line in open(sys.argv[1], encoding="utf-8"):
        r = json.loads(line)
        run = r["run"]
        item = r.get("task") or r.get("case")
        calls = [(t["name"], t["result"], t["is_error"]) for t in run["tool_calls"]]
        for v in unanchored(run["answer"], run["question"], calls):
            txt = run["answer"].replace("\n", " ")
            pats = {es(v), es(v).removesuffix(",00"), f"{v:.2f}"}
            i = max((txt.find(p) for p in pats), default=-1)
            ctx = txt[max(0, i - 90) : i + 40] if i >= 0 else "?"
            print(f"{item['id']} t{r.get('trial', 0)} {v}: …{ctx}…")


if __name__ == "__main__":
    main()
