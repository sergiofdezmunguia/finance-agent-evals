# Cómo verificar una cifra

Ninguna cifra sale en la respuesta sin estar en la salida de una herramienta o de `calc`.

1. **Total de una categoría en un mes**: `finance_summary(month)` → `by_category`. Verifica con
   `list_transactions(month, category=slug)` y suma los `amount_cents` con `calc`. Si es una
   categoría principal con hijas, lista cada subcategoría o compara con la suma de `children`.
2. **Gasto de un comercio**: `list_transactions(search="comercio", limit=500)`, filtra por fechas
   y suma con `calc`. Comprueba que `count` < `limit` (si no, faltan movimientos).
3. **Subidas de precio de suscripciones**: `finance_recurring` (`previous_cents` → último
   importe). Verifica con `list_transactions(search=…)` los últimos cobros reales.
4. **Variación entre meses**: `finance_month_close(month)` → `expense_deltas`; verifica con dos
   `finance_summary` (mes y mes anterior) y `calc`.
5. **Inversiones**: `investments_overview` → `contributions` (`plan_cents` = plan,
   `manual_cents` = compras sueltas, por mes). Verifica con `list_transactions(category="inversion")`.
6. Si dos fuentes no cuadran, dilo y explica la diferencia; no elijas una en silencio.
7. Si no hay datos (mes sin movimientos, activo que no existe), dilo: no hay cifra que dar.
