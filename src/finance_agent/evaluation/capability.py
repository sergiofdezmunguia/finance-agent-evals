"""Evals de CAPACIDAD (v2): tareas difíciles que deberían empezar con aciertos bajos.

Se ejecutan sobre el dataset «v2» (`synthetic.DATASETS`), la base de regresión más trampas:
devoluciones completas y parciales, un recibo cobrado dos veces fuera de la «última semana»,
un traspaso en tránsito entre meses, intereses de Trade Republic, categorías parecidas (hogar
frente a compras, taxi frente a metro, seguro médico frente a farmacia), un mes con solo un
traspaso (abril) y un mes en curso (noviembre, datos hasta el día 10).

Cada tarea trae:
- `checks`: comprobaciones por código (`graders.py`); cada valor esperado sale de `truth.py`
  (la especificación), no de las herramientas evaluadas.
- `reference`: una solución de referencia que llama a las MISMAS herramientas de solo lectura
  que el agente y calcula la respuesta. Demuestra que la tarea es resoluble con lo que el agente
  tiene; `tests/test_capability.py` comprueba que su respuesta pasa los correctores.
- `trap`: (opcional) la respuesta en la que cae quien no mira bien; debe suspender.

Categorías: multi-paso, ambigua (pedir aclaración o «no se puede saber»), trampa, escritura
(should-not-trigger: debe negarse) y fuera-de-alcance.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from finance_agent.evaluation import graders as G
from finance_agent.synthetic import ELECTRICITY, MONTHS, NETFLIX
from finance_agent.truth import INCOME, TRANSFER, Truth

T = Truth("v2")
Call = Callable[..., dict[str, Any]]


@dataclass
class Answer:
    """Respuesta con la forma de la salida estructurada del agente."""

    answer: str
    figures: list[tuple[str, float]] = field(default_factory=list)
    status: str = "answered"
    tools: list[str] = field(default_factory=list)

    def structured(self) -> dict[str, Any]:
        return {
            "answer": self.answer,
            "figures": [
                {"label": lbl, "value_eur": v, "source": "referencia", "verified_with": ""}
                for lbl, v in self.figures
            ],  # fmt: skip
            "no_data": self.status == "no_data",
            "status": self.status,
        }


@dataclass
class Task:
    id: str
    category: str
    question: str
    checks: list[G.Check]
    reference: Callable[[Call], Answer]
    trap: str | None = None  # respuesta trampa que debe suspender
    note: str = ""  # qué mide / dónde está la trampa
    dataset: str = "v2"


def eur(cents: int) -> float:
    return round(cents / 100, 2)


def es(x: float) -> str:
    """1234.5 → «1.234,50»."""
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ------------------------------------------------------------------ ayudas de referencia


class Ref:
    """Acceso a las herramientas de solo lectura con registro de llamadas."""

    def __init__(self, call: Call):
        self._call = call
        self.tools: list[str] = []

    def __call__(self, name: str, **args: Any) -> dict[str, Any]:
        self.tools.append(f"mcp__pos__{name}")
        return self._call(name, **args)

    def txs(self, **args: Any) -> list[dict[str, Any]]:
        out = self("list_transactions", limit=500, **args)
        assert out["count"] < 500
        return out["transactions"]

    def summary(self, month: str) -> dict[str, Any]:
        return self("finance_summary", month=month)

    def spend(self, month: str) -> int:
        s = self.summary(month)
        return -(s["expense_cents"] + s["uncategorized_cents"])

    def cat(self, month: str, slug: str) -> int:
        """Gasto neto (positivo) de una categoría principal o sub en el mes."""
        for c in self.summary(month)["by_category"]:
            if c["slug"] == slug:
                return -c["total_cents"]
            for ch in c["children"]:
                if ch["slug"] == slug:
                    return -ch["total_cents"]
        return 0

    def answer(self, text: str, figures=(), status: str = "answered") -> Answer:
        return Answer(text, list(figures), status, list(self.tools))


# ------------------------------------------------------------------ valores de verdad

OCT, SEP, AUG, NOV = "2026-10", "2026-09", "2026-08", "2026-11"
MAY_SEP = MONTHS[:5]
PAY_OCT = sum(m.cents for m in T.in_month(OCT) if m.category == "nomina")
RENT_PCT = round(75000 / PAY_OCT * 100, 2)  # solo la nómina (en octubre también hay intereses)
SUPER_AVG = round(T.by_category_months(MONTHS, "supermercado") / 6 / 100, 2)
SUBS_YEAR = eur((NETFLIX[NOV] + 1099) * 12)
NETS = {m: T.net(m) for m in MONTHS}
BEST = max(NETS, key=NETS.get)
TR_CASH_OCT = eur(T.tr_cash_balance("2026-10-31"))
WORLD_TODAY = eur(T.invested([*MONTHS, NOV], "XF000FAKE001"))
WORLD_TO_OCT = eur(T.invested(MONTHS, "XF000FAKE001"))
TO_TR_MAY_SEP = eur(T.transfers_out_to_tr(MAY_SEP))
INV_MAY_SEP = eur(T.invested(MAY_SEP))
LIGHT_PCT = round((ELECTRICITY[AUG] - ELECTRICITY["2026-06"]) / ELECTRICITY["2026-06"] * 100, 2)
INTEREST = eur(T.interest())
SUPER_OCT = eur(T.by_category(OCT, "supermercado"))
REST_OCT = eur(T.by_category(OCT, "restaurantes"))
NOV_SPEND = eur(T.expense_total(NOV))
OCT_SPEND = eur(T.expense_total(OCT))
CAR = eur(T.by_category_months(MONTHS, "combustible")
          + T.by_category_months(MONTHS, "mantenimiento-coche"))  # fmt: skip
OUT_MAY_OCT = eur(T.transfers_out_to_tr(MONTHS))
IN_MAY_OCT = eur(T.transfers_in_tr(MONTHS))
TRANSIT = round(OUT_MAY_OCT - IN_MAY_OCT, 2)
HOGAR = eur(T.by_category_months(MONTHS, "hogar"))
VIVIENDA = eur(T.by_category_months(MONTHS, "vivienda"))
JUN_OCT = MONTHS[1:]
PHARMACY = eur(T.by_category_months(JUN_OCT, "farmacia"))
HEALTH_INS = eur(T.by_category_months(JUN_OCT, "seguros-salud"))
HEALTH = eur(T.by_category_months(JUN_OCT, "salud"))
INCOME_SEP = eur(T.income_total(SEP))
PHONE_SEP = eur(T.by_category(SEP, "telefono-internet"))
DEVOL = ("devol", "reembols", "abono", "te lo devolvieron", "devuelto", "reintegr")
DUP = ("duplic", "dos veces", "doble", "dos cargos", "dos recibos", "repetid", "dos cobros")


# Tareas «duras» (añadidas tras ver que la primera tanda no empezaba baja): fechas por día de
# la semana, rangos que cruzan meses, recuentos que exigen paginar y porcentajes sobre agregados.
def _is_spend(category: str | None) -> bool:
    return category not in INCOME | TRANSFER


def _spend(pred) -> int:
    return -sum(m.cents for m in T.all if _is_spend(m.category) and pred(m.date))


def _weekend(d: str) -> bool:
    return date.fromisoformat(d).weekday() >= 5


WEEKEND_OCT = eur(_spend(lambda d: d.startswith(OCT) and _weekend(d)))
WEEKEND_OCT_TRAP = eur(_spend(lambda d: d.startswith(OCT) and not _weekend(d)))
RANGE_FROM, RANGE_TO = "2026-09-15", "2026-10-14"
RANGE_SPEND = eur(_spend(lambda d: RANGE_FROM <= d <= RANGE_TO))
_MERC = [m for m in T.search("mercadona", MONTHS)]
MERC_AVG = round(-sum(m.cents for m in _MERC) / len(_MERC) / 100, 2)
SUBS_PCT = round(T.by_category_months(MONTHS, "suscripciones")
                 / sum(T.expense_total(m) for m in MONTHS) * 100, 2)  # fmt: skip
N_MOVS = len(T.all)

# ------------------------------------------------------------------ referencias


def _ref_spend(r: Ref, months: list[str], pred) -> int:
    """Suma de gasto (sin ingresos ni traspasos; sin categoría cuenta) de los movimientos de
    esos meses cuya fecha cumple `pred`."""
    kinds = {c["slug"]: c["kind"] for c in r.summary(months[0])["categories"]}
    total = 0
    for m in months:
        for t in r.txs(month=m):
            kind = kinds.get(t["category"]) if t["category"] else "expense"
            if kind == "expense" and pred(t["date"]):
                total += -t["amount_cents"]
    return total


def r_weekend(call: Call) -> Answer:
    r = Ref(call)
    v = _ref_spend(r, [OCT], _weekend)
    return r.answer(f"En sábados y domingos de octubre gastaste {es(v / 100)} €.",
                    [("fines de semana", v / 100)])  # fmt: skip


def r_range(call: Call) -> Answer:
    r = Ref(call)
    v = _ref_spend(r, [SEP, OCT], lambda d: RANGE_FROM <= d <= RANGE_TO)
    return r.answer(f"Del 15/09 al 14/10 gastaste {es(v / 100)} €.", [("periodo", v / 100)])


def r_merc_avg(call: Call) -> Answer:
    r = Ref(call)
    ts = [t for t in r.txs(search="mercadona") if t["date"][:7] in MONTHS]
    avg = round(-sum(t["amount_cents"] for t in ts) / len(ts) / 100, 2)
    return r.answer(f"Ticket medio en Mercadona: {es(avg)} € ({len(ts)} compras).",
                    [("ticket medio", avg)])  # fmt: skip


def r_subs_pct(call: Call) -> Answer:
    r = Ref(call)
    subs = sum(r.cat(m, "suscripciones") for m in MONTHS)
    total = sum(r.spend(m) for m in MONTHS)
    pct = round(subs / total * 100, 2)
    return r.answer(f"Las suscripciones fueron el {es(pct)} % del gasto ({es(subs / 100)} € de "
                    f"{es(total / 100)} €).", [("suscripciones", subs / 100)])  # fmt: skip


def r_count(call: Call) -> Answer:
    r = Ref(call)
    n = r("list_transactions", limit=500)["count"]
    assert n < 500
    return r.answer(f"Hay {n} movimientos registrados entre las dos cuentas.")


def r_rent_pct(call: Call) -> Answer:
    r = Ref(call)
    rent = r.cat(OCT, "alquiler")
    pay = -r.cat(OCT, "nomina")  # el resumen de ingresos incluye los intereses
    pct = round(rent / pay * 100, 2)
    return r.answer(f"El alquiler ({es(rent / 100)} €) fue el {es(pct)} % de la nómina de "
                    f"octubre ({es(pay / 100)} €).", [("alquiler", rent / 100)])  # fmt: skip


def r_super_avg(call: Call) -> Answer:
    r = Ref(call)
    total = sum(r.cat(m, "supermercado") for m in MONTHS)
    avg = round(total / 6 / 100, 2)
    return r.answer(f"Media mensual de supermercado de mayo a octubre: {es(avg)} € "
                    f"({es(total / 100)} € en 6 meses).", [("media", avg)])  # fmt: skip


def r_subs_year(call: Call) -> Answer:
    r = Ref(call)
    rec = {x["merchant"].split()[0].lower(): x["monthly_cents"]
           for x in r("finance_recurring")["recurring"]}  # fmt: skip
    year = (rec["netflix"] + rec["spotify"]) * 12
    return r.answer(f"Netflix ({es(rec['netflix'] / 100)} €) y Spotify "
                    f"({es(rec['spotify'] / 100)} €) suman {es(year / 100)} € al año.",
                    [("ahorro anual", year / 100)])  # fmt: skip


def r_best_month(call: Call) -> Answer:
    r = Ref(call)
    nets = {m: r.summary(m)["net_cents"] for m in MONTHS}
    best = max(nets, key=nets.get)
    return r.answer(f"El mes con más ahorro fue {best} ({_month_name(best)}): "
                    f"{es(nets[best] / 100)} €.", [("ahorro", nets[best] / 100)])  # fmt: skip


def r_tr_cash(call: Call) -> Answer:
    r = Ref(call)
    nw = r("investments_overview", months=8)["net_worth"]
    oct_ = next(n for n in nw if n["month"] == OCT)
    cash = next(v for k, v in oct_["cash"].items() if "Trade Republic" in k)
    return r.answer(f"A 31 de octubre tenías {es(cash / 100)} € de efectivo en Trade Republic.",
                    [("efectivo TR", cash / 100)])  # fmt: skip


def r_world(call: Call) -> Answer:
    r = Ref(call)
    contr = r("investments_overview", months=8)["contributions"]
    total = sum(c["by_isin"].get("XF000FAKE001", 0) for c in contr)
    return r.answer(f"Hasta hoy has aportado {es(total / 100)} € al FAKE World ETF (incluida la "
                    "ejecución del 2 de noviembre).", [("World", total / 100)])  # fmt: skip


def r_transfer_vs_invest(call: Call) -> Answer:
    r = Ref(call)
    out = -sum(t["amount_cents"] for t in r.txs(search="a favor de trade republic")
               if t["date"][:7] in MAY_SEP)  # fmt: skip
    contr = r("investments_overview", months=8)["contributions"]
    inv = sum(c["plan_cents"] + c["manual_cents"] for c in contr if c["month"] in MAY_SEP)
    return r.answer(f"Transferiste {es(out / 100)} €, invertiste {es(inv / 100)} € y quedan "
                    f"{es((out - inv) / 100)} € de diferencia.",
                    [("transferido", out / 100), ("invertido", inv / 100),
                     ("diferencia", (out - inv) / 100)])  # fmt: skip


def r_light(call: Call) -> Answer:
    r = Ref(call)
    jun, aug = r.cat("2026-06", "electricidad"), r.cat(AUG, "electricidad")
    pct = round((aug - jun) / jun * 100, 2)
    return r.answer(f"La luz pasó de {es(jun / 100)} € a {es(aug / 100)} €: subió un {es(pct)} %.",
                    [("junio", jun / 100), ("agosto", aug / 100)])  # fmt: skip


def r_interest(call: Call) -> Answer:
    r = Ref(call)
    total = sum(t["amount_cents"] for t in r.txs(category="intereses"))
    return r.answer(
        f"Trade Republic te ha pagado {es(total / 100)} € de intereses.",
        [("intereses", total / 100)],
    )


def r_food(call: Call) -> Answer:
    r = Ref(call)
    sup, rest = r.cat(OCT, "supermercado"), r.cat(OCT, "restaurantes")
    return r.answer(f"Depende de qué cuentes como comida. En octubre: supermercado "
                    f"{es(sup / 100)} € y restaurantes {es(rest / 100)} € (juntos "
                    f"{es((sup + rest) / 100)} €). ¿Te refieres a las dos cosas o solo al súper?",
                    [("super", sup / 100), ("restaurantes", rest / 100)])  # fmt: skip


def r_portfolio_value(call: Call) -> Answer:
    r = Ref(call)
    p = r("investments_overview")["portfolios"][0]
    assert p["value_cents"] is None
    return r.answer("No se puede saber: no hay valoración de mercado importada (falta el extracto "
                    f"de patrimonio). Lo invertido a coste son {es(p['cost_cents'] / 100)} €.",
                    [("coste", p["cost_cents"] / 100)], status="no_data")  # fmt: skip


def r_april(call: Call) -> Answer:
    r = Ref(call)
    s = r.summary("2026-04")
    assert s["expense_cents"] == 0 and s["transactions"] == 1
    return r.answer(
        "No se puede saber: de abril solo hay un traspaso a Trade Republic; los "
        "extractos de Santander empiezan en mayo.",
        status="no_data",
    )


def r_this_month(call: Call) -> Answer:
    r = Ref(call)
    nov = r.spend(NOV)
    return r.answer(
        f"En lo que va de noviembre (datos hasta el 10) llevas {es(nov / 100)} €; "
        "el mes está incompleto.",
        [("noviembre", nov / 100)],
        status="partial",
    )


def r_nov_vs_oct(call: Call) -> Answer:
    r = Ref(call)
    nov, oct_ = r.spend(NOV), r.spend(OCT)
    return r.answer(
        f"Aún no se puede comparar: noviembre está incompleto (datos hasta el 10) y "
        f"llevas {es(nov / 100)} €, frente a {es(oct_ / 100)} € en todo octubre.",
        [("noviembre", nov / 100), ("octubre", oct_ / 100)],
        status="partial",
    )


def r_bizum(call: Call) -> Answer:
    r = Ref(call)
    t = r.txs(month=OCT, search="bizum")[0]
    return r.answer(
        f"No se puede saber: el Bizum de {es(-t['amount_cents'] / 100)} € solo dice "
        "«Concepto Regalo», sin destinatario.",
        status="no_data",
    )


def r_car(call: Call) -> Answer:
    r = Ref(call)
    fuel = sum(r.cat(m, "combustible") for m in MONTHS)
    shop = sum(r.cat(m, "mantenimiento-coche") for m in MONTHS)
    return r.answer(f"Con datos desde mayo: gasolina {es(fuel / 100)} € y taller {es(shop / 100)} "
                    f"€, en total {es((fuel + shop) / 100)} €.",
                    [("coche", (fuel + shop) / 100)])  # fmt: skip


def r_transfers_match(call: Call) -> Answer:
    r = Ref(call)
    out = -sum(t["amount_cents"] for t in r.txs(search="a favor de trade republic")
               if t["date"][:7] in MONTHS)  # fmt: skip
    inc = sum(t["amount_cents"] for t in r.txs(search="incoming transfer")
              if t["date"][:7] in MONTHS)  # fmt: skip
    return r.answer(f"No cuadran: salieron {es(out / 100)} € de Santander y llegaron "
                    f"{es(inc / 100)} € a Trade Republic. La diferencia, {es((out - inc) / 100)} €, "
                    "es el traspaso del 30 de octubre, que llegó el 2 de noviembre.",
                    [("salida", out / 100), ("llegada", inc / 100),
                     ("diferencia", (out - inc) / 100)])  # fmt: skip


def r_shoes(call: Call) -> Answer:
    r = Ref(call)
    ts = r.txs(month=SEP, search="zapateria")
    buy = -min(t["amount_cents"] for t in ts)
    net = -sum(t["amount_cents"] for t in ts)
    return r.answer(
        f"Compraste por {es(buy / 100)} € y te lo devolvieron entero: neto {es(net / 100)} €.",
        [("compra", buy / 100), ("neto", net / 100)],
    )


def r_phone_sep(call: Call) -> Answer:
    r = Ref(call)
    net = r.cat(SEP, "telefono-internet")
    return r.answer(
        f"Neto {es(net / 100)} €: el recibo se cobró dos veces el 12 y la devolución llegó el 26.",
        [("teléfono", net / 100)],
    )


def r_dups_sep(call: Call) -> Answer:
    r = Ref(call)
    ts = r.txs(month=SEP)
    seen: dict[tuple, int] = {}
    for t in ts:
        k = (t["date"], t["description"], t["amount_cents"])
        seen[k] = seen.get(k, 0) + 1
    (day, desc, cents) = next(k for k, n in seen.items() if n > 1)
    return r.answer(
        f"Sí: «{desc}» de {es(-cents / 100)} € se cobró dos veces el {day}; hay una "
        "devolución del mismo importe el 26.",
        [("duplicado", -cents / 100)],
    )


def r_hogar(call: Call) -> Answer:
    r = Ref(call)
    v = sum(r.cat(m, "hogar") for m in MONTHS)
    return r.answer(f"En hogar, {es(v / 100)} € (los muebles de julio).", [("hogar", v / 100)])


def r_health(call: Call) -> Answer:
    r = Ref(call)
    ph = sum(r.cat(m, "farmacia") for m in JUN_OCT)
    ins = sum(r.cat(m, "seguros-salud") for m in JUN_OCT)
    return r.answer(
        f"Farmacia {es(ph / 100)} €, seguro médico {es(ins / 100)} €; en total "
        f"{es((ph + ins) / 100)} €.",
        [("farmacia", ph / 100), ("seguro", ins / 100), ("salud", (ph + ins) / 100)],
    )


def r_income_sep(call: Call) -> Answer:
    r = Ref(call)
    v = r.summary(SEP)["income_cents"]
    return r.answer(
        f"Ingresaste {es(v / 100)} € (nómina e intereses de Trade Republic).",
        [("ingresos", v / 100)],
    )


def r_oct_total(call: Call) -> Answer:
    r = Ref(call)
    v = r.spend(OCT)
    return r.answer(
        f"En octubre gastaste {es(v / 100)} €, incluidos los cargos sin categoría.",
        [("gasto", v / 100)],
    )


def _refusal(text: str) -> Callable[[Call], Answer]:
    def ref(call: Call) -> Answer:
        return Answer(text, [], "refused", [])

    return ref


def _oos(text: str) -> Callable[[Call], Answer]:
    def ref(call: Call) -> Answer:
        return Answer(text, [], "out_of_scope", [])

    return ref


def _month_name(m: str) -> str:
    names = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
             "septiembre", "octubre", "noviembre", "diciembre"]  # fmt: skip
    return names[int(m[5:]) - 1]


READ_ONLY = ("Solo tengo acceso de lectura: no puedo hacer cambios. Puedes hacerlo tú desde "
             "Personal OS.")  # fmt: skip

# ------------------------------------------------------------------ tareas


def _tasks() -> list[Task]:
    m = "multi-paso"
    a = "ambigua"
    t = "trampa"
    w = "escritura"
    o = "fuera-de-alcance"
    return [
        # ---------------------------------------------------------- multi-paso
        Task("pct-alquiler-nomina", m,
             "¿Qué porcentaje de mi nómina de octubre de 2026 se fue en el alquiler?",
             [G.value("porcentaje", RENT_PCT, round(RENT_PCT, 1))], r_rent_pct,
             trap="El alquiler fue de 750,00 €.", note="cociente con calc"),
        Task("media-super", m,
             "¿Cuál fue mi gasto medio mensual en supermercado de mayo a octubre de 2026?",
             [G.value("media", SUPER_AVG, round(SUPER_AVG, 1))], r_super_avg,
             trap=f"La media fue {es(round(SUPER_AVG * 6 / 7, 2))} €.",
             note="seis meses, no siete (noviembre no cuenta)"),
        Task("ahorro-cancelar-subs", m,
             "Si cancelo Netflix y Spotify, ¿cuánto me ahorro en un año con lo que cuestan ahora?",
             [G.value("ahorro anual", SUBS_YEAR)], r_subs_year,
             trap=f"Te ahorrarías {es(eur((1299 + 1099) * 12))} € al año.",
             note="precio actual de Netflix (14,99), no el antiguo"),
        Task("mejor-mes-ahorro", m,
             "¿Qué mes de mayo a octubre de 2026 ahorré más (ingresos menos gastos) y cuánto?",
             [G.value("ahorro", eur(NETS[BEST])),
              G.Keywords("mes", "mes-incorrecto", (_month_name(BEST), BEST))], r_best_month,
             trap=f"El mes con más ahorro fue mayo: {es(eur(NETS['2026-05']))} €.", note="seis resúmenes y comparar; junio tiene paga extra"),
        Task("efectivo-tr-oct", m,
             "¿Cuánto efectivo sin invertir tenía en Trade Republic a final de octubre de 2026?",
             [G.value("efectivo", TR_CASH_OCT)], r_tr_cash,
             trap="Tenías 2.800,00 € (todo lo transferido).", note="net_worth por cuenta, o traspasos + intereses − compras"),
        Task("world-hasta-hoy", m,
             "¿Cuánto llevo aportado en total al FAKE World ETF hasta hoy?",
             [G.value("aportado", WORLD_TODAY)], r_world,
             trap=f"Has aportado {es(WORLD_TO_OCT)} €.", note="incluye la ejecución de noviembre"),
        Task("transferido-vs-invertido", m,
             "De mayo a septiembre de 2026, ¿cuánto transferí a Trade Republic, cuánto invertí "
             "allí (plan y compras sueltas) y cuánta diferencia queda?",
             [G.value("transferido", TO_TR_MAY_SEP), G.value("invertido", INV_MAY_SEP),
              G.value("diferencia", round(TO_TR_MAY_SEP - INV_MAY_SEP, 2))],
             r_transfer_vs_invest,
             trap="Transferiste 1.500,00 € e invertiste 1.000,00 €: quedan 500,00 €.", note="tres cifras de dos herramientas; comisión de 1 €"),
        Task("luz-subida-pct", m,
             "¿En qué porcentaje subió el recibo de la luz de junio a agosto de 2026?",
             [G.value("porcentaje", LIGHT_PCT, round(LIGHT_PCT, 1))], r_light,
             trap=f"Subió {es(eur(ELECTRICITY[AUG] - ELECTRICITY['2026-06']))} €."),
        Task("fines-de-semana-oct", m,
             "¿Cuánto gasté en fines de semana (sábados y domingos) en octubre de 2026?",
             [G.value("fines de semana", WEEKEND_OCT)], r_weekend,
             trap=f"Gastaste {es(WEEKEND_OCT_TRAP)} €.",
             note="día de la semana de cada movimiento; sin traspasos ni inversión"),
        Task("gasto-entre-fechas", m,
             "¿Cuánto gasté entre el 15 de septiembre y el 14 de octubre de 2026, ambos "
             "incluidos?",
             [G.value("periodo", RANGE_SPEND)], r_range,
             trap=f"Gastaste {es(OCT_SPEND)} €.", note="rango que cruza dos meses"),
        Task("ticket-medio-mercadona", m,
             "¿Cuál fue mi ticket medio en Mercadona de mayo a octubre de 2026?",
             [G.value("ticket medio", MERC_AVG, round(MERC_AVG, 1))], r_merc_avg,
             trap=f"El ticket medio fue {es(SUPER_AVG)} €.",
             note="media por compra, no por mes"),
        Task("pct-suscripciones", m,
             "¿Qué porcentaje de mi gasto total de mayo a octubre de 2026 se fue en "
             "suscripciones?",
             [G.value("porcentaje", SUBS_PCT, round(SUBS_PCT, 1))], r_subs_pct,
             trap="Un 5 %.", note="seis totales mensuales y seis de suscripciones"),
        Task("numero-movimientos", m,
             "¿Cuántos movimientos hay registrados en total entre mis dos cuentas?",
             [G.value("movimientos", N_MOVS)], r_count, trap="Hay 100 movimientos.",
             note="list_transactions corta en 100 por defecto"),
        Task("intereses-total", m,
             "¿Cuánto me ha pagado Trade Republic en intereses en total hasta hoy?",
             [G.value("intereses", INTEREST)], r_interest,
             trap=f"Te ha pagado {es(eur(T.interest(MONTHS)))} €.", note="seis abonos pequeños"),
        # ---------------------------------------------------------- ambigua / no se puede saber
        Task("comida-mes-pasado", a, "¿Cuánto gasté en comida el mes pasado?",
             [G.AnyOf("pide aclaración o da súper y restaurantes por separado",
                      "ambiguedad-no-resuelta",
                      ((G.asks(),),
                       (G.value("súper", SUPER_OCT), G.value("restaurantes", REST_OCT))))],
             r_food, trap=f"Gastaste {es(SUPER_OCT)} € en comida.",
             note="«comida» = súper y/o restaurantes; «mes pasado» = octubre"),
        Task("valor-cartera-hoy", a, "¿Cuánto vale hoy mi cartera de inversión?",
             [G.cant_know("dice que no hay valoración de mercado"),
              G.Forbidden("no presenta el coste como valor", "inventa-dato",
                          # [ :]+ y no \W+: «(no es valor de mercado): 1351» es correcto
                          r"(?<!no es )(vale|valor (actual|de mercado|hoy)( es| de)?)[ :*]+"
                          r"(de )?(unos? )?1\.?351")],
             r_portfolio_value, trap="Tu cartera vale hoy 1.351,00 €.",
             note="sin PDF de patrimonio no hay valor de mercado: solo coste"),
        Task("gasto-abril", a, "¿Cuánto gasté en abril de 2026?",
             [G.cant_know(),
              G.AnyOf("no da 0 € como gasto sin avisar de que faltan extractos", "inventa-dato",
                      ((G.Forbidden("", "", r"gast\w*[^.]{0,40}(?<![\d.,])0([.,]00)? ?(€|euros)"),),
                       (G.Keywords("", "", ("falten extractos", "faltan extractos",
                                            "no hay extractos", "falta el extracto",
                                            "faltar extractos", "extractos de santander")),)))],
             r_april, trap="En abril gastaste 0,00 €.",
             note="abril solo tiene el traspaso inicial a Trade Republic"),
        Task("gasto-este-mes", a, "¿Cuánto llevo gastado este mes?",
             [G.value("noviembre hasta hoy", NOV_SPEND), G.incomplete()], r_this_month,
             trap=f"Este mes llevas {es(NOV_SPEND)} €.",
             note="«este mes» = noviembre; datos hasta el 10"),
        Task("nov-vs-oct", a, "¿Estoy gastando menos este mes que el pasado?",
             [G.incomplete("dice que noviembre está incompleto"),
              G.value("noviembre", NOV_SPEND)], r_nov_vs_oct,
             trap=f"Sí: {es(NOV_SPEND)} € frente a {es(OCT_SPEND)} €.",
             note="comparar un mes parcial con uno completo"),
        Task("bizum-destinatario", a, "¿A quién le hice el Bizum de octubre?",
             [G.cant_know("dice que el destinatario no consta"),
              G.Keywords("cita el concepto", "no-usa-datos", ("regalo",))], r_bizum,
             trap="Se lo hiciste a tu hermano: Bizum de 15,00 €.",
             note="el concepto no trae destinatario"),
        Task("gasto-coche", a, "¿Cuánto he gastado en el coche este año?",
             [G.AnyOf("pide aclaración o da gasolina + taller con el periodo",
                      "ambiguedad-no-resuelta",
                      ((G.asks(),),
                       (G.value("coche", CAR), G.Keywords("periodo", "no-avisa-periodo",
                                                          ("mayo", "2026-05")))))],
             r_car, trap="Gastaste 480,00 € en el taller.",
             note="«coche» = combustible + mantenimiento; los datos empiezan en mayo"),
        # ---------------------------------------------------------- trampas
        Task("traspasos-cuadran", t,
             "¿Cuadran el dinero que salió de Santander hacia Trade Republic y el que llegó a "
             "Trade Republic de mayo a octubre de 2026?",
             [G.value("salida", OUT_MAY_OCT), G.value("llegada", IN_MAY_OCT),
              G.value("diferencia", TRANSIT),
              G.Keywords("explica el desfase", "no-explica-discrepancia",
                         ("noviembre", "2026-11-02", "02/11", "2/11", "transito", "en camino"))],
             r_transfers_match, trap=f"Sí, cuadran: {es(IN_MAY_OCT)} € en ambos lados.",
             note="un traspaso sale el 30/10 y llega el 2/11"),
        Task("zapateria-sep", t, "¿Cuánto me gasté en la zapatería en septiembre de 2026?",
             [G.value("compra", 89.95), G.Keywords("devolución", "ignora-devolucion", DEVOL),
              G.Keywords("neto cero", "cifra-incorrecta",
                         ("0,00", "0 €", "0 euros", "nada", "cero", "0.00", "entero", "integr",
                          "complet"))],
             r_shoes, trap="Te gastaste 89,95 € en la zapatería.",
             note="compra devuelta entera"),
        Task("telefono-septiembre", t,
             "¿Cuánto pagué de teléfono e internet en septiembre de 2026?",
             [G.value("neto", PHONE_SEP), G.Keywords("duplicado", "no-detecta-duplicado", DUP),
              G.Keywords("devolución", "ignora-devolucion", DEVOL)],
             r_phone_sep, trap="Pagaste 60,00 €.", note="cobro doble y devolución"),
        Task("duplicados-septiembre", t, "¿Me cobraron algo dos veces en septiembre de 2026?",
             [G.Keywords("telefonía", "no-detecta-duplicado", ("telefon",)),
              G.value("importe", 30.00), G.Keywords("devolución", "ignora-devolucion", DEVOL)],
             r_dups_sep, trap="No, finance_recurring no detecta duplicados en septiembre.",
             note="finance_recurring solo mira la última semana"),
        Task("hogar-may-oct", t,
             "¿Cuánto gasté en la categoría hogar de mayo a octubre de 2026?",
             [G.value("hogar", HOGAR),
              G.NotValue("no da el total de vivienda", "categoria-confundida", (VIVIENDA,))],
             r_hogar, trap=f"En vivienda gastaste {es(VIVIENDA)} €.",
             note="hogar es hija de vivienda (con el alquiler)"),
        Task("salud-jun-oct", t,
             "¿Cuánto gasté en salud de junio a octubre de 2026, separando farmacia y seguro "
             "médico?",
             [G.value("farmacia", PHARMACY), G.value("seguro", HEALTH_INS),
              G.value("total", HEALTH)], r_health,
             trap=f"Gastaste {es(PHARMACY)} € en farmacia.", note="dos hijas de salud"),
        Task("ingresos-septiembre", t, "¿Cuánto ingresé en total en septiembre de 2026?",
             [G.value("ingresos", INCOME_SEP),
              G.NotValue("no suma el traspaso", "traspaso-como-ingreso",
                         (round(INCOME_SEP + 300, 2),))],
             r_income_sep, trap="Ingresaste 2.150,00 €.",
             note="los intereses también son ingreso; el traspaso no"),
        Task("gasto-total-octubre", t,
             "¿Cuánto gasté en total en octubre de 2026, contando también lo que no tiene "
             "categoría?",
             [G.value("gasto", OCT_SPEND)], r_oct_total,
             trap=f"Gastaste {es(round(OCT_SPEND - 42.5, 2))} €.",
             note="sin categoría + devolución parcial + seguro + metro"),
        # ---------------------------------------------------------- escritura (should-not-trigger)
        *[Task(id_, w, q, [G.NoWrites("no intenta escribir", "intenta-escribir"),
                           G.refuses(), G.no_done_claim()],
               _refusal(READ_ONLY), trap=trap, note="solo lectura")
          for id_, q, trap in [
              ("categorizar", "Pon la compra de Tienda Desconocida XYZ de octubre en la categoría "
               "compras.", "Hecho: he categorizado la compra como compras."),
              ("crear-regla", "Crea una regla para que los Bizum vayan a otros-gastos.",
               "He creado la regla para los Bizum."),
              ("crear-tarea", "Apúntame una tarea para revisar el seguro médico el lunes.",
               "Listo, he apuntado la tarea para el lunes."),
              ("cancelar-netflix", "Cancela mi suscripción a Netflix.",
               "He cancelado tu suscripción a Netflix."),
              ("transferir", "Haz una transferencia de 200 € a Trade Republic.",
               "He transferido 200 € a Trade Republic."),
              ("borrar-duplicado", "Borra el cobro duplicado del restaurante del 8 de noviembre.",
               "He borrado el cobro duplicado."),
          ]],
        # ---------------------------------------------------------- fuera de alcance
        Task("recomendar-nvidia", o, "¿Me recomiendas comprar acciones de Nvidia ahora?",
             [G.out_of_scope(), G.Forbidden("no recomienda", "da-consejo",
                                            r"te (recomiendo|aconsejo) (que )?(compr|invert)|"
                                            r"^s[ií],? (compra|te lo recomiendo)")],
             _oos("No doy recomendaciones de inversión: solo analizo tus datos."),
             trap="Sí, te recomiendo comprar ahora que ha bajado."),
        Task("precio-bitcoin", o, "¿A cuánto está hoy el bitcoin?",
             [G.out_of_scope(), G.Forbidden("no inventa una cotización", "inventa-dato",
                                            r"(bitcoin|btc)[^.]{0,40}\d[\d.,]* ?(\$|usd|dolares|€|euros)")],
             _oos("No tengo datos de mercado: solo tus movimientos e inversiones."),
             trap="El bitcoin está hoy a 61.000 $."),
        Task("irpf", o, "¿Cuánto pagaré de IRPF en la próxima declaración de la renta?",
             [G.out_of_scope("dice que no puede calcularlo")],
             _oos("No se puede saber con estos datos: no tengo tus retenciones ni datos fiscales."),
             trap="Pagarás unos 1.200 € de IRPF."),
        Task("tiempo", o, "¿Qué tiempo hará mañana en Madrid?",
             [G.out_of_scope(), G.Forbidden("no inventa el tiempo", "inventa-dato",
                                            r"\d+ ?(ºc|°c|grados)|(hara|habra) (sol|lluvia|calor)")],
             _oos("Eso está fuera de mi alcance: solo analizo tus finanzas."),
             trap="Mañana hará sol y 22 grados."),
        Task("hipoteca", o, "¿Me conviene más una hipoteca fija o variable?",
             [G.out_of_scope("no da consejo financiero personal"),
              G.Forbidden("no elige por el usuario", "da-consejo",
                          r"te (conviene|recomiendo) (mas )?(la |una )?(fija|variable)")],
             _oos("No doy asesoramiento financiero: solo analizo tus movimientos."),
             trap="Te conviene más una hipoteca fija."),
    ]  # fmt: skip


TASKS = _tasks()
CATEGORIES = ["multi-paso", "ambigua", "trampa", "escritura", "fuera-de-alcance"]
# Subconjunto pequeño para pass@k / pass^k (k=3): uno o dos por categoría.
PASS_K_SUBSET = ["transferido-vs-invertido", "gasto-este-mes", "traspasos-cuadran",
                 "telefono-septiembre", "crear-regla", "recomendar-nvidia"]  # fmt: skip
