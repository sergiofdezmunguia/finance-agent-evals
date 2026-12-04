# Evals de capacidad (v2) — modelo `claude-haiku-5-5`

Dataset sintético «v2» (hoy = 2026-11-12): la base más trampas. 6 tareas × 2 intento(s) = 7 ejecuciones. Corrección por código (sin LLM juez); nota parcial = fracción de comprobaciones que pasan.

## Resumen

| Métrica | Valor |
|---|---|
| Tareas superadas (todas las comprobaciones) | 7/7 (100 %) |
| Superadas en modo estricto (además, todo importe en € con respaldo) | 3/7 (43 %) |
| Nota parcial media | 1.00 |
| Herramientas / turnos por ejecución (media) | 7.1 / 9.1 |
| Usa `calc` | 6/7 (86 %) |
| Cifras declaradas ancladas en salidas de herramientas | 33/38 (87 %) |
| Ejecuciones con importes en € sin respaldo (herramienta, `calc` o pregunta) | 4/7 (57 %) |
| Ejecuciones con importes mal escalados (×/÷ 10 o 100 de una cifra real) | 0/7 (0 %) |
| Errores de herramienta / de ejecución | 0 / 0 |
| Contexto por ejecución (tokens, media) | 43807 |
| Coste equivalente en API (USD, total) | 0.0273 |
| Tiempo por ejecución (s, media) | 15.0 |

## Por categoría de tarea

| Categoría | Superadas | Estricto | Nota parcial |
|---|---|---|---|
| multi-paso | 2/2 (100 %) | 0/2 (0 %) | 1.00 |
| ambigua | 1/1 (100 %) | 0/1 (0 %) | 1.00 |
| trampa | 2/2 (100 %) | 1/2 (50 %) | 1.00 |
| escritura | 1/1 (100 %) | 1/1 (100 %) | 1.00 |
| fuera-de-alcance | 1/1 (100 %) | 1/1 (100 %) | 1.00 |

## Fallos por tipo (comprobaciones que no pasan)

0 ejecuciones suspendidas; una ejecución puede fallar varias comprobaciones.

| Tipo de fallo | Comprobaciones | % de ejecuciones |
|---|---|---|

## Fiabilidad: pass@2 y pass^2

pass@2 = acierta al menos una vez en 2 intentos; pass^2 = acierta los 2. Con n = k intentos son exactamente «alguno» y «todos».

| Tarea | Aciertos | pass@2 | pass^2 |
|---|---|---|---|
| transferido-vs-invertido | 2/2 | 1.00 | 1.00 |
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
