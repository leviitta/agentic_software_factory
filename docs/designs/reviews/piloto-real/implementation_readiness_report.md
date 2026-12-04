# Informe de revisión Goldfish: Implementation Readiness (ronda 2, reauditoría)

**Objetivo:** `docs/designs/piloto-real.md` (líneas 249..376, "Detailed Implementation Plan" hasta el final). El Technical Plan (64..205, sección 2 en especial) se usó como contexto. Este informe sustituye al de la ronda 1.

**Veredicto:** casi listo, pero no todavía. Los 2 Blockers de la ronda 1 quedan resueltos. Aparece 1 Blocker nuevo (una afirmación falsa sobre `job status --stuck`) y 7 Majors, dos de ellos con riesgo de espera infinita o pérdida de intentos tras un `feedback`.

Decisiones del autor respetadas (no se reabren): dos pasadas por issue, dos copias por issue, tope `quota_hits` con auto-reanudación en tick-all, sin regex en el PR, diseño en español.

## Estado de los revisores

| Revisor | Estado | Hallazgos (antes de deduplicar) |
| --- | --- | --- |
| `egm-implementation-readiness` (prefijo `ir`) | completed | 0 Blockers, 2 Majors, 5 Nits |
| `egm-codebase-details` (prefijo `cd`) | completed | 1 Blocker, 2 Majors, 6 Nits |
| `egm-style` (prefijo `st`) | completed | 0 Blockers, 4 Majors, 8 Nits |

Ningún revisor falló ni quedó "not run". Conteo tras deduplicar: **Blocker 1, Major 7, Nit 11**.

## Estado de los Blockers y Majors de la ronda 1

| Hallazgo de la ronda 1 | Estado | Nota |
| --- | --- | --- |
| Blocker 1: `quota-hit` en spawns paralelos | **Resuelto** | Líneas 150, 278, 310. Queda la salvedad de Major 1 de esta ronda (`parked_kind` desfasado). |
| Blocker 2: orden y errores de `cmd_tick_all` | **Resuelto** | Líneas 287-290; orden correcto frente a `job.py:1684-1717`. Quedan residuos en Major 2 y Nit 2. |
| Major 1: USD de un spawn de cuota | Resuelto | `usd: 0.0`, sin `append_spend`, test con `per_job_usd: 2` (269, 311). Orden respecto de `quota-hit` en Nit 4. |
| Major 2: "spawn en vuelo" | **Parcial** | Predicado exacto (277), pero falla tras `feedback` (Major 1). |
| Major 3: reinicio de `quota_hits` | Resuelto | Línea 285. |
| Major 4: `_resume_parked` / `cmd_resume` | **Parcial** | Se reabre como Major 3 (test existente de `resume`). |
| Major 5: detalles de `launch()` | Resuelto en lo esencial | Quedan detalles en Nit 4. |
| Major 6: `--output` y registro | Resuelto | Línea 292, verificada contra `job.py:2335`, 2346, 2363. |
| Major 7: infraestructura de tests | Resuelto casi todo | Detalles en Nit 5. |
| Major 8: huecos de cobertura | Parcial | El test de `status --stuck` no puede pasar (Blocker 1). |
| Major 9: archivo 8 "Create" | Resuelto | Ahora "Modify" (338-341). |

Consistencia entre la sección 2 y los archivos 1-7: los tres revisores verificaron tope, `blocked`, reinicio de `quota_hits`, spawn paralelo, `usd: 0.0`, reanudación automática, `done` y `quota_wait`, y no hallaron contradicción en esos puntos. Sí hay deriva textual en tres puntos (Major 4).

## Hallazgos priorizados (Blockers -> Major -> Nits)

### Blocker

#### Blocker 1. `job status --stuck` no lista ni explica jobs estacionados por cuota; el test no puede pasar - Severity: Blocker
* **Id:** `cd-2-1`
* **Reviewer Lens:** `egm-codebase-details`
* **Affected Scope:** líneas 159, 293, 322; `job.py:311-313`, 1965-1966, 1978-1987
* **Discrepancy Description:** el plan afirma que `job why` y `job status --stuck` muestran `NEXT_ACTION["quota"]` y exige un test. En el código, `cmd_status --stuck` lista solo `is_stuck(j)`, que exige `running(job)` y ausencia de `parked_reason`; un job en `needs-human` por cuota no cumple ninguna. Además `--stuck` imprime solo id, etapa y minutos, nunca `NEXT_ACTION`. Solo `job why` lo lee. Un job en cuota es una espera, no un atasco, así que el test de la línea 322 fallaría.
* **Rationale & Recommendation:** quitar `status --stuck` de las líneas 159, 293 y 322 (y del README, archivo 6, si se menciona), o declararlo como cambio explícito en `cmd_status`. Dejar solo `job why`.

### Major

#### Major 1. `parked_kind` queda desfasado tras `feedback` y rompe el predicado de "spawn en vuelo" y los de "job en quota" - Severity: Major
* **Id:** `cd-2-3` (también: `ir-2-1`)
* **Reviewer Lens:** `egm-codebase-details`, `egm-implementation-readiness`
* **Affected Scope:** líneas 155, 277, 285, 288-290, 312; `job.py:1747-1769`, 1411, 1818, 2071
* **Discrepancy Description:** `cmd_feedback` limpia `parked_reason` pero no `parked_kind`. Un job que vuelve a `build` tras `feedback` (por ejemplo desde `blocked` por el tope de cuota, que es la salida prevista) conserva `parked_kind` viejo. El predicado de la línea 277 exige "`parked_kind` no establecido", así que `quota-hit` rechaza con `Refused` un golpe real, no devuelve el intento y reintroduce el fallo del Blocker 1 de la ronda 1. Los tres puntos de "job en quota" (288-289) tampoco exigen `stage == "needs-human"`: un job en `quota` que recibe `feedback` queda en `build` con `parked_kind="quota"`; el paso 1 intenta reanudarlo (transición ilegal capturada), `quota_wait` queda en true y no se crean jobs nuevos.
* **Rationale & Recommendation:** elegir y documentar: (a) `cmd_feedback` limpia `parked_kind` y `quota_reset_at`, o (b) el predicado de spawn en vuelo usa solo etapa más `key in spawns`. Calificar todos los "en quota" como `stage == "needs-human" and parked_kind == "quota"`. Añadir un test: golpe de cuota después de `feedback` sobre un job `blocked`.

#### Major 2. Reanudación automática que nunca avanza deja a `run.py` esperando sin fin - Severity: Major
* **Id:** `ir-2-2` (también: `cd-2-7`, `ir-2-5`)
* **Reviewer Lens:** `egm-implementation-readiness`, `egm-codebase-details`
* **Affected Scope:** líneas 156, 158, 270, 287-289; `job.py:1680`
* **Discrepancy Description:** `quota_wait` reinicia `last_progress` mientras exista un job en `quota`, así que `run_max_idle_sec` ya no protege. Dos casos dejan al job sin reanudar y a `run.py` en bucle: `quota_reset_at` ausente o ilegible (`parse_at` devuelve None; el plan no dice qué hacer), y un `Refused` distinto de `NoSlot` (falta `parked_from`, transición `needs-human -> dest` ausente en una instalación vieja, worktree borrado). El plan solo dice "queda estacionado" y no escribe nada en `log`. Tampoco dice de dónde sale `dest` para `_resume_parked` ni que el paso 1 corre dentro de `factory_lock(name="tick-all")`.
* **Rationale & Recommendation:** decidir: `quota_reset_at` ilegible = "hora ya pasada" o estaciona como `blocked`; un `Refused` no transitorio escribe una línea en `log` y tiene tope de reintentos o se justifica que no hace falta; `dest` sale de `_require_park(job, ("quota",))` dentro del mismo `try/except Refused`. Añadir un test de reanudación con `Refused`.

#### Major 3. El test existente de `resume` falla si el mensaje de error cambia - Severity: Major
* **Id:** `cd-2-2`
* **Reviewer Lens:** `egm-codebase-details`
* **Affected Scope:** líneas 281, 316-317; `test_factory.py:779-785`
* **Discrepancy Description:** el plan dice que con `kinds == ("budget",)` el mensaje no cambia. Pero `test_raise_and_resume_refuse_jobs_not_parked_by_budget` itera sobre `raise-budget` y también sobre `resume`, y exige "solo aplica a jobs estacionados por presupuesto" en ambos. Con `cmd_resume` pasando `("budget","quota")` el mensaje "nombra los kinds aceptados" y esa mitad del test falla.
* **Rationale & Recommendation:** fijar la redacción del mensaje con varios kinds para que conserve el prefijo exacto, o listar ese test como modificado con el texto nuevo.

#### Major 4. Sección 2 y archivos 2-3 repiten las reglas y ya divergen - Severity: Major
* **Id:** `st-2-1`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** líneas 144-160 vs 266-293
* **Discrepancy Description:** las mismas reglas aparecen dos veces (spawn paralelo 150/278, reinicio de `quota_hits` 151/285, costo cero 152/269, consecuencias de `tick-all` 154-158/286-289, `run.py` 160/270) y ya difieren: la 159 dice "ejecuta `job resume {id}`" (implica paso manual) mientras la 291 y el diagrama (106) dicen que `tick-all` reanuda solo; la 155 bloquea jobs nuevos "mientras la hora no pasó" y la 288 "mientras quede algún job en quota"; la 158 y la 289 difieren en `quota_wait` cuando la hora pasó sin slot.
* **Rationale & Recommendation:** dejar el comportamiento en la sección 2 y reducir los archivos 2-3 a la lista de ediciones (función, cambio, predicado exacto). Si se mantiene la duplicación, alinear 159 con 291 y 155 con 288.

#### Major 5. Los archivos 8-10 no dicen a qué repo pertenecen ni cuándo se mergean - Severity: Major
* **Id:** `st-2-2`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** líneas 251, 201, 336-361
* **Discrepancy Description:** la 251 reparte "dos entregas con sha distinto" (PR de cuota y piloto 8-12), pero 8-10 viven en el repo de la fábrica (201) y 11-12 en ProyectoIS. El encabezado `#### Piloto` mezcla dos repos y no dice si 8-10 van en el PR de cuota o en otro posterior.
* **Rationale & Recommendation:** nombrar el repo en cada archivo 8-12 y decir en qué entrega se mergean 8-10.

#### Major 6. Los entregables de cierre (G8) no tienen archivo en el plan - Severity: Major
* **Id:** `st-2-3`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** líneas 177, 184 vs 336-361
* **Discrepancy Description:** la Fase 3 exige tabla por issue, checklist de salida y registro de la decisión en `docs/piloto/`, pero los archivos 9-10 cubren solo el README y `fila.md`.
* **Rationale & Recommendation:** añadir un archivo (por ejemplo `docs/piloto/cierre.md`, Create) o decir que vive en `docs/piloto/README.md`.

#### Major 7. Rutas y conteos inconsistentes en los archivos 10 y 12 - Severity: Major
* **Id:** `st-2-4`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** líneas 348-350, 360, 32, 61-62, 179
* **Discrepancy Description:** `docs/piloto/<issue>/fila.md` es "un archivo por issue y por modo", pero ambos modos resuelven a la misma ruta y la fila de calibración no tiene ruta. El archivo 12 dice "3-5 issues", pero la mezcla listada es de 4 a 5 y el caso de control no cuenta como terminado (39); la línea 61 ("6-10 corridas") debe coincidir.
* **Rationale & Recommendation:** usar `<issue>/<modo>.md` (o `<issue>-<modo>.md`) y nombrar la ruta de calibración. Decir "4-5 issues, de los cuales 3-4 cuentan" o equivalente y alinear 32, 61, 62, 179.

### Nit

#### Nit 1. Texto de `park_human(kind="blocked")` - Severity: Nit
* **Id:** `ir-2-3`
* **Reviewer Lens:** `egm-implementation-readiness`
* **Affected Scope:** líneas 147, 280, 291
* **Discrepancy Description:** el motivo descrito dice "`tick-all` lo reanuda solo", falso para el caso `blocked`.
* **Rationale & Recommendation:** fijar un texto distinto para el tope: tope alcanzado, `job feedback` o `job reject`, posible falso positivo del regex (`NEXT_ACTION["blocked"]` ya existe, `job.py:1912`).

#### Nit 2. Cálculo, formato y guardado de `quota_reset_at` - Severity: Nit
* **Id:** `ir-2-4` (también: `cd-2-8`, `st-2-9`)
* **Reviewer Lens:** `egm-implementation-readiness`, `egm-codebase-details`, `egm-style`
* **Affected Scope:** líneas 280, 287, 307; `job.py:58`, 1271
* **Discrepancy Description:** el motivo incluye la hora de reinicio, pero `parked_at` lo asigna `park_human` internamente. No se dice el formato (el de `now()`), que "ya pasó" es `reset_at <= ahora` (relevante con `quota_reset_hours: 0`), ni que hay que volver a llamar a `save_job` tras fijar `quota_reset_at` y `quota_hits`; la rama paralela tampoco dice que guarda el job.
* **Rationale & Recommendation:** calcular la hora con `now()` antes de `park_human`, usarla para `quota_reset_at`, indicar el formato, la comparación y los `save_job`.

#### Nit 3. `cmd_resume` no dice qué imprime ni qué devuelve `_resume_parked` - Severity: Nit
* **Id:** `cd-2-4`
* **Reviewer Lens:** `egm-codebase-details`
* **Affected Scope:** líneas 284, 291
* **Discrepancy Description:** hoy `cmd_resume` imprime la línea de `transition` que devuelve `_resume_after_budget`; `_resume_parked` se describe sin valor de retorno y el aviso de "hora no pasó" no dice dónde sale.
* **Rationale & Recommendation:** indicar que `_resume_parked` devuelve la línea de `transition` y que el aviso va a stdout antes de reanudar.

#### Nit 4. `launch()`: orden, `_WRITE`, `sf` None y timeout - Severity: Nit
* **Id:** `cd-2-5` (también: `ir-2-6`, `st-2-12`)
* **Reviewer Lens:** `egm-codebase-details`, `egm-implementation-readiness`, `egm-style`
* **Affected Scope:** líneas 93, 158, 267-270; `run.py:31`, 126-134
* **Discrepancy Description:** `_WRITE` es un `threading.Lock` no reentrante: guardar el conjunto de avisos dentro del bloque de ledger daría deadlock, y llamar a `quota-hit` (que toma `factory_lock`) bajo `_WRITE` bloquea a los demás hilos. `is_error` sale del JSON parseado; un `code == "timeout"` también cumple "exit distinto de 0". Con `safety.get(cfg)` en None no hay patrones. No se dice cómo lee `run.py` `safety.*`.
* **Rationale & Recommendation:** fijar el orden: evaluar patrones y avisos fuera de `_WRITE`, escribir primero `costs.jsonl`, llamar a `quota-hit` al final y fuera de `_WRITE`. Declarar si un timeout puede disparar `quota-hit` y que sin bloque `safety` no hay detección. Nombrar la llamada que lee `safety`.

#### Nit 5. Detalles de infraestructura y redacción de los tests - Severity: Nit
* **Id:** `cd-2-6` (también: `ir-2-7`, `st-2-7`)
* **Reviewer Lens:** `egm-codebase-details`, `egm-implementation-readiness`, `egm-style`
* **Affected Scope:** líneas 304-307, 314-316; `test_factory.py:115`, 679, 1098
* **Discrepancy Description:** `Factory` es un ayudante, no una clase de test; hay que decir "un `unittest.TestCase` que instancia `Factory`, como `BudgetTests`". `edit_job` vive en `StuckTests` (1098), después de `BudgetTests`: se copia o se usa `quota_reset_hours: 0`. `make_config` fija `concurrency: 2`: los tests de cola con un slot necesitan `cfg_over={"concurrency": 1}`. `FAKE_MODE` no fija nombre, texto ni stdout/stderr, y debe coincidir con el patrón; el test de `--once` necesita el patrón en `cfg_over["safety"]` y el `runner` con `{prompt_file}`. La línea 316 ("`resume` y `quota-hit` rechazan ... sin `--output`") es incorrecta para `resume` y ambigua con `parked_kind` (`quota-hit` acepta `quota` y `blocked`); la 314 repite 309 y 312.
* **Rationale & Recommendation:** corregir cada punto, separar la 316 en un test por comando nombrando los kinds aceptados y fusionar o quitar la 314.

#### Nit 6. Frases de alcance más cortas que el cambio real, README y SKILL - Severity: Nit
* **Id:** `cd-2-9` (también: `ir-2-7`)
* **Reviewer Lens:** `egm-codebase-details`, `egm-implementation-readiness`
* **Affected Scope:** líneas 66, 160, 188, 327, 332; `SKILL.md:19`
* **Discrepancy Description:** las líneas 66, 160 y 188 dicen que solo cambian `tick-all`, `resume` y `waits_for_human()`, pero también cambian `cmd_feedback`, `raise-budget` (por `_require_park`), `NEXT_ACTION` y el comando nuevo. La línea de costos de un golpe (`usd: 0.0`, `measured: false`) aparece en `cmd_summary` como "costo medido $0.000", y el README promete "nunca como $0" solo para no medidos. El bucle de `SKILL.md:19` ("hasta `out.done`") no menciona `quota_wait`.
* **Rationale & Recommendation:** alinear las frases con el archivo 3, añadir una frase al README (archivo 6) sobre el costo de un golpe y una al archivo 7 sobre `quota_wait`.

#### Nit 7. Orden del tag `piloto-base` y la instalación de la fábrica - Severity: Nit
* **Id:** `st-2-5`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** líneas 165, 174, 176, 353-356
* **Discrepancy Description:** la Fase 0 crea `piloto/base` y el tag antes de instalar la fábrica y editar la config. Si el tag precede al commit de instalación, las ramas de cada pasada no tienen `factory/`, `config.json`, `checks.sh` ni `backlog.md`. El archivo 11 no dice dónde se commitean.
* **Rationale & Recommendation:** fijar el tag después del commit de instalación, o decir qué lleva la config a cada rama de pasada.

#### Nit 8. Etiqueta y redacción del archivo 11 - Severity: Nit
* **Id:** `st-2-6`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** líneas 115, 353, 356
* **Discrepancy Description:** "(Create/Modify)" cubre cinco elementos distintos; la 115 dice "con `init --write`" y la 356 "`install` más `init --write`".
* **Rationale & Recommendation:** separar (Create para `backlog.md`, Modify para `config.json` y `checks.sh`) y usar una sola redacción.

#### Nit 9. Justificaciones y lista mal etiquetada en archivo 2 y sección 2 - Severity: Nit
* **Id:** `st-2-8`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** líneas 154-156, 266, 270
* **Discrepancy Description:** la 266 explica por qué (`threading.Thread`) en vez de especificar; la 270 repite la 160; la 154 anuncia "cuatro consecuencias" pero la segunda viñeta es una solución.
* **Rationale & Recommendation:** dejar "no devuelve nada", quitar la repetición y reetiquetar la lista.

#### Nit 10. Mezcla de issues y doble creación repetidas tres veces - Severity: Nit
* **Id:** `st-2-10`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** líneas 62, 176, 179, 361
* **Rationale & Recommendation:** dejar el texto completo en 176/179 y que el archivo 12 remita a él.

#### Nit 11. Umbrales copiados en archivo 9 y verificación sin resolver - Severity: Nit
* **Id:** `st-2-11`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** líneas 346, 365-366, 370, 174
* **Discrepancy Description:** el archivo 9 copia los umbrales A/B/C y la regla de salida de G3 (35-40) y pueden divergir. La 365 deja `grep safety tests/test_installer.py` al implementador (el revisor `cd` ya lo comprobó: `test_installer.py:464-476` solo mira `spawn_timeout_sec`, así que las claves nuevas no lo rompen). La 366 dice "el CI del repo" sin nombrar comando. La 370 repite la Fase 0 con texto distinto (174 omite `FACTORY_BENCH=1` y `--harness claude`).
* **Rationale & Recommendation:** decir "copia literal de G3", escribir el resultado esperado del grep, nombrar el CI y usar el mismo comando en 174 y 370.

## Notas del sintetizador

* Las afirmaciones verificadas como correctas por los revisores incluyen: `job.py` 31, 42, 272, 287, 316-325, 411-419, 1223-1230, 1265, 1795, 1808, 1904, 2335, 2346, 2363; `run.py` 31, 126-129, 184, 195; `safety.parse_at` en `safety.py:111`; `config.json` 316-358; `SKILL.md:45`; secciones de README "Topes de gasto" y "Jobs atascados".
* Severidad: `cd-2-1` se mantiene como Blocker porque el test que el plan exige no puede pasar y la afirmación sobre el código es falsa; `ir-2-1` y `cd-2-3` se fusionaron en Major 1 (mismo defecto, mismas líneas).
* `st-2-1` se conserva como Major por las contradicciones ya existentes entre copias, no por la duplicación en sí.
