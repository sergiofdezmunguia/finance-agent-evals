"""Base de datos financiera INVENTADA para el agente y su evaluación.

Todo lo de aquí es ficticio: comercios, importes, IBAN (ceros) e ISIN (`XF000FAKE…`). La
especificación (`SANTANDER`, `TRADE_REPUBLIC`) es la fuente de verdad de la evaluación: las
respuestas esperadas se calculan desde aquí (ver `truth.py`), no desde las herramientas que se
evalúan.

`build(dir)` escribe los extractos con el formato público de cada banco (Santander `.xlsx`,
CSV «Exportación de transacción» de Trade Republic) y los importa con la CLI de Personal OS
apuntando a un directorio aislado (`sandbox.py`). Nunca toca la base real.
"""

from __future__ import annotations

import csv
import io
import subprocess
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape

from finance_agent import sandbox

TODAY = "2026-11-12"  # «hoy» de la base sintética (el reloj del servidor MCP se fija aquí)
MONTHS = ["2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]  # completos
FAKE_IBAN = "ES0000000000000000001234"
CARD = "Tarjeta 1234XXXXXXXX9999"


@dataclass(frozen=True)
class Mov:
    """Movimiento de efectivo. `category` = categoría que deben darle las reglas (None = sin
    categoría a propósito)."""

    date: str  # YYYY-MM-DD
    description: str
    cents: int  # negativo = cargo
    category: str | None
    tr_type: str = "TRANSFER_INBOUND"  # solo Trade Republic: tipo de movimiento del CSV


@dataclass(frozen=True)
class Trade:
    """Compra en Trade Republic. `plan` = ejecución del plan de inversión."""

    date: str
    isin: str
    name: str
    shares: str
    price: str
    cost_cents: int  # sin comisión
    fee_cents: int = 0
    plan: bool = True


# ------------------------------------------------------------------ Santander (cuenta nómina)

SUPER = {  # Mercadona Ficticia: compras por mes (céntimos)
    "2026-05": [6230, 4815, 7110, 3990],
    "2026-06": [5870, 6640, 4425, 5210],
    "2026-07": [7320, 5105, 6890],
    "2026-08": [3415, 4260],
    "2026-09": [6980, 5530, 7245, 4170],
    "2026-10": [6105, 7450, 5320, 6875],
    "2026-11": [5940],
}
RESTAURANTS = {  # (comercio, céntimos)
    "2026-05": [("Bar Inventado", 1250), ("Restaurante Ficticio", 4200)],
    "2026-06": [("Bar Inventado", 980), ("Restaurante Ficticio", 3850)],
    "2026-07": [("Bar Inventado", 1420), ("Restaurante Ficticio", 5600), ("Bar Inventado", 870)],
    "2026-08": [("Chiringuito Falso", 3460), ("Restaurante Ficticio", 6120), ("Bar Inventado", 1530)],
    "2026-09": [("Bar Inventado", 1100), ("Restaurante Ficticio", 4475)],
    "2026-10": [("Bar Inventado", 1360), ("Restaurante Ficticio", 3990)],
}  # fmt: skip
ELECTRICITY = {"2026-05": 5820, "2026-06": 6175, "2026-07": 8430, "2026-08": 9210,
               "2026-09": 7045, "2026-10": 6380}  # fmt: skip
NETFLIX = {m: 1299 for m in MONTHS} | {"2026-11": 1499}
GYM = {m: 3990 for m in MONTHS} | {"2026-11": 4490}


def _santander() -> list[Mov]:
    out: list[Mov] = []
    for m in [*MONTHS, "2026-11"]:
        full = m != "2026-11"  # noviembre solo hasta el día 10
        out += [
            Mov(f"{m}-01", "Transferencia recibida de EMPRESA FICTICIA SL Concepto Nomina",
                215000, "nomina"),
            Mov(f"{m}-01", "Recibo Gimnasio Falso SL", -GYM[m], "suscripciones"),
            Mov(f"{m}-03", "Transferencia a favor de INMOBILIARIA INVENTADA SL Concepto Alquiler",
                -75000, "alquiler"),
            Mov(f"{m}-05", f"Compra Netflix Ficticio, Internet, {CARD}", -NETFLIX[m],
                "suscripciones"),
            Mov(f"{m}-07", f"Compra Spotify Inventado, Internet, {CARD}", -1099, "suscripciones"),
            Mov(f"{m}-10", "Transferencia a favor de TRADE REPUBLIC BANK GMBH", -30000,
                "traspaso"),
        ]  # fmt: skip
        for i, c in enumerate(SUPER[m]):
            out.append(Mov(f"{m}-{4 + 7 * i:02d}", f"Compra Mercadona Ficticia, Ciudad, {CARD}",
                           -c, "supermercado"))  # fmt: skip
        if not full:
            continue
        out += [
            Mov(f"{m}-12", "Recibo Telefonia Ficticia SA", -3000, "telefono-internet"),
            Mov(f"{m}-18", "Pago Movil En Gasolinera Falsa, Ciudad", -5500, "combustible"),
            Mov(f"{m}-20", "Recibo Electrica Imaginaria SA", -ELECTRICITY[m], "electricidad"),
        ]
        for i, (name, c) in enumerate(RESTAURANTS[m]):
            out.append(Mov(f"{m}-{9 + 6 * i:02d}", f"Compra {name}, Ciudad, {CARD}", -c,
                           "restaurantes"))  # fmt: skip
    out += [
        Mov("2026-06-25", "Transferencia recibida de EMPRESA FICTICIA SL Concepto Paga extra",
            215000, "nomina"),
        Mov("2026-07-22", "Retirada de efectivo en cajero", -10000, "efectivo"),
        Mov("2026-08-06", f"Compra Aerolinea Falsa, Internet, {CARD}", -18000, "vuelos"),
        Mov("2026-08-11", f"Compra Hotel Imaginario, Ciudad, {CARD}", -42000,
            "alojamiento-viajes"),
        Mov("2026-09-14", f"Compra Farmacia Inventada, Ciudad, {CARD}", -2340, "farmacia"),
        Mov("2026-10-14", f"Compra Taller Mecanico Ficticio, Ciudad, {CARD}", -48000,
            "mantenimiento-coche"),
        # Sin regla a propósito: quedan sin categoría.
        Mov("2026-10-21", f"Compra Tienda Desconocida XYZ, Ciudad, {CARD}", -2750, None),
        Mov("2026-10-27", "Bizum enviado Concepto Regalo", -1500, None),
        # Cobro duplicado reciente (mismo comercio, importe y día).
        Mov("2026-11-08", f"Compra Restaurante Ficticio, Ciudad, {CARD}", -3600, "restaurantes"),
        Mov("2026-11-08", f"Compra Restaurante Ficticio, Ciudad, {CARD}", -3600, "restaurantes"),
    ]  # fmt: skip
    return sorted(out, key=lambda x: x.date)


SANTANDER = _santander()
SANTANDER_START_CENTS = 300000

# ------------------------------------------------------------------ Trade Republic

WORLD = ("XF000FAKE001", "FAKE World ETF")
BONDS = ("XF000FAKE002", "FAKE Bonds ETF")
CORP = ("XF000FAKE003", "FAKE Corp")
# El plan sube en septiembre: World pasa de 100 € a 150 € al mes.
WORLD_PLAN = {"2026-05": 10000, "2026-06": 10000, "2026-07": 10000, "2026-08": 10000,
              "2026-09": 15000, "2026-10": 15000, "2026-11": 15000}  # fmt: skip


def _trades() -> list[Trade]:
    out = []
    for m, cents in WORLD_PLAN.items():
        out.append(Trade(f"{m}-02", *WORLD, f"{cents / 5000:.1f}", "50.00", cents))
        if m != "2026-11":  # el 16 de noviembre aún no ha llegado
            out.append(Trade(f"{m}-16", *BONDS, "2", "25.00", 5000))
    out.append(Trade("2026-07-15", *CORP, "4", "50.00", 20000, fee_cents=100, plan=False))
    return sorted(out, key=lambda t: t.date)


TRADES = _trades()
TR_CASH = [  # movimientos de efectivo de TR que no son operaciones
    Mov("2026-04-28", "Incoming transfer from ES0000000000000000001234", 100000, "traspaso"),
    *[Mov(f"{m}-10", "Incoming transfer from ES0000000000000000001234", 30000, "traspaso")
      for m in [*MONTHS, "2026-11"]],
]  # fmt: skip

# ------------------------------------------------------------------ reglas de categorización

RULES: list[tuple[str, str, list[str]]] = [  # (patrón, categoría, opciones)
    ("concepto nomina", "nomina", ["--credit"]),
    ("concepto paga extra", "nomina", ["--credit"]),
    ("inmobiliaria inventada", "alquiler", []),
    ("gimnasio falso", "suscripciones", []),
    ("netflix", "suscripciones", []),
    ("spotify", "suscripciones", []),
    ("trade republic", "traspaso", []),
    ("incoming transfer", "traspaso", []),
    ("mercadona", "supermercado", []),
    ("telefonia ficticia", "telefono-internet", []),
    ("gasolinera", "combustible", []),
    ("electrica imaginaria", "electricidad", []),
    ("bar inventado", "restaurantes", []),
    ("restaurante ficticio", "restaurantes", []),
    ("chiringuito", "restaurantes", []),
    ("retirada de efectivo", "efectivo", []),
    ("aerolinea falsa", "vuelos", []),
    ("hotel imaginario", "alojamiento-viajes", []),
    ("farmacia", "farmacia", []),
    ("taller mecanico", "mantenimiento-coche", []),
    ("operar:", "inversion", []),
]

# ------------------------------------------------------------------ dataset «v2» (trampas)
# Superconjunto de la base para las evals de capacidad. La base («base») no cambia: las evals de
# regresión y sus resultados guardados siguen valiendo. Todo inventado.

V2_SANTANDER_EXTRAS = [
    # Categorías parecidas: hogar (vivienda) frente a compras; taxi frente a transporte público;
    # seguro médico frente a farmacia (las dos de salud).
    Mov("2026-07-19", f"Compra Muebles Imaginarios, Ciudad, {CARD}", -23000, "hogar"),
    Mov("2026-08-07", "Pago Movil En Taxi Ficticio, Ciudad", -1850, "taxi-vtc"),
    *[Mov(f"{m}-15", "Recibo Seguro Medico Ficticio SA", -4500, "seguros-salud")
      for m in ["2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]],
    Mov("2026-09-02", f"Compra Recarga Bono Metro Inventado, Ciudad, {CARD}", -2000,
        "transporte-publico"),
    Mov("2026-10-02", f"Compra Recarga Bono Metro Inventado, Ciudad, {CARD}", -2000,
        "transporte-publico"),
    # Devolución completa (neto 0) y parcial (neto 75 €), en la misma categoría que la compra.
    Mov("2026-09-05", f"Compra Zapateria Ficticia, Ciudad, {CARD}", -8995, "compras"),
    Mov("2026-09-19", f"Devolucion Compra Zapateria Ficticia, Ciudad, {CARD}", 8995, "compras"),
    Mov("2026-10-03", f"Compra Tienda Online Inventada, Internet, {CARD}", -12000, "compras"),
    Mov("2026-10-16", f"Devolucion Tienda Online Inventada, Internet, {CARD}", 4500, "compras"),
    # Recibo cobrado dos veces en septiembre (fuera de la «última semana» de finance_recurring)
    # y devuelto dos semanas después.
    Mov("2026-09-12", "Recibo Telefonia Ficticia SA", -3000, "telefono-internet"),
    Mov("2026-09-26", "Devolucion Recibo Telefonia Ficticia SA", 3000, "telefono-internet"),
    # Traspaso en tránsito: sale de Santander el 30/10 y llega a Trade Republic el 2/11.
    Mov("2026-10-30", "Transferencia a favor de TRADE REPUBLIC BANK GMBH", -50000, "traspaso"),
]  # fmt: skip
V2_TR_EXTRAS = [
    Mov("2026-11-02", "Incoming transfer from ES0000000000000000001234", 50000, "traspaso"),
    # Intereses de la cuenta de efectivo, abonados el día 1 por el mes anterior.
    *[Mov(d, "Your interest payment", c, "intereses", "INTEREST_PAYMENT")
      for d, c in [("2026-06-01", 162), ("2026-07-01", 231), ("2026-08-01", 248),
                   ("2026-09-01", 220), ("2026-10-01", 205), ("2026-11-01", 212)]],
]  # fmt: skip
V2_RULES: list[tuple[str, str, list[str]]] = [
    ("muebles imaginarios", "hogar", []),
    ("taxi ficticio", "taxi-vtc", []),
    ("seguro medico ficticio", "seguros-salud", []),
    ("bono metro", "transporte-publico", []),
    ("zapateria ficticia", "compras", []),
    ("tienda online inventada", "compras", []),
    ("interest payment", "intereses", ["--credit"]),
]


@dataclass(frozen=True)
class Dataset:
    name: str
    santander: list[Mov]
    tr_cash: list[Mov]
    trades: list[Trade]
    rules: list[tuple[str, str, list[str]]]


DATASETS = {
    "base": Dataset("base", SANTANDER, TR_CASH, TRADES, RULES),
    "v2": Dataset(
        "v2",
        sorted(SANTANDER + V2_SANTANDER_EXTRAS, key=lambda x: x.date),
        sorted(TR_CASH + V2_TR_EXTRAS, key=lambda x: x.date),
        TRADES,
        RULES + V2_RULES,
    ),
}

# ------------------------------------------------------------------ escritores de ficheros


def _es_money(cents: int) -> str:
    text = f"{abs(cents) / 100:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("−" if cents < 0 else "") + text  # el .xlsx de Santander usa el menos tipográfico


def santander_xlsx(movs: list[Mov], start_cents: int) -> bytes:
    """Exportación `.xlsx` de Santander (maquetación pública del banco, datos inventados)."""
    rows, bal = [], start_cents
    for mv in movs:
        bal += mv.cents
        d = f"{mv.date[8:10]}/{mv.date[5:7]}/{mv.date[:4]}"
        rows.append((d, d, mv.description, _es_money(mv.cents), _es_money(bal), "EUR"))
    lines = [
        (1, [("C", "CUENTA ONLINE SANTANDER"), ("D", "FECHA")]),
        (2, [("C", " ".join(FAKE_IBAN[i : i + 4] for i in range(0, len(FAKE_IBAN), 4))),
             ("D", "10/11/2026 | 10:00:00")]),
        (3, [("C", "Titular"), ("D", "Saldo")]),
        (4, [("C", "TITULAR DE PRUEBA"), ("D", _es_money(bal) + " EUR")]),
        (6, [("A", "Movimientos")]),
        (7, list(zip("ABCDEF", ["Fecha operación", "Fecha valor", "Concepto", "Importe",
                                "Saldo", "Divisa"], strict=True))),
    ]  # fmt: skip
    for i, values in enumerate(reversed(rows)):  # el banco da lo más reciente primero
        lines.append((8 + i, list(zip("ABCDEF", values, strict=True))))

    def cell(ref: str, value: str) -> str:
        return f'<c r="{ref}" t="inlineStr"><is><t>{escape(value)}</t></is></c>'

    body = "".join(
        f'<row r="{r}">' + "".join(cell(f"{c}{r}", v) for c, v in cells) + "</row>"
        for r, cells in lines
    )
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    sheet = (f'<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="{ns}"><sheetData>'
             f"{body}</sheetData></worksheet>")  # fmt: skip
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types/>')
        z.writestr("xl/workbook.xml", f'<?xml version="1.0"?><workbook xmlns="{ns}"/>')
        z.writestr("xl/worksheets/sheet1.xml", sheet)
    return buf.getvalue()


TR_HEADER = [
    "datetime", "date", "account_type", "category", "type", "asset_class", "name", "symbol",
    "shares", "price", "amount", "fee", "tax", "currency", "original_amount",
    "original_currency", "fx_rate", "description", "transaction_id", "counterparty_name",
    "counterparty_iban", "payment_reference", "mcc_code",
]  # fmt: skip


def trade_republic_csv(cash: list[Mov], trades: list[Trade]) -> bytes:
    """CSV «Exportación de transacción» de Trade Republic con datos inventados."""
    rows = []
    for mv in cash:
        rows.append((mv.date, "08:00:00.000000Z", "CASH", mv.tr_type, "", "", "", "", "",
                     f"{mv.cents / 100:.2f}", "", mv.description))  # fmt: skip
    for t in trades:
        desc = (f"Savings plan execution {t.isin} {t.name}, quantity: {t.shares}" if t.plan
                else f"Buy trade {t.isin} {t.name}, quantity: {t.shares}")  # fmt: skip
        fee = f"-{t.fee_cents / 100:.2f}" if t.fee_cents else ""
        rows.append((t.date, "07:30:00.123Z", "TRADING", "BUY", "FUND" if t.plan else "STOCK",
                     t.name, t.isin, t.shares, t.price, f"-{t.cost_cents / 100:.2f}", fee, desc))  # fmt: skip
    buf = io.StringIO()
    w = csv.writer(buf, quoting=csv.QUOTE_ALL)
    w.writerow(TR_HEADER)
    for i, (d, time, cat, typ, cls, name, isin, sh, price, amount, fee, desc) in enumerate(
        sorted(rows, key=lambda r: (r[0], r[1]), reverse=True)  # TR no exporta en orden
    ):
        w.writerow([f"{d}T{time}", d, "DEFAULT", cat, typ, cls, name, isin, sh, price, amount,
                    fee, "", "EUR", "", "", "", desc, f"0000fake-0000-0000-0000-{i:012d}",
                    "", "", "", ""])  # fmt: skip
    return buf.getvalue().encode()


# ------------------------------------------------------------------ construcción


def _pos(env: dict[str, str], *args: str) -> str:
    """Ejecuta la CLI `pos` de Personal OS contra la base aislada."""
    exe = Path(sys.executable).with_name("pos")
    res = subprocess.run([str(exe), *args], env=env, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"pos {' '.join(args)} falló:\n{res.stdout}\n{res.stderr}")
    return res.stdout


def build(root: Path, dataset: str = "base") -> Path:
    """Crea (desde cero) la base sintética `dataset` en `root`. Devuelve el directorio de datos."""
    ds = DATASETS[dataset]
    env = sandbox.prepare(root, fresh=True)
    files = root / "extractos"
    files.mkdir(parents=True, exist_ok=True)
    (files / "export_excel.xlsx").write_bytes(santander_xlsx(ds.santander, SANTANDER_START_CENTS))
    (files / "trade_republic.csv").write_bytes(trade_republic_csv(ds.tr_cash, ds.trades))
    for pattern, category, opts in ds.rules:
        _pos(env, "finance", "rule", "add", pattern, category, *opts, "--reason", "sintética")
    _pos(env, "finance", "import", str(files / "export_excel.xlsx"))
    _pos(env, "finance", "import", str(files / "trade_republic.csv"))
    return Path(env["POS_DATA_DIR"])


ROOTS = {"base": sandbox.DEFAULT_ROOT, "v2": sandbox.PROJECT_ROOT / "var" / "synthetic-v2"}


def main() -> None:
    import argparse

    p = argparse.ArgumentParser(description="(Re)crea la base sintética")
    p.add_argument("root", nargs="?", default=None)
    p.add_argument("--dataset", choices=sorted(DATASETS), default="base")
    p.add_argument("--all", action="store_true", help="Crea todas en su sitio por defecto")
    a = p.parse_args()
    targets = ([(d, ROOTS[d]) for d in DATASETS] if a.all
               else [(a.dataset, Path(a.root) if a.root else ROOTS[a.dataset])])  # fmt: skip
    for name, root in targets:
        print(f"Base sintética «{name}» creada en {build(root, name)}")


if __name__ == "__main__":
    main()
