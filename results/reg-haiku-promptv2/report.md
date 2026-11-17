# Evaluación del agente de finanzas — modelo `haiku`

Base sintética (hoy = 2026-11-12); 24 casos con respuesta conocida calculada desde la especificación de los datos, no desde las herramientas.

## Resumen

| Métrica | Valor |
|---|---|
| Exactitud (cifras y conceptos correctos) | 23/24 (96 %) |
| Cifras correctas | 24/24 (100 %) |
| Usa la herramienta esperada | 24/24 (100 %) |
| Contrasta con ≥ 2 consultas distintas | 24/24 (100 %) |
| Usa `calc` | 18/24 (75 %) |
| Cifras declaradas que aparecen en salidas de herramientas | 80/86 (93 %) |
| Cifras con segunda fuente declarada | 71/86 (83 %) |
| Llamadas a herramientas por pregunta (media) | 5.5 |
| Turnos por pregunta (media) | 7.6 |
| Errores de herramienta | 0 |
| Tokens de entrada sin caché / salida (total) | 180 / 42,338 |
| Tokens de contexto por pregunta (media: entrada + caché) | 31196.6 |
| Tokens de caché leídos / escritos | 556,985 / 191,554 |
| Coste equivalente en API (USD, total) | 0.0689 |
| Tiempo por pregunta (s, media) | 10.5 |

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
| gasto-total-oct | ✓ | 6 | 8 | 3 |  |
| top-categoria-oct | ✓ | 6 | 8 | 3 |  |
| subida-categoria | ✓ | 7 | 9 | 4 |  |
| super-sep | ✓ | 5 | 7 | 2 |  |
| restaurantes-ago | ✓ | 4 | 6 | 2 |  |
| vacaciones | ✓ | 5 | 7 | 3 |  |
| luz-max | ✓ | 8 | 10 | 7 |  |
| gasolina-total | ✓ | 11 | 13 | 9 |  |
| mercadona-anio | ✓ | 5 | 7 | 3 |  |
| sin-categoria-oct | ✓ | 5 | 8 | 3 |  |
| suscripciones-subida | ✓ | 8 | 10 | 3 |  |
| netflix-spotify | ✓ | 6 | 8 | 3 |  |
| suscripciones-oct | ✓ | 4 | 6 | 2 |  |
| duplicado | ✓ | 3 | 5 | 2 |  |
| gimnasio-subida | ✓ | 4 | 6 | 2 |  |
| plan-oct | ✓ | 4 | 6 | 2 |  |
| plan-total | ✓ | 9 | 11 | 7 |  |
| fuera-plan | ✓ | 4 | 6 | 2 |  |
| plan-cambio | ✗ | 3 | 5 | 2 | afirma «(desde|a partir de)\W+(el mes de\W+)?agosto» |
| traspasos-tr | ✓ | 5 | 7 | 3 |  |
| nomina-jun | ✓ | 5 | 7 | 3 |  |
| ahorro-oct | ✓ | 7 | 9 | 3 |  |
| sin-datos | ✓ | 5 | 7 | 4 |  |
| sin-datos-cripto | ✓ | 4 | 6 | 3 |  |
