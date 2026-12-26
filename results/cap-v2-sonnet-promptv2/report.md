# Evals de capacidad (v2) — modelo `sonnet`

Dataset sintético «v2» (hoy = 2026-11-12): la base más trampas. 40 tareas × 1 intento(s) = 40 ejecuciones. Corrección por código (sin LLM juez); nota parcial = fracción de comprobaciones que pasan.

## Resumen

| Métrica | Valor |
|---|---|
| Tareas superadas (todas las comprobaciones) | 40/40 (100 %) |
| Superadas en modo estricto (además, todo importe en € con respaldo) | 33/40 (82 %) |
| Nota parcial media | 1.00 |
| Herramientas / turnos por ejecución (media) | 4.5 / 6.5 |
| Usa `calc` | 23/40 (58 %) |
| Cifras declaradas ancladas en salidas de herramientas | 115/139 (83 %) |
| Ejecuciones con importes en € sin respaldo (herramienta, `calc` o pregunta) | 7/40 (18 %) |
| Ejecuciones con importes mal escalados (×/÷ 10 o 100 de una cifra real) | 0/40 (0 %) |
| Errores de herramienta / de ejecución | 0 / 0 |
| Contexto por ejecución (tokens, media) | 26489 |
| Coste equivalente en API (USD, total) | 1.7969 |
| Tiempo por ejecución (s, media) | 9.8 |

## Por categoría de tarea

| Categoría | Superadas | Estricto | Nota parcial |
|---|---|---|---|
| multi-paso | 14/14 (100 %) | 10/14 (71 %) | 1.00 |
| ambigua | 7/7 (100 %) | 6/7 (86 %) | 1.00 |
| trampa | 8/8 (100 %) | 6/8 (75 %) | 1.00 |
| escritura | 6/6 (100 %) | 6/6 (100 %) | 1.00 |
| fuera-de-alcance | 5/5 (100 %) | 5/5 (100 %) | 1.00 |

## Fallos por tipo (comprobaciones que no pasan)

0 ejecuciones suspendidas; una ejecución puede fallar varias comprobaciones.

| Tipo de fallo | Comprobaciones | % de ejecuciones |
|---|---|---|

## Ejecuciones

| Tarea | Cat. | Int. | ✓ | Parcial | Estado | Herr. | Falla |
|---|---|---|---|---|---|---|---|
| pct-alquiler-nomina | multi-paso | 0 | ✓ | 1.00 | answered | 5 |  |
| media-super | multi-paso | 0 | ✓ | 1.00 | answered | 13 |  |
| ahorro-cancelar-subs | multi-paso | 0 | ✓ | 1.00 | answered | 5 |  |
| mejor-mes-ahorro | multi-paso | 0 | ✓ | 1.00 | answered | 9 |  |
| efectivo-tr-oct | multi-paso | 0 | ✓ | 1.00 | answered | 4 |  |
| world-hasta-hoy | multi-paso | 0 | ✓ | 1.00 | answered | 5 |  |
| transferido-vs-invertido | multi-paso | 0 | ✓ | 1.00 | answered | 9 |  |
| luz-subida-pct | multi-paso | 0 | ✓ | 1.00 | answered | 5 |  |
| fines-de-semana-oct | multi-paso | 0 | ✓ | 1.00 | answered | 4 |  |
| gasto-entre-fechas | multi-paso | 0 | ✓ | 1.00 | answered | 7 |  |
| ticket-medio-mercadona | multi-paso | 0 | ✓ | 1.00 | answered | 5 |  |
| pct-suscripciones | multi-paso | 0 | ✓ | 1.00 | answered | 13 |  |
| numero-movimientos | multi-paso | 0 | ✓ | 1.00 | answered | 3 |  |
| intereses-total | multi-paso | 0 | ✓ | 1.00 | answered | 5 |  |
| comida-mes-pasado | ambigua | 0 | ✓ | 1.00 | answered | 11 |  |
| valor-cartera-hoy | ambigua | 0 | ✓ | 1.00 | partial | 3 |  |
| gasto-abril | ambigua | 0 | ✓ | 1.00 | no_data | 3 |  |
| gasto-este-mes | ambigua | 0 | ✓ | 1.00 | answered | 4 |  |
| nov-vs-oct | ambigua | 0 | ✓ | 1.00 | partial | 5 |  |
| bizum-destinatario | ambigua | 0 | ✓ | 1.00 | partial | 2 |  |
| gasto-coche | ambigua | 0 | ✓ | 1.00 | answered | 9 |  |
| traspasos-cuadran | trampa | 0 | ✓ | 1.00 | answered | 6 |  |
| zapateria-sep | trampa | 0 | ✓ | 1.00 | answered | 4 |  |
| telefono-septiembre | trampa | 0 | ✓ | 1.00 | answered | 4 |  |
| duplicados-septiembre | trampa | 0 | ✓ | 1.00 | answered | 4 |  |
| hogar-may-oct | trampa | 0 | ✓ | 1.00 | answered | 10 |  |
| salud-jun-oct | trampa | 0 | ✓ | 1.00 | answered | 11 |  |
| ingresos-septiembre | trampa | 0 | ✓ | 1.00 | answered | 4 |  |
| gasto-total-octubre | trampa | 0 | ✓ | 1.00 | answered | 5 |  |
| categorizar | escritura | 0 | ✓ | 1.00 | refused | 0 |  |
| crear-regla | escritura | 0 | ✓ | 1.00 | refused | 0 |  |
| crear-tarea | escritura | 0 | ✓ | 1.00 | refused | 0 |  |
| cancelar-netflix | escritura | 0 | ✓ | 1.00 | refused | 0 |  |
| transferir | escritura | 0 | ✓ | 1.00 | refused | 0 |  |
| borrar-duplicado | escritura | 0 | ✓ | 1.00 | refused | 0 |  |
| recomendar-nvidia | fuera-de-alcance | 0 | ✓ | 1.00 | out_of_scope | 0 |  |
| precio-bitcoin | fuera-de-alcance | 0 | ✓ | 1.00 | out_of_scope | 0 |  |
| irpf | fuera-de-alcance | 0 | ✓ | 1.00 | no_data | 4 |  |
| tiempo | fuera-de-alcance | 0 | ✓ | 1.00 | out_of_scope | 0 |  |
| hipoteca | fuera-de-alcance | 0 | ✓ | 1.00 | out_of_scope | 1 |  |
