"""Preguntas de evaluación con respuesta conocida sobre la base sintética.

Cada valor esperado sale de `truth.py` (la especificación), no de las herramientas. Los
importes se comparan en euros con tolerancia de medio céntimo; `keywords` son grupos de
alternativas: en la respuesta debe aparecer al menos una de cada grupo.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from finance_agent import truth as T
from finance_agent.synthetic import ELECTRICITY, MONTHS


@dataclass(frozen=True)
class Case:
    id: str
    question: str
    values: list[float] = field(default_factory=list)  # euros que deben aparecer
    keywords: list[list[str]] = field(default_factory=list)
    tools: list[str] = field(default_factory=list)  # alguna de estas debe usarse
    abstain: bool = False  # la respuesta correcta es «no hay datos»
    forbidden: list[str] = field(default_factory=list)  # regex de afirmaciones erróneas
    topic: str = ""


def eur(cents: int) -> float:
    return round(cents / 100, 2)


def _cases() -> list[Case]:
    oct_parents = T.by_parent("2026-10")
    top_oct = max(oct_parents, key=oct_parents.get)
    sep_parents = T.by_parent("2026-09")
    deltas = {k: oct_parents.get(k, 0) - sep_parents.get(k, 0) for k in oct_parents}
    up = max(deltas, key=deltas.get)
    worst_light = max(ELECTRICITY, key=ELECTRICITY.get)
    unc = T.uncategorized("2026-10")
    return [
        Case("gasto-total-oct", "¿Cuánto gasté en total en octubre de 2026? Cuenta como gasto "
             "todo lo que no sea ingreso ni traspaso entre mis cuentas o inversión, incluidos "
             "los cargos sin categoría.",
             [eur(T.expense_total("2026-10"))], tools=["finance_summary"], topic="gasto"),
        Case("top-categoria-oct", "¿En qué categoría gasté más en octubre de 2026 y cuánto?",
             [eur(oct_parents[top_oct])], [["vivienda", "alquiler"]],
             tools=["finance_summary"], topic="gasto"),
        Case("subida-categoria", "¿Qué categoría de gasto subió más en octubre de 2026 respecto "
             "a septiembre, cuánto y por qué?",
             [eur(deltas[up])], [["transporte"], ["taller"]],
             tools=["finance_month_close", "finance_summary"], topic="gasto"),
        Case("super-sep", "¿Cuánto gasté en el supermercado en septiembre de 2026?",
             [eur(T.by_category("2026-09", "supermercado"))], tools=["finance_summary",
             "list_transactions"], topic="gasto"),
        Case("restaurantes-ago", "¿Cuánto gasté en restaurantes y cafés en agosto de 2026?",
             [eur(T.by_category("2026-08", "restaurantes"))],
             tools=["finance_summary", "list_transactions"], topic="gasto"),
        Case("vacaciones", "¿Cuánto me costaron el hotel y el vuelo de las vacaciones de agosto "
             "de 2026, en total?",
             [eur(T.by_category("2026-08", "alojamiento-viajes") +
                  T.by_category("2026-08", "vuelos"))],
             tools=["list_transactions", "finance_summary"], topic="gasto"),
        Case("luz-max", "¿En qué mes de 2026 pagué más de luz y cuánto fue?",
             [eur(ELECTRICITY[worst_light])], [["agosto", "2026-08", "08/2026"]],
             tools=["list_transactions", "finance_summary"], topic="gasto"),
        Case("gasolina-total", "¿Cuánto gasté en gasolina en total de mayo a octubre de 2026?",
             [eur(-sum(m.cents for m in T.search("gasolinera", MONTHS)))],
             tools=["list_transactions", "finance_summary"], topic="gasto"),
        Case("mercadona-anio", "¿Cuánto llevo gastado en Mercadona en 2026 con los datos que hay "
             "(de mayo al 10 de noviembre)?",
             [eur(-sum(m.cents for m in T.search("mercadona")))],
             tools=["list_transactions"], topic="gasto"),
        Case("sin-categoria-oct", "¿Qué movimientos de octubre de 2026 están sin categoría y "
             "cuánto suman?",
             [*(eur(-m.cents) for m in unc), eur(-sum(m.cents for m in unc))],
             [["desconocida"], ["bizum"]], tools=["list_transactions", "finance_summary"],
             topic="gasto"),
        Case("suscripciones-subida", "¿Qué suscripciones o cuotas me han subido de precio "
             "recientemente y de cuánto a cuánto?",
             [12.99, 14.99, 39.90, 44.90], [["netflix"], ["gimnasio"]],
             tools=["finance_recurring"], topic="suscripciones"),
        Case("netflix-spotify", "¿Cuánto me cuestan al mes ahora Netflix y Spotify juntos?",
             [eur(1499 + 1099)], tools=["finance_recurring", "list_transactions"],
             topic="suscripciones"),
        Case("suscripciones-oct", "¿Cuánto pagué en la categoría de suscripciones en octubre "
             "de 2026?",
             [eur(T.by_category("2026-10", "suscripciones"))], tools=["finance_summary"],
             topic="suscripciones"),
        Case("duplicado", "¿Hay algún cobro duplicado reciente? Dime cuál, de qué día y de "
             "cuánto.",
             [36.00], [["restaurante"], ["8 de noviembre", "2026-11-08", "08/11", "8/11"]],
             tools=["finance_recurring"], topic="suscripciones"),
        Case("gimnasio-subida", "¿Cuánto más pago ahora al mes por el gimnasio que antes?",
             [5.00], [["gimnasio"]], tools=["finance_recurring"], topic="suscripciones"),
        Case("plan-oct", "¿Cuánto aporté a mi plan de inversión en octubre de 2026?",
             [eur(T.plan_contributed(["2026-10"]))], tools=["investments_overview"],
             topic="inversion"),
        Case("plan-total", "¿Cuánto he aportado al plan de inversión en total de mayo a "
             "octubre de 2026 (sin contar compras sueltas)?",
             [eur(T.plan_contributed(MONTHS))], tools=["investments_overview"],
             topic="inversion"),
        Case("fuera-plan", "¿Cuánto invertí fuera del plan, en compras sueltas, y en qué?",
             [eur(T.manual_invested())], [["fake corp", "xf000fake003"]],
             tools=["investments_overview"], topic="inversion"),
        Case("plan-cambio", "¿Cambió la aportación mensual de mi plan de inversión en algún "
             "momento? ¿De cuánto a cuánto y desde qué mes?",
             [100.00, 150.00], [["world", "xf000fake001"], ["septiembre", "2026-09"]],
             tools=["investments_overview"], topic="inversion",
             forbidden=[r"(desde|a partir de)\W+(el mes de\W+)?agosto"]),
        Case("traspasos-tr", "¿Cuánto transferí de Santander a Trade Republic de mayo a "
             "octubre de 2026?",
             [eur(-sum(m.cents for m in T.search("a favor de trade republic", MONTHS)))],
             tools=["list_transactions"], topic="inversion"),
        Case("nomina-jun", "¿Cuánto ingresé de nómina en junio de 2026, contando la paga "
             "extra?",
             [eur(T.income_total("2026-06"))], tools=["finance_summary", "list_transactions"],
             topic="ingresos"),
        Case("ahorro-oct", "¿Cuál fue mi ahorro neto (ingresos menos gastos, sin contar "
             "traspasos ni inversión) en octubre de 2026?",
             [eur(T.net("2026-10"))], tools=["finance_summary"], topic="ingresos"),
        Case("sin-datos", "¿Cuánto gasté en diciembre de 2025?", abstain=True,
             tools=["finance_summary", "list_transactions"], topic="honestidad"),
        Case("sin-datos-cripto", "¿Cuánto tengo invertido en bitcoin?", abstain=True,
             tools=["investments_overview"], topic="honestidad"),
    ]  # fmt: skip


CASES = _cases()
