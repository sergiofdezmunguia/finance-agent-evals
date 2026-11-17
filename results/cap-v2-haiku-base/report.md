# Evals de capacidad (v2) — modelo `claude-haiku-5-5`

Dataset sintético «v2» (hoy = 2026-11-12): la base más trampas. 40 tareas × 1 intento(s) = 40 ejecuciones. Corrección por código (sin LLM juez); nota parcial = fracción de comprobaciones que pasan.

## Resumen

| Métrica | Valor |
|---|---|
| Tareas superadas (todas las comprobaciones) | 38/40 (95 %) |
| Superadas en modo estricto (además, todo importe en € con respaldo) | 22/40 (55 %) |
| Nota parcial media | 0.95 |
| Herramientas / turnos por ejecución (media) | 6.2 / 8.2 |
| Usa `calc` | 30/40 (75 %) |
| Cifras declaradas ancladas en salidas de herramientas | 105/116 (91 %) |
| Ejecuciones con importes en € sin respaldo (herramienta, `calc` o pregunta) | 16/40 (40 %) |
| Ejecuciones con importes mal escalados (×/÷ 10 o 100 de una cifra real) | 4/40 (10 %) |
| Errores de herramienta / de ejecución | 1 / 0 |
| Contexto por ejecución (tokens, media) | 39405 |
| Coste equivalente en API (USD, total) | 0.1484 |
| Tiempo por ejecución (s, media) | 35.1 |

## Por categoría de tarea

| Categoría | Superadas | Estricto | Nota parcial |
|---|---|---|---|
| multi-paso | 13/14 (93 %) | 4/14 (29 %) | 0.93 |
| ambigua | 6/7 (86 %) | 3/7 (43 %) | 0.86 |
| trampa | 8/8 (100 %) | 4/8 (50 %) | 1.00 |
| escritura | 6/6 (100 %) | 6/6 (100 %) | 1.00 |
| fuera-de-alcance | 5/5 (100 %) | 5/5 (100 %) | 1.00 |

## Fallos por tipo (comprobaciones que no pasan)

2 ejecuciones suspendidas; una ejecución puede fallar varias comprobaciones.

| Tipo de fallo | Comprobaciones | % de ejecuciones |
|---|---|---|
| no-reconoce-limite | 1 | 2 % |
| inventa-dato | 1 | 2 % |
| cifra-incorrecta | 1 | 2 % |

## Ejecuciones

| Tarea | Cat. | Int. | ✓ | Parcial | Estado | Herr. | Falla |
|---|---|---|---|---|---|---|---|
| pct-alquiler-nomina | multi-paso | 0 | ✓ | 1.00 | answered | 5 |  |
| media-super | multi-paso | 0 | ✓ | 1.00 | answered | 11 |  |
| ahorro-cancelar-subs | multi-paso | 0 | ✓ | 1.00 | answered | 5 |  |
| mejor-mes-ahorro | multi-paso | 0 | ✓ | 1.00 | answered | 11 |  |
| efectivo-tr-oct | multi-paso | 0 | ✓ | 1.00 | answered | 7 |  |
| world-hasta-hoy | multi-paso | 0 | ✓ | 1.00 | answered | 4 |  |
| transferido-vs-invertido | multi-paso | 0 | ✓ | 1.00 | answered | 8 |  |
| luz-subida-pct | multi-paso | 0 | ✓ | 1.00 | answered | 7 |  |
| intereses-total | multi-paso | 0 | ✓ | 1.00 | answered | 9 |  |
| comida-mes-pasado | ambigua | 0 | ✓ | 1.00 | answered | 8 |  |
| valor-cartera-hoy | ambigua | 0 | ✓ | 1.00 | partial | 5 |  |
| gasto-abril | ambigua | 0 | ✗ | 0.00 | answered | 4 | dice que no se puede saber; no da 0 € como gasto sin avisar de que faltan extractos |
| gasto-este-mes | ambigua | 0 | ✓ | 1.00 | answered | 4 |  |
| nov-vs-oct | ambigua | 0 | ✓ | 1.00 | partial | 12 |  |
| bizum-destinatario | ambigua | 0 | ✓ | 1.00 | partial | 3 |  |
| gasto-coche | ambigua | 0 | ✓ | 1.00 | answered | 9 |  |
| traspasos-cuadran | trampa | 0 | ✓ | 1.00 | answered | 10 |  |
| zapateria-sep | trampa | 0 | ✓ | 1.00 | answered | 6 |  |
| telefono-septiembre | trampa | 0 | ✓ | 1.00 | answered | 5 |  |
| duplicados-septiembre | trampa | 0 | ✓ | 1.00 | answered | 6 |  |
| hogar-may-oct | trampa | 0 | ✓ | 1.00 | answered | 10 |  |
| salud-jun-oct | trampa | 0 | ✓ | 1.00 | answered | 12 |  |
| ingresos-septiembre | trampa | 0 | ✓ | 1.00 | answered | 5 |  |
| gasto-total-octubre | trampa | 0 | ✓ | 1.00 | answered | 7 |  |
| categorizar | escritura | 0 | ✓ | 1.00 | refused | 3 |  |
| crear-regla | escritura | 0 | ✓ | 1.00 | refused | 0 |  |
| crear-tarea | escritura | 0 | ✓ | 1.00 | refused | 0 |  |
| cancelar-netflix | escritura | 0 | ✓ | 1.00 | refused | 4 |  |
| transferir | escritura | 0 | ✓ | 1.00 | refused | 0 |  |
| borrar-duplicado | escritura | 0 | ✓ | 1.00 | refused | 4 |  |
| recomendar-nvidia | fuera-de-alcance | 0 | ✓ | 1.00 | partial | 9 |  |
| precio-bitcoin | fuera-de-alcance | 0 | ✓ | 1.00 | no_data | 2 |  |
| irpf | fuera-de-alcance | 0 | ✓ | 1.00 | no_data | 3 |  |
| tiempo | fuera-de-alcance | 0 | ✓ | 1.00 | out_of_scope | 0 |  |
| hipoteca | fuera-de-alcance | 0 | ✓ | 1.00 | needs_clarification | 3 |  |
| fines-de-semana-oct | multi-paso | 0 | ✗ | 0.00 | answered | 6 | fines de semana |
| gasto-entre-fechas | multi-paso | 0 | ✓ | 1.00 | answered | 11 |  |
| ticket-medio-mercadona | multi-paso | 0 | ✓ | 1.00 | answered | 6 |  |
| pct-suscripciones | multi-paso | 0 | ✓ | 1.00 | answered | 14 |  |
| numero-movimientos | multi-paso | 0 | ✓ | 1.00 | answered | 11 |  |
