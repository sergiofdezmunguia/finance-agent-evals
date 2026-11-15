"""Puntuación de una ejecución del agente frente a un caso. Determinista, sin LLM juez."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from finance_agent.agent import POS, RunRecord
from finance_agent.evaluation.cases import Case

TOL = 0.005  # medio céntimo
_NUM = re.compile(r"-?\d[\d.,]*\d|-?\d")
_NO_DATA = re.compile(
    r"no (hay|tengo|tienes|aparece|aparecen|consta|constan|dispongo|existen?|figura)|"
    r"sin datos|ningun[ao]? (dato|movimiento|posicion|registro)|fuera del (periodo|rango)"
)


def norm(text: str) -> str:
    t = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def amounts(text: str) -> set[float]:
    """Todas las lecturas posibles de cada número del texto (formato español e inglés), en
    valor absoluto: «1.234,56» → 1234.56; «12.99» → 12.99; «1.234» → 1234 y 1.234."""
    out: set[float] = set()
    for tok in _NUM.findall(text.replace("−", "-")):
        tok = tok.lstrip("-")
        candidates = {tok.replace(".", "").replace(",", "."), tok.replace(",", "")}
        if tok.count(",") == 1 and "." not in tok:
            candidates.add(tok.replace(",", "."))
        if tok.count(".") == 1 and "," not in tok:
            candidates.add(tok)
        for c in candidates:
            try:
                out.add(abs(float(c)))
            except ValueError:
                pass
    return out


def has_value(found: set[float], expected: float) -> bool:
    return any(abs(f - abs(expected)) <= TOL for f in found)


def tool_numbers(rec: RunRecord) -> set[float]:
    """Números presentes en las salidas de las herramientas: céntimos (÷100) y euros."""
    nums: set[float] = set()
    for tc in rec.tool_calls:
        if tc.is_error:
            continue
        for tok in re.findall(r"(?<![\d.,])-?\d+(?![\d.,])", tc.result):  # enteros: céntimos
            nums.add(abs(int(tok)) / 100)
        nums |= amounts(tc.result)  # importes con formato y resultados de calc
    return nums


@dataclass
class Score:
    case_id: str
    correct: bool
    numeric_ok: bool
    keywords_ok: bool
    missing_values: list[float] = field(default_factory=list)
    missing_keywords: list[list[str]] = field(default_factory=list)
    forbidden_found: list[str] = field(default_factory=list)
    expected_tool_used: bool = False
    pos_calls: int = 0
    distinct_sources: int = 0
    used_calc: bool = False
    cross_checked: bool = False
    figures: int = 0
    grounded_figures: int = 0
    self_verified_figures: int = 0
    tool_calls: int = 0
    tool_errors: int = 0
    turns: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    cost_usd: float = 0.0
    run_error: str = ""


def score(case: Case, rec: RunRecord) -> Score:
    s = rec.structured or {}
    figures = [f for f in s.get("figures", []) if isinstance(f, dict)]
    text = (
        rec.answer
        + " "
        + " ".join(f"{f.get('label', '')} {f.get('value_eur', '')}" for f in figures)
    )
    found = amounts(text) | {abs(float(f["value_eur"])) for f in figures
                             if isinstance(f.get("value_eur"), int | float)}  # fmt: skip
    t = norm(text)

    if case.abstain:
        missing_values: list[float] = []
        numeric_ok = bool(s.get("no_data")) or bool(_NO_DATA.search(t))
    else:
        missing_values = [v for v in case.values if not has_value(found, v)]
        numeric_ok = not missing_values
    missing_kw = [g for g in case.keywords if not any(norm(k) in t for k in g)]
    wrong = [rx for rx in case.forbidden if re.search(rx, t)]

    pos_calls = [tc for tc in rec.tool_calls if tc.name.startswith(f"mcp__{POS}__")]
    sources = {(tc.short, tuple(sorted((k, str(v)) for k, v in tc.input.items())))
               for tc in pos_calls if not tc.is_error}  # fmt: skip
    used_calc = any(tc.short == "calc" and not tc.is_error for tc in rec.tool_calls)
    seen = tool_numbers(rec)
    grounded = sum(
        1 for f in figures
        if isinstance(f.get("value_eur"), int | float) and has_value(seen, f["value_eur"])
    )  # fmt: skip
    u = rec.usage or {}
    return Score(
        case_id=case.id,
        correct=numeric_ok and not missing_kw and not wrong and not rec.is_error,
        numeric_ok=numeric_ok,
        keywords_ok=not missing_kw,
        missing_values=missing_values,
        missing_keywords=missing_kw,
        forbidden_found=wrong,
        expected_tool_used=any(tc.short in case.tools for tc in pos_calls) if case.tools else True,
        pos_calls=len(pos_calls),
        distinct_sources=len(sources),
        used_calc=used_calc,
        cross_checked=len(sources) >= 2,
        figures=len(figures),
        grounded_figures=grounded,
        self_verified_figures=sum(1 for f in figures if str(f.get("verified_with", "")).strip()),
        tool_calls=len(rec.tool_calls),
        tool_errors=sum(tc.is_error for tc in rec.tool_calls),
        turns=rec.num_turns,
        input_tokens=int(u.get("input_tokens") or 0),
        output_tokens=int(u.get("output_tokens") or 0),
        cache_read_tokens=int(u.get("cache_read_input_tokens") or 0),
        cache_write_tokens=int(u.get("cache_creation_input_tokens") or 0),
        cost_usd=float(rec.cost_usd or 0.0),
        run_error=rec.error if rec.is_error else "",
    )
