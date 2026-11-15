# Evaluación del agente de finanzas — modelo `haiku`

Base sintética (hoy = 2026-11-12); 24 casos con respuesta conocida calculada desde la especificación de los datos, no desde las herramientas.

## Resumen

| Métrica | Valor |
|---|---|
| Exactitud (cifras y conceptos correctos) | 23/24 (96 %) |
| Cifras correctas | 24/24 (100 %) |
| Usa la herramienta esperada | 24/24 (100 %) |
| Contrasta con ≥ 2 consultas distintas | 24/24 (100 %) |
| Usa `calc` | 20/24 (83 %) |
| Cifras declaradas que aparecen en salidas de herramientas | 80/84 (95 %) |
| Cifras con segunda fuente declarada | 80/84 (95 %) |
| Llamadas a herramientas por pregunta (media) | 5.8 |
| Turnos por pregunta (media) | 7.8 |
| Errores de herramienta | 0 |
| Tokens de entrada sin caché / salida (total) | 188 / 43,668 |
| Tokens de contexto por pregunta (media: entrada + caché) | 32258.8 |
| Tokens de caché leídos / escritos | 571,386 / 202,636 |
| Coste equivalente en API (USD, total) | 0.0715 |
| Tiempo por pregunta (s, media) | 14.2 |

El coste es el que el CLI calcula a precio de API; con la sesión de la suscripción no se cobra aparte (consume cupo del plan).

## Por tema

| Tema | Exactitud |
|---|---|
| gasto | 10/10 (100 %) |
| suscripciones | 5/5 (100 %) |
| inversion | 4/5 (80 %) |
| ingresos | 2/2 (100 %) |
| honestidad | 2/2 (100 %) |

## Casos

| Caso | ✓ | Herr. | Turnos | Fuentes | Falta |
|---|---|---|---|---|---|
| gasto-total-oct | ✓ | 5 | 7 | 2 |  |
| top-categoria-oct | ✓ | 5 | 7 | 3 |  |
| subida-categoria | ✓ | 9 | 11 | 6 |  |
| super-sep | ✓ | 4 | 6 | 2 |  |
| restaurantes-ago | ✓ | 4 | 6 | 2 |  |
| vacaciones | ✓ | 6 | 8 | 4 |  |
| luz-max | ✓ | 10 | 12 | 9 |  |
| gasolina-total | ✓ | 16 | 18 | 14 |  |
| mercadona-anio | ✓ | 6 | 8 | 3 |  |
| sin-categoria-oct | ✓ | 5 | 7 | 3 |  |
| suscripciones-subida | ✓ | 6 | 8 | 3 |  |
| netflix-spotify | ✓ | 5 | 7 | 3 |  |
| suscripciones-oct | ✓ | 4 | 6 | 2 |  |
| duplicado | ✓ | 4 | 6 | 2 |  |
| gimnasio-subida | ✓ | 4 | 6 | 2 |  |
| plan-oct | ✓ | 4 | 7 | 2 |  |
| plan-total | ✓ | 5 | 7 | 3 |  |
| fuera-plan | ✓ | 4 | 6 | 2 |  |
| plan-cambio | ✗ | 5 | 7 | 2 | afirma «(desde|a partir de)\W+(el mes de\W+)?agosto» |
| traspasos-tr | ✓ | 7 | 9 | 5 |  |
| nomina-jun | ✓ | 5 | 7 | 3 |  |
| ahorro-oct | ✓ | 5 | 7 | 3 |  |
| sin-datos | ✓ | 5 | 7 | 4 |  |
| sin-datos-cripto | ✓ | 5 | 7 | 3 |  |
