"""Respuestas correctas calculadas desde la especificación sintética (`synthetic.py`).

Independiente de Personal OS a propósito: si la herramienta y la verdad discrepan, el fallo
está en una de las dos y los tests lo destapan, en vez de evaluar al agente contra su propia
herramienta.

`Truth(dataset)` calcula sobre un dataset («base» o «v2»); las funciones de módulo son las de
la base (las usan las evals de regresión).
"""

from __future__ import annotations

from collections import defaultdict

from finance_agent.synthetic import DATASETS, Mov

INCOME = {"nomina", "otros-ingresos", "intereses", "bonificaciones"}
TRANSFER = {"traspaso", "inversion"}
PARENT = {  # subcategoría → principal (las de la base sembrada por Personal OS)
    "alquiler": "vivienda", "hogar": "vivienda",
    "electricidad": "suministros", "agua": "suministros", "telefono-internet": "suministros",
    "combustible": "transporte", "vuelos": "transporte", "taxi-vtc": "transporte",
    "transporte-publico": "transporte", "parking-peajes": "transporte",
    "mantenimiento-coche": "transporte",
    "alojamiento-viajes": "ocio", "farmacia": "salud", "seguros-salud": "salud",
    "intereses": "otros-ingresos", "bonificaciones": "otros-ingresos",
}  # fmt: skip


class Truth:
    def __init__(self, dataset: str = "base"):
        self.ds = DATASETS[dataset]
        plan = [Mov(t.date, f"Operar: {t.isin}", -(t.cost_cents + t.fee_cents), "inversion")
                for t in self.ds.trades]  # fmt: skip
        self.santander = self.ds.santander
        self.tr_cash = self.ds.tr_cash
        self.trades = self.ds.trades
        self.all: list[Mov] = self.ds.santander + self.ds.tr_cash + plan
        self.tr_all: list[Mov] = self.ds.tr_cash + plan

    def in_month(self, month: str, movs: list[Mov] | None = None) -> list[Mov]:
        return [m for m in (self.all if movs is None else movs) if m.date.startswith(month)]

    def expense_total(self, month: str) -> int:
        """Gasto del mes en céntimos positivos: todo cargo/abono que no es ingreso ni traspaso
        (lo no categorizado cuenta como gasto; las devoluciones restan en su categoría)."""
        return -sum(m.cents for m in self.in_month(month) if m.category not in INCOME | TRANSFER)

    def income_total(self, month: str) -> int:
        return sum(m.cents for m in self.in_month(month) if m.category in INCOME)

    def net(self, month: str) -> int:
        return self.income_total(month) - self.expense_total(month)

    def by_parent(self, month: str) -> dict[str, int]:
        out: dict[str, int] = defaultdict(int)
        for m in self.in_month(month):
            if m.category and m.category not in INCOME | TRANSFER:
                out[PARENT.get(m.category, m.category)] += -m.cents
        return dict(out)

    def by_category(self, month: str, category: str) -> int:
        """Gasto neto de una categoría (principal o sub) en céntimos positivos."""
        return -sum(
            m.cents for m in self.in_month(month)
            if m.category == category or PARENT.get(m.category or "") == category
        )  # fmt: skip

    def by_category_months(self, months: list[str], category: str) -> int:
        return sum(self.by_category(m, category) for m in months)

    def search(self, text: str, months: list[str] | None = None) -> list[Mov]:
        t = text.lower()
        return [m for m in self.all if t in m.description.lower()
                and (months is None or m.date[:7] in months)]  # fmt: skip

    def uncategorized(self, month: str) -> list[Mov]:
        return [m for m in self.in_month(month) if m.category is None]

    def plan_contributed(self, months: list[str]) -> int:
        return sum(t.cost_cents + t.fee_cents for t in self.trades
                   if t.plan and t.date[:7] in months)  # fmt: skip

    def invested(self, months: list[str], isin: str | None = None) -> int:
        """Todo lo invertido (plan + compras sueltas, con comisión) en esos meses."""
        return sum(t.cost_cents + t.fee_cents for t in self.trades
                   if t.date[:7] in months and (isin is None or t.isin == isin))  # fmt: skip

    def manual_invested(self) -> int:
        return sum(t.cost_cents + t.fee_cents for t in self.trades if not t.plan)

    def tr_cash_balance(self, until: str) -> int:
        """Efectivo de Trade Republic al final del día `until` (YYYY-MM-DD)."""
        return sum(m.cents for m in self.tr_all if m.date <= until)

    def transfers_out_to_tr(self, months: list[str]) -> int:
        return -sum(m.cents for m in self.santander
                    if "a favor de trade republic" in m.description.lower()
                    and m.date[:7] in months)  # fmt: skip

    def transfers_in_tr(self, months: list[str]) -> int:
        return sum(m.cents for m in self.tr_cash
                   if m.category == "traspaso" and m.date[:7] in months)  # fmt: skip

    def interest(self, months: list[str] | None = None) -> int:
        return sum(m.cents for m in self.tr_cash if m.category == "intereses"
                   and (months is None or m.date[:7] in months))  # fmt: skip


BASE = Truth("base")
ALL = BASE.all
in_month = BASE.in_month
expense_total = BASE.expense_total
income_total = BASE.income_total
net = BASE.net
by_parent = BASE.by_parent
by_category = BASE.by_category
search = BASE.search
uncategorized = BASE.uncategorized
plan_contributed = BASE.plan_contributed
manual_invested = BASE.manual_invested
