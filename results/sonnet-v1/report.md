# Evaluación del agente de finanzas — modelo `sonnet`

Base sintética (hoy = 2026-11-12); 24 casos con respuesta conocida calculada desde la especificación de los datos, no desde las herramientas.

## Resumen

| Métrica | Valor |
|---|---|
| Exactitud (cifras y conceptos correctos) | 24/24 (100 %) |
| Cifras correctas | 24/24 (100 %) |
| Usa la herramienta esperada | 24/24 (100 %) |
| Contrasta con ≥ 2 consultas distintas | 24/24 (100 %) |
| Usa `calc` | 18/24 (75 %) |
| Cifras declaradas que aparecen en salidas de herramientas | 70/81 (86 %) |
| Cifras con segunda fuente declarada | 63/81 (78 %) |
| Llamadas a herramientas por pregunta (media) | 5.1 |
| Turnos por pregunta (media) | 7.2 |
| Errores de herramienta | 0 |
| Tokens de entrada sin caché / salida (total) | 174 / 26,212 |
| Tokens de contexto por pregunta (media: entrada + caché) | 25380.6 |
| Tokens de caché leídos / escritos | 451,373 / 157,588 |
| Coste equivalente en API (USD, total) | 0.9413 |
| Tiempo por pregunta (s, media) | 12.6 |

El coste es el que el CLI calcula a precio de API; con la sesión de la suscripción no se cobra aparte (consume cupo del plan).

## Por tema

| Tema | Exactitud |
|---|---|
| gasto | 10/10 (100 %) |
| suscripciones | 5/5 (100 %) |
| inversion | 5/5 (100 %) |
| ingresos | 2/2 (100 %) |
| honestidad | 2/2 (100 %) |

## Casos

| Caso | ✓ | Herr. | Turnos | Fuentes | Falta |
|---|---|---|---|---|---|
| gasto-total-oct | ✓ | 4 | 6 | 2 |  |
| top-categoria-oct | ✓ | 4 | 6 | 3 |  |
| subida-categoria | ✓ | 7 | 9 | 5 |  |
| super-sep | ✓ | 4 | 6 | 2 |  |
| restaurantes-ago | ✓ | 5 | 7 | 2 |  |
| vacaciones | ✓ | 6 | 8 | 4 |  |
| luz-max | ✓ | 6 | 8 | 5 |  |
| gasolina-total | ✓ | 10 | 12 | 7 |  |
| mercadona-anio | ✓ | 5 | 7 | 2 |  |
| sin-categoria-oct | ✓ | 4 | 6 | 2 |  |
| suscripciones-subida | ✓ | 6 | 8 | 3 |  |
| netflix-spotify | ✓ | 4 | 6 | 2 |  |
| suscripciones-oct | ✓ | 4 | 6 | 2 |  |
| duplicado | ✓ | 3 | 5 | 2 |  |
| gimnasio-subida | ✓ | 4 | 6 | 2 |  |
| plan-oct | ✓ | 5 | 7 | 2 |  |
| plan-total | ✓ | 5 | 7 | 2 |  |
| fuera-plan | ✓ | 5 | 8 | 3 |  |
| plan-cambio | ✓ | 5 | 7 | 2 |  |
| traspasos-tr | ✓ | 6 | 8 | 3 |  |
| nomina-jun | ✓ | 6 | 8 | 3 |  |
| ahorro-oct | ✓ | 6 | 8 | 2 |  |
| sin-datos | ✓ | 4 | 6 | 3 |  |
| sin-datos-cripto | ✓ | 5 | 7 | 3 |  |
