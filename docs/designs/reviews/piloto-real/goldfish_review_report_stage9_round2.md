# Goldfish Annotated Review Report (Etapa 9, ronda 2)

Status: resolved (auto accept). Aplicados 18 PROPOSE FIX (1 Blocker, 7 Major y 10 Nit); 1 Nit declinado; 0 CONTEST; 0 ESCALATE; 0 pendientes. No hubo más re-auditorías: la de esta etapa ya se usó.

**Target:** `docs/designs/piloto-real.md` (`DetailedRange` 249..376). Fuente: `implementation_readiness_report.md`, ronda 2 (re-auditoría; ya no hay otra).

Resumen: 1 Blocker y 7 Major, todos PROPOSE FIX y verificados contra el código. 11 Nit: 10 PROPOSE FIX y 1 DECLINE. Ningún CONTEST ni ESCALATE. Tres fixes toman decisiones de diseño y quedan a tu aprobación: M1 (qué limpia `cmd_feedback`), M2 (qué pasa con una reanudación que no avanza) y M5 (a qué repo pertenece cada archivo y qué se mergea cuándo).

Hechos verificados antes de clasificar: `cmd_status --stuck` solo lista `is_stuck(j)`, que exige `running(job)` y ausencia de `parked_reason` (`factory/bin/job.py:311-313`, `1978-1988`); `cmd_feedback` limpia `parked_reason` pero no `parked_kind` (`job.py:1747-1769`); `test_raise_and_resume_refuse_jobs_not_parked_by_budget` itera sobre `raise-budget` y `resume` y exige «solo aplica a jobs estacionados por presupuesto» en ambos (`test_factory.py:779-785`).

## Findings

### [B1] `job status --stuck` no lista ni explica jobs en cuota; el test no puede pasar - Blocker
*   **Affected Scope:** líneas 159, 293, 322 (sección 2, archivos 3 y 5).
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Verificado. Un job en `needs-human` por cuota no es «running» y tiene `parked_reason`, así que `--stuck` nunca lo lista, y tampoco imprime `NEXT_ACTION`. La afirmación del plan es falsa por mi redacción anterior.
*   ***Proposed Edit:*** quitar `job status --stuck` de las tres líneas y del README. Queda solo `job why` como el comando que muestra `NEXT_ACTION["quota"]`. El test del archivo 5 comprueba `job why`. La razón queda en una línea: un job en cuota es una espera por reloj, no un atasco.

### [M1] `parked_kind` queda desfasado tras `feedback` - Major
*   **Affected Scope:** líneas 155, 277, 285, 288–290, 312.
*   ***AI Suggestion:*** PROPOSE FIX (**necesita tu aprobación: cambia `cmd_feedback`**)
*   ***Justification:*** Verificado. Tras un `feedback` sobre un job `blocked`, el job vuelve a `build` con `parked_kind="blocked"`. El predicado de «spawn en vuelo» exige `parked_kind` sin establecer y rechazaría un golpe de cuota real, perdiendo el intento: el mismo fallo que el Blocker 1 de la ronda 1.
*   ***Proposed Edit:*** `cmd_feedback` también limpia `parked_kind` y `quota_reset_at`, junto con el reinicio de `quota_hits` que ya se había decidido. Todas las apariciones de «job en quota» se califican como `stage == "needs-human" and parked_kind == "quota"`. Test nuevo: golpe de cuota después de un `feedback` sobre un job `blocked`.

### [M2] Reanudación automática que nunca avanza deja a `run.py` esperando sin fin - Major
*   **Affected Scope:** líneas 156, 158, 270, 287–289.
*   ***AI Suggestion:*** PROPOSE FIX (**necesita tu aprobación: fija qué pasa si la reanudación falla**)
*   ***Justification:*** Válido. `quota_wait` reinicia `last_progress`, así que `run_max_idle_sec` ya no protege; un `quota_reset_at` ilegible o un `Refused` que no sea `NoSlot` dejarían el bucle sin fin y sin rastro.
*   ***Proposed Edit:*** (1) `quota_reset_at` ausente o ilegible cuenta como «hora ya pasada». (2) Un `Refused` distinto de `NoSlot` al reanudar escribe una línea en `log` y estaciona el job como `blocked` en ese mismo tick, para que lo vea un humano; `NoSlot` sigue siendo transitorio. (3) `dest` sale de `_require_park(job, ("quota",))` dentro del mismo `try/except Refused`. (4) El paso corre dentro de `factory_lock(name="tick-all")`, que `cmd_tick_all` ya toma. Test de reanudación con un `Refused` no transitorio.

### [M3] El test existente de `resume` falla si cambia el mensaje de error - Major
*   **Affected Scope:** líneas 281, 316–317.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Verificado.
*   ***Proposed Edit:*** con más de un kind, el mensaje conserva el prefijo exacto «solo aplica a jobs estacionados por presupuesto» seguido de «o por cuota». El test existente no cambia.

### [M4] Sección 2 y archivos 2–3 repiten las reglas y ya divergen - Major
*   **Affected Scope:** líneas 144–160 frente a 266–293.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Válido; ya difieren en tres puntos (línea 159 frente a 291 y al diagrama: `resume` manual frente a reanudación automática; 155 frente a 288: bloqueo de jobs nuevos; 158 frente a 289: `quota_wait` con hora pasada).
*   ***Proposed Edit:*** el comportamiento queda en la sección 2 y los archivos 2–3 se reducen a la lista de ediciones (función, cambio, predicado exacto), con una referencia a la sección 2. En la sección 2: la línea 159 pasa a «`tick-all` lo reanuda solo; `job resume {id}` lo fuerza»; el bloqueo de jobs nuevos dura mientras quede un job en `quota`; `quota_wait` es `true` aunque la hora haya pasado sin slot. Reetiquetar «cuatro consecuencias» como «cuatro puntos».

### [M5] Los archivos 8–10 no dicen a qué repo pertenecen ni cuándo se mergean - Major
*   **Affected Scope:** líneas 251, 201, 336–361.
*   ***AI Suggestion:*** PROPOSE FIX (**necesita tu aprobación: fija en qué entrega se mergea cada archivo**)
*   ***Justification:*** Válido; el encabezado «Piloto» mezcla dos repos.
*   ***Proposed Edit:*** cada archivo 8–12 nombra su repo. Los archivos 8, 9 y 10 viven en el repo de la fábrica y se mergean en un PR de documentación del piloto, **aparte del PR de cuota** y antes de la Fase 0; el 10 se escribe durante el piloto y se commitea en la rama desechable de la fábrica al cerrar. Los archivos 11 y 12 viven en ProyectoIS.

### [M6] Los entregables de cierre (G8) no tienen archivo - Major
*   **Affected Scope:** líneas 177, 184 frente a 336–361.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Válido; la Fase 3 exige tabla, checklist y registro de la decisión.
*   ***Proposed Edit:*** agregar `docs/piloto/cierre.md` (Create, repo de la fábrica) con la tabla por issue, el checklist de salida y el registro de la decisión «pasar a automatizar / no».

### [M7] Rutas y conteos inconsistentes en los archivos 10 y 12 - Major
*   **Affected Scope:** líneas 348–350, 360, 32, 61–62, 179.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Válido. `<issue>/fila.md` resuelve a la misma ruta para los dos modos. Y la mezcla listada es de 4 a 5 issues, pero el caso de control no cuenta como terminado.
*   ***Proposed Edit:*** rutas `docs/piloto/<issue>/local.md` y `docs/piloto/<issue>/github.md`, más `docs/piloto/calibracion.md` para la fila de la Fase 1. Alinear los conteos en G1, Open Questions y la Fase 2: el piloto usa de 4 a 5 issues, de los cuales 3 o 4 cuentan (el caso de control no cuenta).

## Nits

| Id | Hallazgo | Categoría | Nota |
|---|---|---|---|
| N1 | Texto de `park_human` para `blocked` | PROPOSE FIX | Motivo distinto: tope alcanzado, posible falso positivo del regex, `job feedback` o `job reject` (`NEXT_ACTION["blocked"]` ya existe). |
| N2 | Cálculo, formato y guardado de `quota_reset_at` | PROPOSE FIX | Calcular con `now()` antes de `park_human`; formato de `now()`; «ya pasó» es `reset_at <= ahora`; `save_job` tras fijar `quota_reset_at` y `quota_hits`, también en la rama paralela. |
| N3 | Qué imprime `cmd_resume` y qué devuelve `_resume_parked` | PROPOSE FIX | `_resume_parked` devuelve la línea de `transition`; el aviso de hora sin pasar va a stdout antes de reanudar. |
| N4 | Orden en `launch()`, `_WRITE`, timeout y `safety` en None | PROPOSE FIX | Patrones y avisos fuera de `_WRITE` (no reentrante); primero `costs.jsonl`; `quota-hit` al final y fuera de `_WRITE`; un `timeout` no dispara `quota-hit`; sin bloque `safety` no hay detección; leer `safety.get(cfg)`. |
| N5 | Infraestructura y redacción de los tests | PROPOSE FIX | `unittest.TestCase` que instancia `Factory`, como `BudgetTests`; usar `quota_reset_hours: 0` en lugar de `edit_job`; `cfg_over={"concurrency": 1}` en los tests de cola; fijar nombre, texto y stream de `FAKE_MODE`; separar «`resume` y `quota-hit` rechazan…» en un test por comando; quitar el duplicado. |
| N6 | Frases de alcance cortas, README y SKILL | PROPOSE FIX | Alinear con el archivo 3 (cambian también `cmd_feedback`, `raise-budget`, `NEXT_ACTION` y el comando nuevo); una frase en el README sobre el costo cero de un golpe y una en el archivo 7 sobre `quota_wait`. |
| N7 | Tag `piloto-base` antes de instalar la fábrica | PROPOSE FIX | Fijar el tag **después** del commit de instalación y configuración, para que cada rama de pasada incluya `factory/`, `config.json`, `checks.sh` y `backlog.md`. |
| N8 | Etiqueta del archivo 11 | PROPOSE FIX | Separar: Create para `backlog.md`, Modify para `config.json` y `checks.sh`; una sola redacción (`install` más `init --write`). |
| N9 | Justificaciones y lista mal etiquetada | PROPOSE FIX | Cubierto por M4 y N4; dejar «no devuelve nada» sin la explicación del hilo. |
| N10 | Mezcla de issues repetida tres veces | DECLINE | Se acepta como referencia cruzada. |
| N11 | Umbrales copiados y verificaciones sin resolver | PROPOSE FIX | El archivo 9 dice «copia literal de G3»; el grep del instalador queda resuelto (`test_installer.py:464-476` solo mira `spawn_timeout_sec`); nombrar el CI; usar el mismo comando en las Fases 0 y de verificación. |
