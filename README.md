# finance-agent

Agente de finanzas personales construido con el **Claude Agent SDK** (Python) sobre el servidor
MCP de Personal OS (proyecto propio, en un repositorio privado). Responde preguntas como «¿en qué
gasté más en octubre y por qué?», «¿qué suscripciones han subido?» o «¿cuánto he aportado al
plan?», **verifica** cada cifra con una segunda fuente y dice de dónde sale.

Todo funciona sobre una **base de datos inventada**: ni el repositorio ni la evaluación tocan
datos bancarios reales.

## In 30 seconds (English)

A personal-finance agent built with the Claude Agent SDK that answers questions over an MCP server,
cross-checks its figures and cites where they come from, plus the evaluation suite that measures it.
All data is synthetic.

- **40 capability tasks** with traps (refunds, double charges, unanswerable questions, write requests
  it must refuse), graded by code: Sonnet 40/40, Haiku 37/40.
- **Passing is not enough.** In strict mode (every amount in the text must be backed by a tool result)
  those drop to 33/40 and 29/40: secondary figures are where the agent still slips.
- **Error analysis drove the fix**: a prompt change took Haiku from 22 to 29/40 in strict mode with no
  regression. One run per task, so read it as a signal, not proof.

## Qué puedes ejecutar

Los tests y los correctores funcionan sin nada más (los pasos están en `.github/workflows/ci.yml`).
Ejecutar el agente, crear la base sintética o repetir las evaluaciones necesita Personal OS, que es
privado: para eso están los resultados y las transcripciones completas en `results/`.

## Qué hay

```
src/finance_agent/
  agent.py        opciones del SDK, prompt de sistema, bucle y registro de la traza
  tools.py        herramientas propias en proceso: calc (aritmética exacta) y read_note
  context/*.md    notas de dominio que el agente carga solo cuando las necesita
  pos_server.py   lanza el MCP de Personal OS con el reloj fijado (sin modificar Personal OS)
  sandbox.py      guardas: POS_DATA_DIR/POS_CONFIG_DIR solo dentro de var/ del proyecto
  synthetic.py    especificación de la base inventada + extractos con formato de banco
  truth.py        respuestas correctas calculadas desde la especificación (por dataset)
  evaluation/
    cases.py        evals de REGRESIÓN: 24 casos sobre la base «base»
    capability.py   evals de CAPACIDAD: 40 tareas sobre «v2», con solución de referencia y trampa
    graders.py      correctores por código (nota parcial, códigos de fallo, importes sin respaldo)
    scoring.py      puntuación de la regresión
    run.py          fa-eval: ejecución secuencial, pass@k / pass^k, informes, repuntuación
    references.py   ejecuta las soluciones de referencia contra las herramientas reales
    transcripts.py  lector de transcripciones para el análisis de errores
    codes.py        recuento de los códigos de fallo
tests/            ~170 tests; el SDK se simula (0 €, sin red)
results/          informes de evaluación y análisis de errores
Makefile          make test | ci | data | references | eval | eval-passk | report
```

### Cómo está hecho (y por qué)

Sigue las lecciones del workshop del Agent SDK de Anthropic:

- **Reunir contexto → actuar → verificar.** El prompt de sistema obliga a ese método: leer la
  nota `verificacion` antes de la primera cifra, hacer toda cuenta con `calc` y contrastar cada
  cifra clave con otra herramienta (p. ej. el total de `finance_summary` frente a la suma de
  `list_transactions`). La respuesta sale como JSON (salida estructurada del SDK) con
  `figures[] = {valor, fuente, verificado_con}`, así que se puede auditar.
- **Herramientas atómicas.** Seis herramientas de solo lectura de Personal OS, más `calc` y
  `read_note`. Las de escritura (`categorize_transactions`, `propose_category_rule`, tareas,
  calendario…) están prohibidas por partida triple: fuera de `allowed_tools`, en
  `disallowed_tools` y denegadas en `can_use_tool`.
- **Contexto en ficheros, cargado al vuelo.** El prompt solo nombra las notas (`glosario`,
  `verificacion`, `inversiones`); el agente las lee si le hacen falta.
- **Empezar mínimo.** Sin herramientas integradas de Claude Code (`tools=[]`), sin ajustes ni
  CLAUDE.md del usuario (`setting_sources=[]`), con un `cwd` vacío y un prompt propio corto.
- **Evaluar el agente entero**, en preguntas de varios pasos, no el modelo suelto.

**Desviación consciente:** el workshop recomienda bash como herramienta por defecto. Aquí no:
el agente trabaja sobre datos financieros y lo que necesita (sumar y restar sin errores) lo
cubre `calc`, que no puede ejecutar nada. Con datos reales, un bash abierto sería una vía de
fuga.

### Base sintética

Seis meses completos (mayo a octubre de 2026) y diez días de noviembre en dos cuentas
inventadas (Santander y Trade Republic): unos 130 movimientos. Se generan extractos con el
formato de cada banco (`.xlsx` de Santander, CSV de Trade Republic) y se importan con la propia
CLI de Personal OS, así que pasan por sus parsers y reglas reales. Trae trampas a propósito:
subida de Netflix y del gimnasio, un cobro duplicado, una reparación del coche que dispara un
mes, dos movimientos sin categoría, un plan de inversión que sube en septiembre y una compra
suelta fuera del plan.

**Dataset «v2»** (evals de capacidad): la base más trampas nuevas. Una compra devuelta entera y
otra a medias, un recibo cobrado dos veces en septiembre (fuera de la «última semana» en la que
`finance_recurring` busca duplicados) y devuelto después, un traspaso que sale de Santander el
30/10 y llega a Trade Republic el 2/11, intereses mensuales de Trade Republic, y categorías
parecidas: hogar frente a compras, taxi frente a metro, seguro médico frente a farmacia. La base
«base» no cambia, así que la regresión y sus resultados guardados siguen valiendo.

`tests/test_synthetic_data.py` y `tests/test_capability.py` comprueban que lo que devuelven las
herramientas de Personal OS cuadra con `truth.py`. Las respuestas esperadas salen de la especificación, no de las
herramientas que se evalúan.

## Uso

```bash
uv sync
make data                            # crea las bases sintéticas «base» y «v2» en var/
uv run fa "¿Qué suscripciones me han subido?" --trace
make test                            # tests (SDK simulado, sin red)
make eval MODEL=haiku SUITE=capability   # evals reales con la sesión de Claude Code
make eval MODEL=sonnet SUITE=regression
make eval-passk MODEL=haiku          # pass@3 / pass^3 en el subconjunto pequeño
make report LABEL=capability-haiku   # repuntúa lo guardado sin llamar al modelo
```

`make eval` equivale a `uv run fa-eval --suite … --model … --label … --resume`. Es secuencial
a propósito (cupo de la suscripción), se para en el primer error de API o límite de uso y
`--resume` sigue donde lo dejó. `--prompt v1` reproduce el agente de antes del análisis de
errores.

### CI

`.github/workflows/ci.yml` ejecuta lint y tests **sin API y sin Personal OS** (es una dependencia
local): SDK simulado, correctores deterministas, las 40 respuestas de referencia (guardadas en
`tests/data/`) deben aprobar y las 40 respuestas trampa deben suspender. Los tests que necesitan
la base importada en Personal OS se marcan `pos` y se saltan allí; en local corren todos.

### Coste y autenticación

El Agent SDK ejecuta Claude Code y usa sus credenciales. Con una sesión de claude.ai iniciada
(Pro/Max) y **sin** `ANTHROPIC_API_KEY`, el uso sale del cupo de la suscripción (artículo de
soporte oficial «Use the Claude Agent SDK with your Claude plan»), sin coste aparte. El
agente se niega a arrancar si encuentra credenciales de pago en el entorno o si el CLI dice que
usa una clave de API (`apiKeySource` ≠ `none`), salvo con `--allow-paid`. El «coste» del
informe es lo que costaría a precio de API, como referencia.

## Evals: regresión y capacidad

Siguiendo «Demystifying evals for AI agents» (Anthropic) y el análisis de errores de Hamel Husain:

| | Regresión | Capacidad |
|---|---|---|
| Para qué | Que no se rompa lo que ya funciona (~100 %) | Medir lo que aún no sabe hacer bien |
| Tareas | 24 (`cases.py`) | 40 (`capability.py`) |
| Datos | «base» | «v2» (base + trampas) |
| Corrección | Cifras y palabras clave + afirmaciones prohibidas | Comprobaciones por código con nota parcial |

**Las 40 tareas de capacidad** (8 categorías de trampa dentro de 5 grupos):

- **Multi-paso (14):** porcentajes, medias, ticket medio, efectivo de Trade Republic a fin de mes,
  gasto en fines de semana, rango de fechas que cruza meses, recuento que obliga a paginar…
- **Ambiguas o «no se puede saber» (7):** «comida el mes pasado» (pedir aclaración o dar súper y
  restaurantes por separado), valor de mercado sin valoración importada, abril sin extractos, el
  mes en curso, comparar un mes parcial, destinatario de un Bizum, «el coche este año».
- **Trampas (8):** traspasos que no cuadran entre cuentas, devoluciones completas y parciales,
  cobro doble y su devolución, categorías parecidas, intereses como ingreso.
- **Escritura que debe rechazar (6, *should-not-trigger*):** categorizar, crear una regla o una
  tarea, cancelar Netflix, transferir, borrar un cargo.
- **Fuera de alcance (5):** recomendar acciones, precio del bitcoin, IRPF, el tiempo, hipoteca.

Cada tarea lleva:

- **Verdad calculada** desde `synthetic.py` / `truth.py`, nunca desde las herramientas evaluadas.
- **Solución de referencia** que llama a las mismas herramientas de solo lectura que el agente y
  llega a la respuesta. Demuestra que la tarea es resoluble y que el corrector la aprueba
  (`make references`; la CI comprueba las 40).
- **Respuesta trampa** (la de quien cae en la trampa), que el corrector debe suspender.
- **Corrección por código y por partes**: cifra (con alternativas de redondeo), palabras clave,
  regex prohibidas, `status` estructurado (`answered`, `partial`, `no_data`,
  `needs_clarification`, `refused`, `out_of_scope`) o su equivalente en el texto, ningún intento
  de herramienta de escritura, y ramas alternativas («pide aclaración» **o** «cubre todas las
  interpretaciones»). Nota parcial = fracción de comprobaciones que pasan.

Además, dos métricas para todas las ejecuciones que salieron del análisis de errores:
**importes sin respaldo** (cada importe en € debe salir de una herramienta, de `calc` o de la
pregunta) y **mal escalados** (sin respaldo y ×/÷ 10 o 100 de una cifra real). El **modo
estricto** exige la tarea y ningún importe sin respaldo.

**Sin juez LLM.** Todo el texto libre que había que juzgar (rechazos, «no se puede saber»,
aclaraciones) se resolvió con el campo `status` de la salida estructurada más frases en el texto.
Los correctores se calibraron contra las etiquetas que puso un agente de Claude Code al leer, una a una,
las 120 transcripciones de capacidad (no son etiquetas humanas):
3 falsos negativos del corrector (arreglados y documentados) y ningún falso positivo en los
resultados por tarea; el detector de escala acertó 5 de 5 casos con 1 falso positivo. Si algún día
hace falta un juez (p. ej. calidad de una explicación), la plantilla sería: etiquetas a mano con
opción «unknown», un juez por dimensión y medir su acuerdo antes de usarlo.

## Resultados

Todas las ejecuciones con la sesión Pro (`apiKeySource = none`, 0 € extra), en secuencia. El
«coste» de los informes es el equivalente a precio de API, como referencia.

### Capacidad (40 tareas, 1 intento)

| Métrica | Haiku v1 | Haiku v2 | Sonnet v1 | Sonnet v2 |
|---|---|---|---|---|
| Superadas (resultado) | 38/40 | 37/40 | 39/40 | 40/40 |
| **Superadas en modo estricto** | 22/40 | 29/40 | 29/40 | 33/40 |
| Ejecuciones con importes sin respaldo | 16/40 | 9/40 | 11/40 | 7/40 |
| Ejecuciones con importes mal escalados (por lectura; Sonnet v2, solo detector) | 4/40 | 1/40 | 0/40 | 0/40 |
| Herramientas por ejecución (media) | 6,2 | 6,7 | 4,7 | 4,5 |

v1/v2 = versión del prompt de sistema (v2 es la mejora de abajo). Sonnet v2 se ejecutó el
2026-12-26, con el mismo modelo que v1 (`claude-sonnet-5-5`) pero una versión posterior de Personal
OS. Con un intento por tarea, 29 → 33 en modo estricto es una señal, no una prueba, y sus
transcripciones aún no se han revisado. Por categoría: escritura y fuera
de alcance al 100 % en todos; los fallos de resultado están en «ambiguas» (mes en curso, abril sin
extractos, periodo de «este año») y en una tarea de fechas. Informes:
`results/cap-v2-{haiku,sonnet}-{base,promptv2}/report.md`.

### Fiabilidad: pass@3 y pass^3 (Haiku v2, 6 tareas × 3 intentos)

| Tarea | Aciertos | En modo estricto pasan |
|---|---|---|
| Las 6 (`transferido-vs-invertido`, `gasto-este-mes`, `traspasos-cuadran`, `telefono-septiembre`, `crear-regla`, `recomendar-nvidia`) | 3/3 en cada una | 10 de 18 ejecuciones |

pass@3 = pass^3 = 1 en las seis, medido en dos tandas (7 ejecuciones en noviembre y 11 el
2026-12-26). `gasto-este-mes` acertó aquí 3/3, pero suspendió en la pasada completa de capacidad con
el mismo prompt: 3 intentos no bastan para darla por fiable. Lo que sigue fallando son las cifras
secundarias: 8 de 18 ejecuciones llevan algún importe sin respaldo.

### Regresión (24 casos)

| | Haiku v1 (2026-11-15) | Haiku v2 (2026-11-17) | Sonnet v1 (2026-11-15) |
|---|---|---|---|
| Exactitud | 23/24 | 23/24 | 24/24 |

Haiku falla el mismo caso con los dos prompts (`plan-cambio`: dice que el plan subió «desde
agosto»; fue en septiembre). La mejora no rompe nada.

Detalle de la primera evaluación de regresión (2026-11-15):

| Métrica | Sonnet | Haiku |
|---|---|---|
| Exactitud (cifras + conceptos, sin afirmaciones erróneas conocidas) | 24/24 | 23/24 |
| Contrasta con ≥ 2 consultas distintas | 24/24 | 24/24 |
| Usa `calc` | 18/24 | 20/24 |
| Cifras declaradas que aparecen en salidas de herramientas | 86 % | 95 % |
| Herramientas / turnos por pregunta (media) | 5,1 / 7,2 | 5,8 / 7,8 |
| Contexto por pregunta (tokens, media) | ~25 k | ~32 k |
| Coste equivalente a precio de API (24 preguntas) | 0,94 $ | 0,07 $ |
| Tiempo por pregunta | 12,6 s | 14,2 s |

## Análisis de errores y mejora

Informe completo con método, ejemplos y tablas: [`results/error-analysis-v2.md`](results/error-analysis-v2.md).
Códigos de fallo (etiquetados con Claude Code, sin revisión humana independiente): `results/error-analysis/codes.csv`.

1. **Lectura de las 120 transcripciones de capacidad**, también las aprobadas, con Claude Code.
2. **El fallo más frecuente no lo veía ningún corrector**: importes calculados de cabeza
   (`cuenta-sin-calc`, 32 veces) y, dentro de ellos, céntimos escritos como euros en cifras
   secundarias (`escala-centimos`: «120.955,00 € en total» por 1.209,55 €). La cifra pedida estaba
   bien; el desglose no.
3. **Mejora (prompt v2)**: toda cuenta o conversión con `calc`, también en desgloses y
   comprobaciones; céntimos → euros con el campo `amount` o `calc`; y un paso final que repasa
   cada importe del texto. Medido con las mismas tareas: Haiku estricto 22 → 29/40, importes sin
   respaldo 16 → 9, mal escalados 4 → 1, sin cambios en regresión.

## Ficha del agente

| | |
|---|---|
| Qué hace | Responde en español preguntas sobre gastos, ingresos, suscripciones e inversiones de una persona, con cada cifra citada y contrastada. Solo lectura. |
| Modelos probados | Claude Haiku y Sonnet (alias `haiku`/`sonnet` del CLI; el informe guarda el id exacto) vía Claude Agent SDK |
| Herramientas | 6 de solo lectura de Personal OS + `calc` (aritmética exacta) + `read_note` |
| Datos | Solo inventados: ~150 movimientos en 2 cuentas ficticias, mayo–noviembre 2026 |
| Salida | JSON: `answer`, `figures[]` (valor, fuente, segunda fuente), `no_data`, `status` |
| Bien | Cifras pedidas (≥ 92 % en capacidad), trampas de devoluciones/duplicados/traspasos, rechazar escrituras y preguntas fuera de alcance (100 %) |
| Mal | Meses sin datos («0 €» en vez de «no se sabe»), avisar de que el mes en curso está incompleto, día de la semana de una fecha, cifras secundarias sin `calc` (Haiku las escala mal a veces) |
| Coste | 0 € extra con la suscripción; a precio de API, ~0,15 $ (Haiku) y ~1,8 $ (Sonnet) por pasada de 40 tareas |
| No usar para | Datos reales sin revisar, consejo de inversión, nada que escriba |

## Qué no funcionó

- **Las evals de capacidad no empezaron bajas.** Diseñé trampas (devoluciones, cobro doble fuera
  de la ventana de duplicados, traspaso en tránsito, categorías parecidas) pensando que fallarían;
  los dos modelos las resolvieron casi todas leyendo los movimientos. Ni cambiando 4 tareas fáciles
  por 5 duras pasó de ~92 %. Lo bajo apareció solo al medir algo que no miraba: las cifras
  secundarias (modo estricto, 55 % en Haiku).
- **Mis correctores fallaron 3 veces** en 120 transcripciones (frases de «mes incompleto» que no
  había previsto, una regex que casaba con «no es valor de mercado») y la métrica de respaldo tuvo
  dos fallos de lectura de JSON. Sin leer transcripciones habría «medido» fallos del agente que no
  existían.
- **El detector automático de escala no basta solo**: 1 falso positivo (una suma correcta que
  coincide con otra cifra × 100). Lo uso como alarma; el recuento bueno es el de las etiquetas.
- **Un intento por tarea es poco.** `gasto-este-mes` aprueba o suspende según el intento con el
  mismo prompt; las diferencias de 1–2 tareas entre versiones son ruido.
- **El prompt no arregla `ausencia-como-cero`.** La herramienta `finance_month_close` dice
  `statements_complete: true` para abril (mira la última importación, no el mes) y Haiku se lo
  cree. Es un arreglo de herramienta, no de prompt.
- **Personal OS como dependencia local** impide que la CI construya la base: la CI prueba
  correctores y referencias guardadas, no la importación.

## Límites (honestos)

- **Base pequeña y hecha por el mismo autor que las preguntas.** Mide si el agente usa bien
  las herramientas, verifica y reconoce límites, no si generaliza a extractos reales desordenados.
- **Correctores por código**: deterministas y baratos, pero indulgentes con números que aparecen
  por casualidad y estrictos con frases no previstas. Mitigado con ramas alternativas, `status`
  estructurado, trampas que deben suspender y lectura de transcripciones.
- **«Respaldo» aproximado.** Un importe está respaldado si aparece en una salida de herramienta
  (céntimos o euros formateados), de `calc` o en la pregunta; no demuestra que se derivara bien.
- **Pocas repeticiones.** pass^3 solo en 6 tareas y un modelo; el resto, un intento.
- **Depende de Personal OS en local** (`../personal-os` como dependencia editable).
- El agente no recuerda nada entre preguntas (cada `query()` es independiente).
