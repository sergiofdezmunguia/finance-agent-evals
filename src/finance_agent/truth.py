"""Respuestas correctas calculadas desde la especificación sintética (`synthetic.py`).

Independiente de Personal OS a propósito: si la herramienta y la verdad discrepan, el fallo
está en una de las dos y los tests lo destapan, en vez de evaluar al agente contra su propia
herramienta.
"""

from __future__ import annotations

from collections import defaultdict

from finance_agent.synthetic import SANTANDER, TR_CASH, TRADES, Mov

INCOME = {"nomina", "otros-ingresos"}
TRANSFER = {"traspaso", "inversion"}
PARENT = {  # subcategoría → principal (las de la base sembrada por Personal OS)
    "alquiler": "vivienda", "hogar": "vivienda",
    "electricidad": "suministros", "agua": "suministros", "telefono-internet": "suministros",
    "combustible": "transporte", "vuelos": "transporte", "taxi-vtc": "transporte",
    "transporte-publico": "transporte", "parking-peajes": "transporte",
    "mantenimiento-coche": "transporte",
    "alojamiento-viajes": "ocio", "farmacia": "salud", "seguros-salud": "salud",
}  # fmt: skip


def _plan_movs() -> list[Mov]:
    return [Mov(t.date, f"Operar: {t.isin}", -(t.cost_cents + t.fee_cents), "inversion")
            for t in TRADES]  # fmt: skip


ALL: list[Mov] = SANTANDER + TR_CASH + _plan_movs()


def in_month(month: str, movs: list[Mov] = ALL) -> list[Mov]:
    return [m for m in movs if m.date.startswith(month)]


def expense_total(month: str) -> int:
    """Gasto del mes en céntimos positivos: todo cargo/abono que no es ingreso ni traspaso
    (lo no categorizado cuenta como gasto)."""
    return -sum(m.cents for m in in_month(month) if m.category not in INCOME | TRANSFER)


def income_total(month: str) -> int:
    return sum(m.cents for m in in_month(month) if m.category in INCOME)


def net(month: str) -> int:
    return income_total(month) - expense_total(month)


def by_parent(month: str) -> dict[str, int]:
    out: dict[str, int] = defaultdict(int)
    for m in in_month(month):
        if m.category and m.category not in INCOME | TRANSFER:
            out[PARENT.get(m.category, m.category)] += -m.cents
    return dict(out)


def by_category(month: str, category: str) -> int:
    """Gasto de una categoría (principal o sub) en céntimos positivos."""
    return -sum(
        m.cents for m in in_month(month)
        if m.category == category or PARENT.get(m.category or "") == category
    )  # fmt: skip


def search(text: str, months: list[str] | None = None) -> list[Mov]:
    t = text.lower()
    return [m for m in ALL if t in m.description.lower()
            and (months is None or m.date[:7] in months)]  # fmt: skip


def uncategorized(month: str) -> list[Mov]:
    return [m for m in in_month(month) if m.category is None]


def plan_contributed(months: list[str]) -> int:
    return sum(t.cost_cents + t.fee_cents for t in TRADES if t.plan and t.date[:7] in months)


def manual_invested() -> int:
    return sum(t.cost_cents + t.fee_cents for t in TRADES if not t.plan)
