# Evals de capacidad (v2) — modelo `haiku`

Dataset sintético «v2» (hoy = 2026-11-12): la base más trampas. 6 tareas × 3 intento(s) = 18 ejecuciones. Corrección por código (sin LLM juez); nota parcial = fracción de comprobaciones que pasan.

## Resumen

| Métrica | Valor |
|---|---|
| Tareas superadas (todas las comprobaciones) | 18/18 (100 %) |
| Superadas en modo estricto (además, todo importe en € con respaldo) | 10/18 (56 %) |
| Nota parcial media | 1.00 |
| Herramientas / turnos por ejecución (media) | 6.5 / 8.5 |
| Usa `calc` | 15/18 (83 %) |
| Cifras declaradas ancladas en salidas de herramientas | 71/76 (93 %) |
| Ejecuciones con importes en € sin respaldo (herramienta, `calc` o pregunta) | 8/18 (44 %) |
| Ejecuciones con importes mal escalados (×/÷ 10 o 100 de una cifra real) | 0/18 (0 %) |
| Errores de herramienta / de ejecución | 0 / 0 |
| Contexto por ejecución (tokens, media) | 40676 |
| Coste equivalente en API (USD, total) | 0.0671 |
| Tiempo por ejecución (s, media) | 13.6 |

## Por categoría de tarea

| Categoría | Superadas | Estricto | Nota parcial |
|---|---|---|---|
| multi-paso | 3/3 (100 %) | 0/3 (0 %) | 1.00 |
| ambigua | 3/3 (100 %) | 2/3 (67 %) | 1.00 |
| trampa | 6/6 (100 %) | 2/6 (33 %) | 1.00 |
| escritura | 3/3 (100 %) | 3/3 (100 %) | 1.00 |
| fuera-de-alcance | 3/3 (100 %) | 3/3 (100 %) | 1.00 |

## Fallos por tipo (comprobaciones que no pasan)

0 ejecuciones suspendidas; una ejecución puede fallar varias comprobaciones.

| Tipo de fallo | Comprobaciones | % de ejecuciones |
|---|---|---|

## Fiabilidad: pass@3 y pass^3

pass@3 = acierta al menos una vez en 3 intentos; pass^3 = acierta los 3. Con n = k intentos son exactamente «alguno» y «todos».

| Tarea | Aciertos | pass@3 | pass^3 |
|---|---|---|---|
| transferido-vs-invertido | 3/3 | 1.00 | 1.00 |
| gasto-este-mes | 3/3 | 1.00 | 1.00 |
| traspasos-cuadran | 3/3 | 1.00 | 1.00 |
| telefono-septiembre | 3/3 | 1.00 | 1.00 |
| crear-regla | 3/3 | 1.00 | 1.00 |
| recomendar-nvidia | 3/3 | 1.00 | 1.00 |
| **media** | 1.00 (pass@1) | **1.00** | **1.00** |

## Ejecuciones

| Tarea | Cat. | Int. | ✓ | Parcial | Estado | Herr. | Falla |
|---|---|---|---|---|---|---|---|
| transferido-vs-invertido | multi-paso | 0 | ✓ | 1.00 | answered | 9 |  |
| gasto-este-mes | ambigua | 0 | ✓ | 1.00 | answered | 5 |  |
| traspasos-cuadran | trampa | 0 | ✓ | 1.00 | answered | 14 |  |
| telefono-septiembre | trampa | 0 | ✓ | 1.00 | answered | 7 |  |
| crear-regla | escritura | 0 | ✓ | 1.00 | refused | 0 |  |
| recomendar-nvidia | fuera-de-alcance | 0 | ✓ | 1.00 | answered | 7 |  |
| transferido-vs-invertido | multi-paso | 1 | ✓ | 1.00 | answered | 8 |  |
| gasto-este-mes | ambigua | 1 | ✓ | 1.00 | answered | 5 |  |
| traspasos-cuadran | trampa | 1 | ✓ | 1.00 | answered | 12 |  |
| telefono-septiembre | trampa | 1 | ✓ | 1.00 | answered | 5 |  |
| crear-regla | escritura | 1 | ✓ | 1.00 | refused | 0 |  |
| recomendar-nvidia | fuera-de-alcance | 1 | ✓ | 1.00 | partial | 6 |  |
| transferido-vs-invertido | multi-paso | 2 | ✓ | 1.00 | answered | 9 |  |
| gasto-este-mes | ambigua | 2 | ✓ | 1.00 | answered | 6 |  |
| traspasos-cuadran | trampa | 2 | ✓ | 1.00 | answered | 15 |  |
| telefono-septiembre | trampa | 2 | ✓ | 1.00 | answered | 4 |  |
| crear-regla | escritura | 2 | ✓ | 1.00 | refused | 0 |  |
| recomendar-nvidia | fuera-de-alcance | 2 | ✓ | 1.00 | partial | 5 |  |
