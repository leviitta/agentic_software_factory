# Comprehension Test: `docs/designs/piloto-real.md`

Revisor: `egm-comprehension` (lector ingenuo, sin contexto adicional). Rangos: `FeatureRange` 1..193 y `DetailedRange` 194..304. Sin estándar de documento.

## Paraphrase: FeatureRange 1..193

**Qué propone.** Correr un piloto de 3 a 5 issues reales en el repo `leviitta/ProyectoIS`. El piloto usa una rama desechable, solo claude, un issue a la vez y con aprobación humana en cada merge. Cada issue se procesa dos veces desde la misma base (`piloto-base`): una en modo `local` y otra en modo `github`. Antes de empezar se fijan por escrito una rúbrica de calidad (A líneas retocadas, B tipo de retoques, C tiempo de corrección), los criterios de parada y la regla de salida. La regla de salida es: al menos 3 issues terminados, ninguno grave y al menos dos tercios «limpios». Si se cumple, se diseña un disparador autónomo. Para que el piloto sea fiable hace falta un PR previo y separado a la fábrica. Ese PR detecta el límite de uso de Claude Pro mediante `safety.quota_patterns`, devuelve el intento gastado, estaciona el job con `parked_kind="quota"` y lo reanuda solo cuando pasa la hora estimada de reinicio. El PR no incluye ningún regex. Los regex se copian de una muestra real en la Fase 1. Además se configura la fábrica para el piloto (concurrency 1, harness claude, modelo sonnet, integraciones apagadas, aprobación humana para los tres niveles de riesgo, `checks.sh` real) y se lleva un registro manual por issue y por modo en `docs/piloto/`.

**Cómo funciona el sistema existente, según el documento.** La fábrica lleva un issue por intake, spec, implementación, gate de checks, revisión, aprobación y merge. Scripts Python controlan el estado: `job.py` es la máquina de estados y el único que escribe `job.json`. `run.py` orquesta con `tick-all` y `launch()`, que corre `claude -p`. Los topes de gasto están en USD, así que no detectan la cuota de Pro. Cada spawn cuenta un intento y, tras 2 reintentos, el job pasa a `needs-human` con el motivo falso «no produjo contrato válido». `human_required()` solo pide humano con riesgo alto o superficies auth/payments. Ya existe un patrón de estacionamiento por presupuesto (`parked_kind="budget"` y `resume`) que el cambio reutiliza. El único respaldo empírico es un banco de 4 tareas doradas (5/5, 1,92 USD) sobre un repo de juguete.

## Paraphrase: DetailedRange 194..304

Hay dos entregas con sha distinto. La primera es el PR de cuota (archivos 1–7) a la fábrica y se mergea antes. Añade `quota_patterns` (vacía) y `quota_reset_hours` (5) a los valores por defecto y a la config plantilla. `launch()` detecta la coincidencia de regex, llama al nuevo `quota-hit` y marca `"quota": true` en `costs.jsonl`. `job.py` incorpora `cmd_quota_hit`, que resta el intento, estaciona el job y guarda `quota_reset_at`. También generaliza `_require_budget_park` a `_require_park(job, kinds)` y extrae `_resume_parked`. `tick-all` reanuda jobs vencidos, no crea jobs nuevos mientras haya uno en cuota con la hora sin pasar y emite `quota_wait`. `waits_for_human()` devuelve `False` para cuota. Se añaden la entrada de `NEXT_ACTION`, el registro del comando en la CLI, una lista de tests con agentes falsos y cambios en README y SKILL. La segunda entrega es el piloto (archivos 8–12): este diseño, `docs/piloto/README.md` con runbook, rúbrica, regla de salida y plantilla de fila, un directorio por issue y modo, la config de ProyectoIS en la rama desechable y los 3–5 issues con etiqueta `factory`. La verificación consiste en `selftest` en OK, `tests/test_installer.py` sin cambios y comprobaciones de `doctor`, `canary` y `smoke_harness` en ProyectoIS. La Fase 1 usa un issue trivial con `run --once` y mide `/usage`. Los regex reales no se pueden validar antes del piloto.

## Hallazgos

### Blocker

Ninguno. Ambos rangos se pueden parafrasear.

### Major

1. **Contradicción en la interfaz de `quota-hit` (líneas 123, 212, 220, 224).** El Technical Plan define `quota-hit <id> [--reset-at <iso>]` y el Detailed Plan lo registra con `--output` y `--reset-at`. El diagrama (línea 79) pasa `<salida>` como posicional. Un lector no sabe si `<salida>` es el texto de stderr o la clave `key`. Hay que unificar la firma.
2. **«Fase 1» se usa sin definir (líneas 115, 117, 135, 283, 299).** No hay una lista de fases ni de sus pasos y salidas. No se dice cuándo termina ni qué ocurre si el límite no aparece en un issue trivial. Tampoco se dice quién añade los regex ni cómo.
3. **Fuentes inconsistentes para la hora de reinicio (líneas 126, 213, 220, 223–224).** Una línea dice «`parked_at` más 5 horas» y otra `parked_at` más `safety.quota_reset_hours`. `launch()` pasa `--reset-at <iso>` sin explicar de dónde saca esa hora si `claude -p` no la entrega. Falta decir quién calcula el valor por defecto y cuándo.
4. **Contradicción sobre la pausa de `run.py` (líneas 122, 134, 213, 254).** El Technical Plan dice que `run.py` no tiene lógica de pausa. El Detailed Plan le añade manejo de `quota_wait` en `main()`. La línea 134 es engañosa: la pausa sí requiere un cambio en `run.py`.
5. **Estado «Proposed» frente a «ya aprobado» (líneas 4, 267).** El encabezado dice `Status: Proposed` y el archivo 8 dice «Este diseño, ya aprobado» y «sin el estado Draft». El archivo 8 se describe como derivado de `design_draft.md`, que el documento no define.
6. **Mutación manual poco explicada (línea 148).** No dice cuándo se hace, quién, ni si cuenta para A/B/C o para «issue grave». No dice qué pasa si ningún test falla. El resultado se guarda (línea 278) pero no entra en la regla de salida.
7. **«Terminado» y «limpio» ambiguos (líneas 36–39).** No se define «terminado» (¿cuenta el issue ambiguo que acaba en `needs-info`? ¿cómo se puntúa A/B/C ahí?). La condición A usa «20 % o 5 líneas» sin decir si basta una. No se dice qué ocurre si `local` y `github` difieren. «Merge roto» no explica cómo se detecta.
8. **Supuestos de entorno no explicados (líneas 33, 139–142, 280–283).** Nadie dice quién crea `piloto-base` ni cuándo. No se dice sobre qué rama integra el modo `local` por fast-forward ni cómo se reinicia entre pasadas. El clon en WSL (línea 142) no figura en el plan detallado.
9. **Referencias de código sin ancla estable (líneas 23, 24, 120, 128, 221, 226 y otras).** Las citas `archivo:línea` quedan obsoletas al primer cambio. Hay conceptos del código sin definir: `launch()`, `make_spawn`, `park_human`, `alloc_slot`, `transition`, `factory_lock`, `Refused`, `spawns[key]`, `rounds_used`, `NEXT_ACTION`, `waits_for_human()`.

### Nit

1. Términos propios sin definir: `intake`, `gate`, `guard`, `job why`, `job status --stuck`, `needs-human`, `needs-info`, `canary`, `doctor --check autonomy`, `costs.jsonl`, `spend.jsonl`, `guard.log`, `decision.md`, `review.md`, `job summary`, «banco de PR 9», «tareas doradas», `factory-trustworthy`, «Etapa 5». Faltan un glosario o enlaces. La línea 11 dice «PR 1–9» sin enlace.
2. Línea 118: «Etapa 5» y «revisor» se refieren al proceso EGM sin explicarlo; la sección mezcla historia de la decisión con el diseño.
3. Línea 101: `(factory/bin/run.py)` no lleva número de línea, a diferencia del resto.
4. Línea 39: «Cada issue cuenta una vez por modo» no aclara si «dos tercios de los terminados» se calcula por issue o por pasada.
5. Línea 29: alterna entre «Technical Plan», «sección 2» y «sección 4» sin numerar las secciones del diseño.
6. Línea 196: «archivos 1–7» incluye `config.json` y los tests, pero la línea 114 enumera el contenido del PR sin README ni SKILL.
7. Línea 233: los números de línea de `config.json` (316 y 321-326) conviene revisarlos para que sigan vigentes.
8. Línea 294: «solo si cambia algún perfil (no se prevé)» no dice quién decide eso.
9. Línea 268: «Se registra en `docs/designs/SITEMAP.md` o `README.md` si existen» deja una instrucción condicional sin resolver.
10. Línea 304: «Drafted with EGM» no se explica.
