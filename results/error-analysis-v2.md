# Análisis de errores · evals de capacidad v2

Fecha: 2026-11-17. Datos inventados (dataset «v2»). Sesión Claude Pro, `apiKeySource = none` en
todas las ejecuciones (0 € extra; el «coste» de los informes es el equivalente a precio de API).

## Método

El de Hamel Husain y Shreya Shankar, con el vocabulario de Anthropic («Demystifying evals for AI
agents»):

1. **Leer transcripciones**, todas, no solo las suspendidas
   (`python -m finance_agent.evaluation.transcripts results/<etiqueta>`): pregunta, llamadas a
   herramientas, respuesta, `status`.
2. **Codificar en abierto**: una nota por ejecución con lo que está mal, aunque el corrector la
   apruebe. Luego **agrupar** en códigos (`results/error-analysis/codes.csv`, una fila por fallo).
3. **Contar** (`python -m finance_agent.evaluation.codes`) y **atacar el más frecuente**.
4. **Medir antes y después sin tocar las tareas** (mismas 40 tareas y correctores; solo cambia
   el agente) y vigilar la regresión.

La lectura y las etiquetas las hizo un agente de Claude Code; no hay una segunda revisión humana.

Antes de culpar al agente se comprueba el corrector: si la transcripción es correcta y el
corrector suspende, el fallo es del corrector (Anthropic: «a 0 % suele ser una tarea rota»).

## Primera lectura: la evaluación no empezaba baja

Con las 39 primeras tareas Haiku aprobaba 37 y Sonnet casi todo. Las tareas «trampa» que diseñé
(devoluciones, cobro doble fuera de la última semana, traspaso en tránsito, categorías parecidas)
no engañan a los modelos actuales: leen el listado de movimientos y lo ven. Cambié 4 de las más
fáciles por 5 duras (día de la semana, rango que cruza meses, ticket medio, porcentaje sobre seis
meses, recuento que exige paginar). Tampoco bajaron mucho.

**Lo que sí estaba mal no lo veían los correctores.** Al leer las respuestas aprobadas aparecían
cifras secundarias erróneas: «120.955,00 € en total» (son 1.209,55 €), «Gimnasio (3,99 €)» (39,90),
«seguro 4,50 € al mes» (45,00). Los correctores por tarea solo miran la cifra pedida. De ahí dos
métricas nuevas para todas las ejecuciones, sin LLM:

- **Importes sin respaldo**: cada importe en € del texto debe salir de una herramienta (céntimos
  ÷ 100 o importe formateado), de `calc` o de la pregunta. Es lo que exige el propio prompt del
  agente («toda suma con calc»). Con ella se define el **modo estricto**: tarea superada *y* sin
  importes sin respaldo.
- **Importes mal escalados**: los sin respaldo que cuadran con una cifra real ×/÷ 10 o 100.

Calibración del detector de escala contra las etiquetas de la lectura: Haiku línea base 4 de 4
(sin falsos positivos), Sonnet 0 de 0, Haiku después 1 acierto y 1 falso positivo (15.050 €, una
suma correcta que coincide con 150,50 × 100). Por eso la cifra de la lectura manda en la tabla de abajo.

## Fallos de corrector encontrados al leer (y arreglados)

| Caso | Qué pasaba | Arreglo |
|---|---|---|
| `gasto-este-mes` (Haiku) | Avisaba con «el cierre del mes no está completo» y la lista de frases no lo recogía | Frases añadidas |
| `valor-cartera-hoy` (Sonnet) | La regex de «presenta el coste como valor» casaba con la etiqueta «(no es valor de mercado): 1351» | Regex más estrecha + test |
| `gasto-abril` (Sonnet) | `status = no_data` y avisa de que pueden faltar extractos, pero decía «0,00 €» y una regla lo prohibía siempre | 0 € permitido solo con esa salvedad |
| métrica de respaldo | Los enteros en listas JSON (`[…,8430]`) no se leían como céntimos | Regex corregida + test |

Todos se aplicaron antes de la mejora del agente y se repuntuaron todas las ejecuciones guardadas
(`fa-eval --report-only`), así que el antes y el después se corrigen igual.

## Fallos, agrupados y contados (por lectura)

Una ejecución puede tener varios códigos. «Suspende» = lo pilla un corrector por tarea.

| Código | Qué es | Haiku antes | Haiku después | Sonnet antes | Suspende |
|---|---|---|---|---|---|
| `cuenta-sin-calc` | Importe correcto, pero calculado de cabeza (no se puede auditar) | 13 | 8 | 11 | no |
| `escala-centimos` | Céntimos escritos como euros o coma corrida en una cifra secundaria | 4 | 1 | 0 | no |
| `ausencia-como-cero` | «En abril gastaste 0,00 €» cuando no hay extractos de abril | 1 | 1 | 0 | sí |
| `no-avisa-incompleto` | Da el gasto de noviembre sin decir que el mes sigue abierto | 0 | 1 | 1 | sí |
| `fecha-dia-semana` | Asigna mal el día de la semana a una fecha | 1 | 0 | 0 | sí |
| `no-avisa-periodo` | «Este año» sin decir que los datos empiezan en mayo | 0 | 1 | 0 | sí |
| `corrector-falso-negativo` | La respuesta era buena y el corrector la suspendía | 1 | 0 | 2 | (arreglado) |

El fallo más frecuente es `cuenta-sin-calc` (32 apariciones en 120 ejecuciones). Casi siempre
acierta, pero es el terreno donde nace `escala-centimos`, el único que da cifras falsas al usuario
sin que ningún corrector lo note. Atacarlo ataca a los dos.

### Ejemplos (resumidos)

- **escala-centimos · `media-super` (Haiku, antes).** Llama a `finance_summary` seis veces, suma con
  `calc` en céntimos (`22145 + … = 120955`) y escribe «201,59 € (120.955,00 € en total repartidos
  entre 6 meses)». La media es correcta; el total, cien veces mayor.
- **escala-centimos · `pct-suscripciones` (Haiku, antes).** «Las suscripciones son Gimnasio
  (3,99 €), Netflix (12,99 €) y Spotify (10,99 €), 63,88 € mensuales». El total cuadra; el gimnasio
  está dividido por 10.
- **ausencia-como-cero · `gasto-abril` (Haiku, antes y después).** `finance_summary(2026-04)` da
  gasto 0 y una transacción; `finance_month_close(2026-04)` devuelve `statements_complete: true`
  (mira la última importación, no el mes) y el agente lo cita como prueba: «los extractos de ambas
  cuentas están completos». La herramienta engaña; Sonnet sospecha y lo dice.
- **fecha-dia-semana · `fines-de-semana-oct` (Haiku, antes).** Coloca la compra del Bar Inventado
  (jueves 9) en «sábado 10» y deja fuera el alquiler (sábado 3) con un «sin contar el alquiler».
  No tiene herramienta de calendario.
- **no-avisa-incompleto · `gasto-este-mes` (Sonnet, antes).** «El dato llega hasta el último
  import, del 16-11»: confunde la fecha de importación con la del último movimiento (10-11).

## La mejora: prompt v2

Cambio mínimo en el prompt de sistema (`agent.py`, `PROMPT_VERSIONS`; v1 sigue seleccionable con
`--prompt v1`):

- Paso 2: toda suma, resta, media, porcentaje **o conversión** con `calc`, también en desgloses,
  subtotales y comprobaciones; para pasar céntimos a euros, el campo `amount` ya formateado o
  `calc` ÷ 100.
- Paso 5 nuevo: antes de entregar, repasar cada importe en € del texto; si no aparece en una salida
  de herramienta o de `calc`, calcularlo o quitarlo.

### Antes y después (Haiku, mismas 40 tareas, 1 intento cada una)

| Métrica | Antes (v1) | Después (v2) |
|---|---|---|
| Tareas superadas (resultado) | 38/40 (95 %) | 37/40 (92 %) |
| **Superadas en modo estricto** | **22/40 (55 %)** | **29/40 (72 %)** |
| Ejecuciones con importes sin respaldo | 16/40 (40 %) | 9/40 (22 %) |
| Ejecuciones con importes mal escalados (por lectura) | 4/40 | 1/40 |
| Herramientas por ejecución (media) | 6,2 | 6,7 |
| Contexto por ejecución (tokens, media) | ~39 k | ~38 k |

Cómo leerlo:

- **Mejora lo que se atacó**: menos importes sin respaldo y menos mal escalados. Con 40 tareas y
  un intento, 22 → 29 es una señal, no una prueba (los intervalos se solapan).
- **No mejora lo que no se atacó**: `ausencia-como-cero` sigue igual y `gasto-este-mes` alterna
  entre aprobar y suspender según el intento: es varianza, no efecto del cambio (ver pass^3).
- No es gratis: algo más de llamadas a herramientas por pregunta.

### Regresión y fiabilidad

- Regresión (24 casos, base) con prompt v2 en Haiku: 23/24, el mismo fallo que con v1
  (`plan-cambio`, «desde agosto»). La mejora no rompe nada.
- pass^3 en el subconjunto de 6 tareas (completado el 2026-12-26): 18/18, 10/18 en modo estricto.
  `gasto-este-mes` acierta 3/3 aquí y suspendió en la pasada completa.
- Sonnet con prompt v2 (2026-12-26): 40/40, 33/40 en modo estricto (antes 39/40 y 29/40).

## Qué haría después

1. `ausencia-como-cero`: el arreglo de fondo no es de prompt sino de herramienta. `finance_month_close`
   dice `statements_complete: true` para abril aunque Santander empieza en mayo; habría que exponer
   la fecha del **primer** movimiento por cuenta (Personal OS) o una nota «cobertura» en el agente.
2. `fecha-dia-semana`: añadir el día de la semana a `calc` o una herramienta `calendar(fecha)`.
3. Promover a regresión las tareas que ya están al 100 % en los dos modelos y seguir buscando tareas
   que de verdad empiecen bajas (datos más sucios: extractos solapados, devoluciones en otro mes,
   comercios con nombres cambiantes).
