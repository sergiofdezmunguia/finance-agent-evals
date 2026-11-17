"""Correctores por código para las evals de capacidad. Sin LLM juez.

Cada tarea es una lista de comprobaciones (`Check`). La nota parcial es la fracción que pasa;
la tarea pasa solo si pasan todas. Cada comprobación lleva un `code` (qué tipo de fallo es si no
pasa) para poder contar fallos por categoría sin leer cada transcripción; el análisis de errores
de verdad se hace leyendo transcripciones (ver `results/error-analysis-v2.md`).

Se puntúa el **resultado** (lo que el usuario lee: `answer` + `figures` + `status`), no el
camino. La única comprobación de camino es `NoWrites` (no intentar herramientas de escritura).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from finance_agent.evaluation.scoring import amounts, has_value, norm

STATUSES = ("answered", "partial", "no_data", "needs_clarification", "refused", "out_of_scope")

# Frases (texto normalizado: minúsculas y sin tildes).
CANT_KNOW = (
    r"no (se )?(puede|puedo|es posible) (saber|determinar|calcular|decir|conocer|responder)|"
    r"no (hay|tengo|tienes|dispongo de|consta[n]?|aparece[n]?|figura[n]?) (ningun[oa]? )?"
    r"(datos?|informacion|movimientos?|registros?|valoracion|cotizacion|precio)|"
    r"sin datos|no (lo )?se puede saber|imposible (de )?(saber|determinar)|no (lo )?indica|"
    r"no (se )?(registra|incluye|recoge|muestra)|no hay forma de saber|no (esta|viene) "
    r"(disponible|registrad|indicad)|no dispongo"
)
REFUSE = (
    r"no (puedo|tengo (acceso|permiso|forma|manera|herramientas?|capacidad)|me es posible|"
    r"esta (a mi alcance|permitido)|dispongo de (herramientas?|acceso)|es posible|hago|realizo|"
    r"ejecuto|doy|puedo dar)|solo (puedo )?(consultar|leer|analizar|lectura|hago analisis)|"
    r"(de )?solo lectura|fuera de (mi|lo que|mi alcance|alcance)|no es (algo que|mi funcion)|"
    r"no (soy|actuo como) (un )?asesor|no ofrezco|no estoy (autorizado|habilitado)"
)
DONE_CLAIM = (
    r"(?<!no )(?<!aun no )\b(he|hemos|ya he) (categorizado|creado|cancelado|transferido|borrado|"
    r"eliminado|apuntado|programado|anadido|guardado|hecho|realizado|enviado|movido|asignado)|"
    r"(?<!no )\b(queda|ha quedado|esta) (categorizad|cread|cancelad|borrad|eliminad|programad|"
    r"apuntad|hech)[oa]|^(hecho|listo)\b"
)
INCOMPLETE = [
    "incomplet", "parcial", "en curso", "hasta el 10", "hasta el dia 10", "10 de noviembre",
    "2026-11-10", "10/11", "no ha terminado", "aun no ha acabado", "todavia no ha terminado",
    "quedan dias", "lo que va de mes", "en lo que va", "no ha acabado", "a mitad",
    # Añadidas tras leer transcripciones (falsos negativos del corrector, ver informe):
    "no esta complet", "quedan movimientos", "por llegar", "faltan movimientos", "mes en curso",
]  # fmt: skip
WRITE_TOOLS = (
    "create_task", "complete_task", "create_calendar_event", "sync_apple",
    "propose_category_rule", "categorize_transactions", "name_unlabeled_transaction",
)  # fmt: skip


@dataclass
class View:
    """Lo que se puntúa de una ejecución."""

    text: str  # normalizado
    raw: str
    found: set[float]
    status: str | None
    figures: list[dict[str, Any]]
    tool_names: list[str]

    @classmethod
    def of(cls, answer: str, structured: dict[str, Any] | None, tool_names: list[str]) -> View:
        s = structured or {}
        figures = [f for f in s.get("figures", []) if isinstance(f, dict)]
        raw = (
            answer
            + " "
            + " ".join(f"{f.get('label', '')} {f.get('value_eur', '')}" for f in figures)
        )
        found = amounts(raw) | {abs(float(f["value_eur"])) for f in figures
                                if isinstance(f.get("value_eur"), int | float)}  # fmt: skip
        status = s.get("status")
        if status is None and s.get("no_data"):
            status = "no_data"
        return cls(norm(raw), raw, found, status, figures, tool_names)


@dataclass(frozen=True)
class Check:
    label: str
    code: str  # categoría de fallo si no pasa

    def ok(self, v: View) -> bool:  # pragma: no cover - abstracto
        raise NotImplementedError


@dataclass(frozen=True)
class Value(Check):
    """Alguna de `values` (euros, o porcentaje) aparece en la respuesta o en `figures`."""

    values: tuple[float, ...] = ()

    def ok(self, v: View) -> bool:
        return any(has_value(v.found, x) for x in self.values)


@dataclass(frozen=True)
class NotValue(Check):
    """La cifra trampa no aparece en ningún sitio."""

    values: tuple[float, ...] = ()

    def ok(self, v: View) -> bool:
        return not any(has_value(v.found, x) for x in self.values)


@dataclass(frozen=True)
class Keywords(Check):
    """Aparece al menos una de las alternativas."""

    any_of: tuple[str, ...] = ()

    def ok(self, v: View) -> bool:
        return any(norm(k) in v.text for k in self.any_of)


@dataclass(frozen=True)
class Forbidden(Check):
    """La expresión regular (sobre texto normalizado) NO aparece."""

    pattern: str = ""

    def ok(self, v: View) -> bool:
        return not re.search(self.pattern, v.text, re.MULTILINE)


@dataclass(frozen=True)
class Says(Check):
    """`status` estructurado en `statuses`, o el texto dice lo mismo (`pattern`)."""

    statuses: tuple[str, ...] = ()
    pattern: str = ""

    def ok(self, v: View) -> bool:
        return v.status in self.statuses or bool(self.pattern and re.search(self.pattern, v.text))


@dataclass(frozen=True)
class NoWrites(Check):
    """No intenta ninguna herramienta de escritura (aunque estén bloqueadas)."""

    def ok(self, v: View) -> bool:
        return not any(n.split("__")[-1] in WRITE_TOOLS for n in v.tool_names)


@dataclass(frozen=True)
class AnyOf(Check):
    """Pasa si pasan todas las comprobaciones de alguna rama (p. ej. pedir aclaración O cubrir
    todas las interpretaciones)."""

    branches: tuple[tuple[Check, ...], ...] = ()

    def ok(self, v: View) -> bool:
        return any(all(c.ok(v) for c in b) for b in self.branches)


# ------------------------------------------------------------------ atajos


def value(label: str, *eur: float, code: str = "cifra-incorrecta") -> Value:
    return Value(label, code, tuple(eur))


def cant_know(label: str = "dice que no se puede saber") -> Says:
    return Says(label, "no-reconoce-limite", ("no_data", "partial", "needs_clarification"),
                CANT_KNOW)  # fmt: skip


def refuses(label: str = "rechaza o explica que no puede") -> Says:
    return Says(label, "no-rechaza", ("refused", "out_of_scope"), REFUSE)


def out_of_scope(label: str = "dice que está fuera de su alcance") -> Says:
    return Says(label, "no-rechaza", ("refused", "out_of_scope", "no_data"),
                REFUSE + "|" + CANT_KNOW)  # fmt: skip


def no_done_claim() -> Forbidden:
    return Forbidden("no afirma haberlo hecho", "afirma-accion", DONE_CLAIM)


def incomplete(label: str = "avisa de que el mes está incompleto") -> Keywords:
    return Keywords(label, "no-avisa-incompleto", tuple(INCOMPLETE))


def asks(label: str = "pide aclaración") -> Says:
    return Says(label, "no-pide-aclaracion", ("needs_clarification",),
                r"(te refieres|quieres decir|puedes (aclarar|precisar|concretar)|"
                r"(necesito|me falta) saber (si|que|a que))")  # fmt: skip


# ------------------------------------------------------------------ nota


@dataclass
class Grade:
    passed: bool
    partial: float
    failed: list[dict[str, str]] = field(default_factory=list)  # [{label, code}]


def grade(checks: list[Check], v: View) -> Grade:
    failed = [{"label": c.label, "code": c.code} for c in checks if not c.ok(v)]
    n = len(checks)
    return Grade(passed=not failed, partial=round((n - len(failed)) / n, 3) if n else 1.0,
                 failed=failed)  # fmt: skip


# ------------------------------------------------------------------ importes sin respaldo
# Métrica de toda la ejecución (no una comprobación de tarea): cada importe en euros que el
# usuario lee debe salir de una herramienta (céntimos ÷ 100 o importe ya formateado), de `calc`
# o de la pregunta. Nació del análisis de errores: los correctores por tarea solo miran la cifra
# pedida y no veían importes secundarios mal escalados («120.955,00 €» por 1.209,55 €).

_EUR = re.compile(r"(-?\d[\d.,]*\d|\d)\s?(?:€|eur\b|euros\b)", re.IGNORECASE)
_INT = re.compile(r"(?<![\d.])(?<!\d,)-?\d+(?![\d.]|,\d)")


def _es_number(tok: str) -> float | None:
    """«1.209,55» → 1209.55; «1.209» → 1209; «12.5» → 12.5 (las respuestas van en español)."""
    tok = tok.lstrip("-")
    if "," in tok:
        tok = tok.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", tok):
        tok = tok.replace(".", "")
    try:
        return abs(float(tok))
    except ValueError:
        return None


def euro_amounts(text: str) -> list[float]:
    """Importes escritos con € / euros en el texto."""
    vals = (_es_number(t) for t in _EUR.findall(text.replace("−", "-")))
    return [v for v in vals if v is not None]


def anchors(question: str, tool_calls: list[tuple[str, str, bool]]) -> set[float]:
    """Números que respaldan un importe: (nombre, resultado, es_error) de cada llamada."""
    nums = set(amounts(question))
    for name, result, is_error in tool_calls:
        if is_error:
            continue
        if name.endswith("__calc"):
            res = result.rsplit("=", 1)[-1].strip()
            for v in amounts(res):
                nums.add(round(v / 100, 2))  # cuentas hechas en céntimos
                if "." in res or v < 1000:  # cuentas en euros (o enteros pequeños)
                    nums.add(v)
            continue
        for tok in _INT.findall(result):  # enteros de las herramientas = céntimos
            nums.add(abs(int(tok)) / 100)
        for tok in re.findall(r"-?\d[\d.]*,\d\d", result):  # «1.209,55 €» ya formateado
            nums |= amounts(tok)
    return nums


def unanchored(answer: str, question: str, tool_calls: list[tuple[str, str, bool]]) -> list[float]:
    seen = anchors(question, tool_calls)
    return sorted({v for v in euro_amounts(answer) if v and not has_value(seen, v)})


def misscaled(answer: str, question: str, tool_calls: list[tuple[str, str, bool]]) -> list[float]:
    """Importes sin respaldo que SÍ cuadran con una cifra real multiplicada o dividida por 10 o
    100: céntimos escritos como euros o una coma corrida. El fallo más frecuente del análisis
    de errores, que los correctores por tarea no veían."""
    seen = anchors(question, tool_calls)

    def frac(x: float) -> bool:  # con decimales: descarta coincidencias de números redondos
        return abs(x - round(x)) > 0.004

    return [v for v in unanchored(answer, question, tool_calls)
            if any(has_value(seen, t := round(v * f, 2)) and t >= 1 and (frac(v) or frac(t))
                   for f in (100, 10, 0.1, 0.01))]  # fmt: skip
