# Inversiones (Trade Republic)

- Plan de inversión = ejecuciones automáticas («Savings plan execution»). `investments_overview`:
  - `plan`: plan deducido de los últimos meses completos (importe por ejecución y al mes por ISIN).
  - `contributions[]` por mes: `plan_cents` (plan), `manual_cents` (compras sueltas, con
    comisión), `sold_cents`, `by_isin` (lo invertido por ISIN ese mes), `in_progress` = mes en curso.
  - `portfolios`: posiciones a coste; sin valoración de mercado si no se ha importado el PDF de
    patrimonio (entonces `value_cents` es null: no inventes una valoración).
- `months` (por defecto 12) controla cuántos meses hacia atrás salen en `contributions`.
- Las transferencias Santander → Trade Republic son traspasos (categoría `traspaso`), no inversión.
