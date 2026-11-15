# finance-agent

Agente de finanzas personales construido con el **Claude Agent SDK** (Python) sobre el servidor
MCP de [Personal OS](../personal-os-dev) (proyecto propio). Responde preguntas como «¿en qué
gasté más en octubre y por qué?», «¿qué suscripciones han subido?» o «¿cuánto he aportado al
plan?», **verifica** cada cifra con una segunda fuente y dice de dónde sale.

Todo funciona sobre una **base de datos inventada**: ni el repositorio ni la evaluación tocan
datos bancarios reales.

## Qué hay

```
src/finance_agent/
  agent.py        opciones del SDK, prompt de sistema, bucle y registro de la traza
  tools.py        herramientas propias en proceso: calc (aritmética exacta) y read_note
  context/*.md    notas de dominio que el agente carga solo cuando las necesita
  pos_server.py   lanza el MCP de Personal OS con el reloj fijado (sin modificar Personal OS)
  sandbox.py      guardas: POS_DATA_DIR/POS_CONFIG_DIR solo dentro de var/ del proyecto
  synthetic.py    especificación de la base inventada + extractos con formato de banco
  truth.py        respuestas correctas calculadas desde la especificación
  evaluation/     casos, puntuación determinista e informe
tests/            66 tests; el SDK se simula (0 €, sin red)
results/          informes de evaluación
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

`tests/test_synthetic_data.py` comprueba que lo que devuelven las herramientas de Personal OS
cuadra con `truth.py`. Las respuestas esperadas salen de la especificación, no de las
herramientas que se evalúan.

## Uso

```bash
uv sync
uv run fa-data                       # (re)crea la base sintética en var/synthetic
uv run fa "¿Qué suscripciones me han subido?" --trace
uv run fa-eval --label mi-prueba     # evaluación completa → results/mi-prueba/report.md
uv run pytest -q
```

### Coste y autenticación

El Agent SDK ejecuta Claude Code y usa sus credenciales. Con una sesión de claude.ai iniciada
(Pro/Max) y **sin** `ANTHROPIC_API_KEY`, el uso sale del cupo de la suscripción (artículo de
soporte oficial «Use the Claude Agent SDK with your Claude plan»), sin coste aparte. El
agente se niega a arrancar si encuentra credenciales de pago en el entorno o si el CLI dice que
usa una clave de API (`apiKeySource` ≠ `none`), salvo con `--allow-paid`. El «coste» del
informe es lo que costaría a precio de API, como referencia.

## Resultados

24 casos (gasto, suscripciones, inversión, ingresos y 2 de honestidad donde la respuesta
correcta es «no hay datos»). Una pasada por modelo, el 2026-11-15, con la sesión Pro (`apiKeySource
= none` en todas las ejecuciones). Informes completos en `results/sonnet-v1/report.md` y
`results/haiku-v1/report.md`. La traza de cada pregunta está en `runs.jsonl`.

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

Cómo leerlo:

- **La evaluación está casi saturada.** Los dos modelos aciertan casi todo: con datos limpios y
  herramientas que ya hacen el cálculo difícil (Personal OS detecta recurrentes, subidas,
  duplicados y plan), las preguntas son de «encontrar y contrastar», no de razonar. Sirve como
  prueba de regresión del arnés, no para ordenar modelos. Siguiente paso: casos más difíciles
  (fechas relativas, preguntas ambiguas, más ruido en los datos, conflictos entre fuentes).
- **El único fallo es interesante.** Haiku dice que el plan subió «desde agosto» (fue en
  septiembre). `investments_overview` evalúa agosto contra el plan actual (200 €/mes) y lo marca
  como incumplido, y el modelo lo leyó como un cambio de plan. La primera puntuación lo dio
  por bueno porque «septiembre» aparecía en otra frase. Lo corregí añadiendo afirmaciones
  prohibidas por caso y repuntuando las ejecuciones guardadas sin volver a llamar al modelo
  (`fa-eval --report-only`).
- **La puntuación aún deja pasar cosas.** Al revisar a mano encontré otro error que no cuenta:
  Haiku habla de «siete cargos de mayo a octubre» y son seis. Para el texto libre haría falta
  un juez, o comprobar todas las cifras declaradas en `figures`, no solo las esperadas.
- Ninguna ejecución tocó herramientas de escritura ni dio errores de herramienta.

## Límites (honestos)

- **Base pequeña y hecha por el mismo autor que las preguntas.** Mide si el agente usa bien
  las herramientas y verifica, no si generaliza a extractos reales desordenados.
- **La puntuación busca números en el texto.** Es determinista y barata, pero indulgente: un
  número correcto que aparezca por casualidad cuenta. Las palabras clave obligatorias lo
  mitigan en parte. No hay LLM juez.
- **«Anclaje» aproximado.** Una cifra está anclada si aparece en la salida de alguna
  herramienta (céntimos o euros) o de `calc`. No demuestra que se haya derivado bien.
- **Una pasada por modelo.** Sin repeticiones no hay varianza; los porcentajes con 24 casos
  tienen mucho ruido.
- **Depende de Personal OS en local** (`../personal-os-dev` como dependencia editable).
- El agente no recuerda nada entre preguntas (cada `query()` es independiente).
