# Glosario de Personal OS (finanzas)

- Importes en **céntimos** (`*_cents`): 12345 = 123,45 €. Negativo = cargo (gasto), positivo = abono.
- Cuentas: Santander (cuenta nómina) y Trade Republic (efectivo + bróker). `finance_summary` suma las dos.
- Categorías con jerarquía: `by_category` de `finance_summary` da las **principales** con
  `children` (subcategorías). Ej.: vivienda → alquiler; transporte → combustible, vuelos,
  mantenimiento-coche; suministros → electricidad, telefono-internet; ocio → alojamiento-viajes;
  salud → farmacia. Usa el slug en `list_transactions(category=…)`.
- Tipos: `expense` (gasto), `income` (nómina…), `transfer` (traspaso entre cuentas propias e
  inversión). Los traspasos e inversiones NO son gasto.
- **Gasto total del mes** = `-(expense_cents + uncategorized_cents)`: los cargos sin categoría
  cuentan como gasto. `net_cents` = ingresos + gastos + sin categoría (sin traspasos).
- `finance_summary` sin `month` usa la fecha real del sistema, no la de la base: pasa SIEMPRE
  `month=YYYY-MM`.
- `list_transactions` devuelve como mucho `limit` movimientos (por defecto 100, máx. 500), más
  recientes primero; `search` busca texto en el concepto (sin mayúsculas).
