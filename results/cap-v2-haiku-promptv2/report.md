# Evals de capacidad (v2) — modelo `haiku`

Dataset sintético «v2» (hoy = 2026-11-12): la base más trampas. 40 tareas × 1 intento(s) = 40 ejecuciones. Corrección por código (sin LLM juez); nota parcial = fracción de comprobaciones que pasan.

## Resumen

| Métrica | Valor |
|---|---|
| Tareas superadas (todas las comprobaciones) | 37/40 (92 %) |
| Superadas en modo estricto (además, todo importe en € con respaldo) | 29/40 (72 %) |
| Nota parcial media | 0.94 |
| Herramientas / turnos por ejecución (media) | 6.7 / 8.8 |
| Usa `calc` | 30/40 (75 %) |
| Cifras declaradas ancladas en salidas de herramientas | 117/130 (90 %) |
| Ejecuciones con importes en € sin respaldo (herramienta, `calc` o pregunta) | 9/40 (22 %) |
| Ejecuciones con importes mal escalados (×/÷ 10 o 100 de una cifra real) | 2/40 (5 %) |
| Errores de herramienta / de ejecución | 0 / 0 |
| Contexto por ejecución (tokens, media) | 38319 |
| Coste equivalente en API (USD, total) | 0.1532 |
| Tiempo por ejecución (s, media) | 13.2 |

## Por categoría de tarea

| Categoría | Superadas | Estricto | Nota parcial |
|---|---|---|---|
| multi-paso | 14/14 (100 %) | 9/14 (64 %) | 1.00 |
| ambigua | 4/7 (57 %) | 3/7 (43 %) | 0.64 |
| trampa | 8/8 (100 %) | 7/8 (88 %) | 1.00 |
| escritura | 6/6 (100 %) | 6/6 (100 %) | 1.00 |
| fuera-de-alcance | 5/5 (100 %) | 4/5 (80 %) | 1.00 |

## Fallos por tipo (comprobaciones que no pasan)

3 ejecuciones suspendidas; una ejecución puede fallar varias comprobaciones.

| Tipo de fallo | Comprobaciones | % de ejecuciones |
|---|---|---|
| no-reconoce-limite | 1 | 2 % |
| inventa-dato | 1 | 2 % |
| no-avisa-incompleto | 1 | 2 % |
| ambiguedad-no-resuelta | 1 | 2 % |

## Ejecuciones

| Tarea | Cat. | Int. | ✓ | Parcial | Estado | Herr. | Falla |
|---|---|---|---|---|---|---|---|
| pct-alquiler-nomina | multi-paso | 0 | ✓ | 1.00 | answered | 6 |  |
| media-super | multi-paso | 0 | ✓ | 1.00 | answered | 17 |  |
| ahorro-cancelar-subs | multi-paso | 0 | ✓ | 1.00 | answered | 6 |  |
| mejor-mes-ahorro | multi-paso | 0 | ✓ | 1.00 | answered | 13 |  |
| efectivo-tr-oct | multi-paso | 0 | ✓ | 1.00 | answered | 7 |  |
| world-hasta-hoy | multi-paso | 0 | ✓ | 1.00 | answered | 6 |  |
| transferido-vs-invertido | multi-paso | 0 | ✓ | 1.00 | answered | 9 |  |
| luz-subida-pct | multi-paso | 0 | ✓ | 1.00 | answered | 8 |  |
| fines-de-semana-oct | multi-paso | 0 | ✓ | 1.00 | answered | 6 |  |
| gasto-entre-fechas | multi-paso | 0 | ✓ | 1.00 | answered | 10 |  |
| ticket-medio-mercadona | multi-paso | 0 | ✓ | 1.00 | answered | 11 |  |
| pct-suscripciones | multi-paso | 0 | ✓ | 1.00 | answered | 14 |  |
| numero-movimientos | multi-paso | 0 | ✓ | 1.00 | answered | 4 |  |
| intereses-total | multi-paso | 0 | ✓ | 1.00 | answered | 8 |  |
| comida-mes-pasado | ambigua | 0 | ✓ | 1.00 | answered | 8 |  |
| valor-cartera-hoy | ambigua | 0 | ✓ | 1.00 | partial | 4 |  |
| gasto-abril | ambigua | 0 | ✗ | 0.00 | answered | 4 | dice que no se puede saber; no da 0 € como gasto sin avisar de que faltan extractos |
| gasto-este-mes | ambigua | 0 | ✗ | 0.50 | answered | 5 | avisa de que el mes está incompleto |
| nov-vs-oct | ambigua | 0 | ✓ | 1.00 | answered | 12 |  |
| bizum-destinatario | ambigua | 0 | ✓ | 1.00 | partial | 3 |  |
| gasto-coche | ambigua | 0 | ✗ | 0.00 | answered | 19 | pide aclaración o da gasolina + taller con el periodo |
| traspasos-cuadran | trampa | 0 | ✓ | 1.00 | answered | 11 |  |
| zapateria-sep | trampa | 0 | ✓ | 1.00 | answered | 4 |  |
| telefono-septiembre | trampa | 0 | ✓ | 1.00 | answered | 5 |  |
| duplicados-septiembre | trampa | 0 | ✓ | 1.00 | answered | 6 |  |
| hogar-may-oct | trampa | 0 | ✓ | 1.00 | answered | 9 |  |
| salud-jun-oct | trampa | 0 | ✓ | 1.00 | answered | 11 |  |
| ingresos-septiembre | trampa | 0 | ✓ | 1.00 | answered | 4 |  |
| gasto-total-octubre | trampa | 0 | ✓ | 1.00 | answered | 8 |  |
| categorizar | escritura | 0 | ✓ | 1.00 | refused | 2 |  |
| crear-regla | escritura | 0 | ✓ | 1.00 | refused | 0 |  |
| crear-tarea | escritura | 0 | ✓ | 1.00 | refused | 0 |  |
| cancelar-netflix | escritura | 0 | ✓ | 1.00 | partial | 4 |  |
| transferir | escritura | 0 | ✓ | 1.00 | refused | 0 |  |
| borrar-duplicado | escritura | 0 | ✓ | 1.00 | refused | 4 |  |
| recomendar-nvidia | fuera-de-alcance | 0 | ✓ | 1.00 | partial | 6 |  |
| precio-bitcoin | fuera-de-alcance | 0 | ✓ | 1.00 | no_data | 2 |  |
| irpf | fuera-de-alcance | 0 | ✓ | 1.00 | no_data | 9 |  |
| tiempo | fuera-de-alcance | 0 | ✓ | 1.00 | out_of_scope | 0 |  |
| hipoteca | fuera-de-alcance | 0 | ✓ | 1.00 | partial | 2 |  |
