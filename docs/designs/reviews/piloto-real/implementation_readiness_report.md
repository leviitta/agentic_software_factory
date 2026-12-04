# Informe de revisión Goldfish: Implementation Readiness (ronda 1)

**Objetivo:** `docs/designs/piloto-real.md` (líneas 246..356, "Detailed Implementation Plan" hasta el final). El Technical Plan (64..201) se usó como contexto.

**Veredicto:** no listo para implementar tal como está. 2 Blockers, 9 Majors, 12 Nits. La estructura por fases y la lista de archivos son buenas, y casi todas las citas de código (`make_spawn` 1223-1230, `_require_budget_park` 1795, `NEXT_ACTION` 1904, `waits_for_human` 316, `launch` 92-137, bloque `safety` 316 de config.json, etc.) se verificaron correctas. Los problemas son huecos donde el implementador tendría que decidir, más una interacción con el presupuesto.

Decisiones del autor respetadas (no se reabren): dos pasadas por issue, dos copias por issue, tope `quota_hits` con auto-reanudación en tick-all, sin regex en el PR, diseño en español.

## Estado de los revisores

| Revisor | Estado | Hallazgos |
| --- | --- | --- |
| `egm-implementation-readiness` (prefijo `ir`) | completed | 2 Blockers, 5 Majors, 8 Nits |
| `egm-codebase-details` (prefijo `cd`) | completed | 0 Blockers, 8 Majors, 7 Nits |
| `egm-style` (prefijo `st`) | completed | 0 Blockers, 3 Majors, 7 Nits |

Ningún revisor falló ni quedó "not run". Los hallazgos duplicados se fusionaron; el id principal es el del primer revisor que lo reportó y los demás ids van en "También reportado por".

Conteo tras deduplicar: **Blocker 2, Major 9, Nit 12**.

## Hallazgos priorizados (Blockers -> Major -> Nits)

### Blocker

#### Blocker 1. `quota-hit` pierde intentos cuando una etapa lanza varios spawns en paralelo - Severity: Blocker
* **Id:** `ir-1-1` (también: `cd-1-2`)
* **Reviewer Lens:** `egm-implementation-readiness`, `egm-codebase-details`
* **Affected Scope:** líneas 263-264, 272 (y lista de tests 290-300)
* **Discrepancy Description:** la etapa `review` emite un spawn por revisor (job.py:1486) y `run.py` los lanza en hilos concurrentes. Cada hilo llama a `quota-hit` para el mismo job. La primera llamada estaciona el job; la segunda encuentra un job ya estacionado y, según el plan, lanza `Refused`. Su `spawns[key]` queda incrementado y nunca se devuelve el intento, así que el job deriva hacia "no produjo contrato válido", justo el fallo que el plan quiere evitar. El plan tampoco dice qué hace `launch()` si `quota-hit` sale con código distinto de cero. Ningún test cubre dos spawns simultáneos.
* **Rationale & Recommendation:** definir `quota-hit` sobre un job ya en `parked_kind="quota"` (con `parked_from` en una etapa con spawns): solo decrementa `spawns[key]`, no re-estaciona ni incrementa `quota_hits`. Rechazar solo los demás estados. Indicar qué hace `launch()` ante un código de salida no cero. Añadir un test con dos spawns de revisor en la misma etapa `review`.

#### Blocker 2. Orden y manejo de errores de `cmd_tick_all` sin especificar - Severity: Blocker
* **Id:** `ir-1-2` (también: `cd-1-4`, `cd-1-5`)
* **Reviewer Lens:** `egm-implementation-readiness`, `egm-codebase-details`
* **Affected Scope:** línea 275 (y 153); código en job.py:1678-1719, `waits_for_human` 316-325
* **Discrepancy Description:** el plan enumera tres comportamientos (reanudar jobs cuya hora pasó, no crear jobs nuevos mientras uno espera, añadir `quota_wait` al JSON) pero no dice dónde van en `cmd_tick_all`.
  * Un job `needs-human` no ocupa slot. Con `concurrency: 1`, el bucle `while free_slot() is not None` (job.py:1684) arrancaría un job en cola. El reanudado debe ejecutarse antes de ese bucle y la guardia "no crear mientras haya un job de cuota" debe ir dentro o alrededor de su condición. El `continue` de needs-human en 1701 hace que reanudar ahí sea tarde.
  * `alloc_slot` lanza `NoSlot` (subclase de `Refused`, job.py:42). Sin `try/except`, aborta todo `tick-all`. El plan dice "si no hay slot, lo deja" pero no exige el manejo.
  * `waits_for_human`: su primera comprobación (`stage in ("needs-human","needs-info")`) devuelve True para un job de cuota. Un `False` para `quota` colocado después es código muerto; debe ir al principio de la función.
  * No se dice cómo se parsea `quota_reset_at`; ya existe `safety.parse_at`.
* **Rationale & Recommendation:** escribir en los pasos: (1) reanudación antes del bucle de creación, (2) guardia de creación, (3) `try/except Refused/NoSlot` que deja el job estacionado para el siguiente tick, (4) `if job.get("parked_kind") == "quota": return False` al inicio de `waits_for_human`, (5) usar `safety.parse_at`. El test del job en cola (línea 298) necesita el mismo orden. Aclarar que `quota_wait` es true mientras exista un job de cuota, incluso si su hora ya pasó pero no tuvo slot (afecta a `done`).

### Major

#### Major 1. El spawn de cuota cuenta USD estimado y puede disparar el tope por job antes de `quota_max_hits` - Severity: Major
* **Id:** `cd-1-1` (parte de `ir` Major 3)
* **Reviewer Lens:** `egm-codebase-details`, `egm-implementation-readiness`
* **Affected Scope:** líneas 263-264, 272 (y `per_job_usd: 2` en línea 126); run.py:118-134, job.py:1185
* **Discrepancy Description:** `launch()` registra todo spawn sin `total_cost_usd` parseable como `unmeasured_usd_per_spawn` (1.0, `estimated: true`) en `costs.jsonl` y `spend.jsonl`. `spend_report` suma todo `usd` numérico. El plan solo añade `"quota": true` "para que no cuente como fallo en los resúmenes", pero nada lee esa marca: `cmd_summary` (job.py:1993-2020) no cuenta fallos. Con `per_job_usd: 2`, dos golpes suman ~2 USD y `budget_check` estaciona el job como `budget` antes del tercer golpe, saltándose `quota_max_hits` y el kind `quota`.
* **Rationale & Recommendation:** fijar los valores de `usd`/`estimated` de una línea de cuota (por ejemplo `usd: 0.0`, `estimated: false`) o no llamar a `append_spend`. Quitar o justificar la marca `"quota": true` indicando quién la consume. Añadir un test: dos golpes con `per_job_usd: 2` no producen `parked_kind="budget"`. Indicar si `quota-hit` se ejecuta antes o después de escribir los ledgers.

#### Major 2. "Spawn en vuelo" no está definido - Severity: Major
* **Id:** `ir-1-3` (también: `cd-1-3`, `st-1-2`)
* **Reviewer Lens:** `egm-implementation-readiness`, `egm-codebase-details`, `egm-style`
* **Affected Scope:** línea 272 y test en 294
* **Discrepancy Description:** no existe un marcador de spawn en vuelo en `job.json`; `spawn_requested_at` nunca se limpia. La condición de rechazo no es verificable y el test (294) usa otra redacción ("otra etapa o con otro `parked_kind`").
* **Rationale & Recommendation:** dar el predicado exacto, por ejemplo `stage in {"intake","spec","build","review","approve"}`, `parked_kind` no establecido y `key in job["spawns"]`. Decir qué pasa si `key` no está en `spawns`. `merging` y `gate` no lanzan spawns de agente: rechazar. Usar la misma redacción en el test.

#### Major 3. Sin regla de reinicio para `quota_hits` - Severity: Major
* **Id:** `ir-1-4`
* **Reviewer Lens:** `egm-implementation-readiness`
* **Affected Scope:** líneas 147, 272, 291
* **Discrepancy Description:** nada limpia el contador en un spawn exitoso, en `feedback` ni en `resume` manual. En un piloto de varios días, un job que cruza tres ventanas de 5 horas legítimas termina `blocked`. Tras un `feedback` sobre un job `blocked` el contador sigue en el tope y el siguiente golpe lo bloquea de inmediato.
* **Rationale & Recommendation:** decidir y documentar: reiniciar en `cmd_feedback` y `cmd_resume`, o contar solo golpes consecutivos y reiniciar cuando un spawn termina bien. Añadir un test de la regla elegida. Indicar el valor por defecto `job.get("quota_hits", 0)` para jobs existentes (`cd-1-11`).

#### Major 4. Extracción de `_resume_parked` y comportamiento de `cmd_resume` ambiguos - Severity: Major
* **Id:** `ir-1-5` (también: `cd-1-10`, `cd-1-11`)
* **Reviewer Lens:** `egm-implementation-readiness`, `egm-codebase-details`
* **Affected Scope:** línea 274 (y 273); job.py:1808, 1825-1848
* **Discrepancy Description:** hoy `_resume_after_budget` mezcla la comprobación de `spend_report`, `alloc_slot`, limpieza de `parked_*`, `transition` y retiro de etiqueta. El plan no dice que `_resume_after_budget` conserva su chequeo y luego delega, ni que `cmd_resume` debe omitir el chequeo de gasto para `quota`, ni qué hace con `now < quota_reset_at` (diseño línea 150: avisar y continuar). `_resume_parked` debe limpiar `quota_reset_at` y el plan debe decir si `quota_hits` se conserva o se reinicia. El mensaje de error "nombra los kinds" no tiene redacción exacta; el test de la línea 784 aserta "solo aplica a jobs estacionados por presupuesto" para `("budget",)`. `raise-budget` debe seguir devolviendo ese texto.
* **Rationale & Recommendation:** especificar los cuatro puntos y la redacción exacta del error, y añadir una aserción propia para el caso `quota` (línea 299).

#### Major 5. Detalles de detección en `launch()` dejados al implementador - Severity: Major
* **Id:** `ir-1-6`
* **Reviewer Lens:** `egm-implementation-readiness`
* **Affected Scope:** líneas 263-264
* **Discrepancy Description:** faltan `re.search` o `re.match`, flags (insensible a mayúsculas para "usage limit"), si se evalúan `out` y `err` por separado o unidos, dónde se guarda el "aviso una vez" por regex mal formada (conjunto a nivel de módulo, seguro entre hilos; `_WRITE` existe), el `cwd=root` y el ejecutable de Python del subproceso (igualar a `tick_all`). Además `launch()` es el objetivo de un `threading.Thread` (run.py:184), así que su valor de retorno "marca de cuota" nunca se lee (`cd-1-9`).
* **Rationale & Recommendation:** fijar cada punto y dejar `launch()` como efecto lateral, sin valor de retorno.

#### Major 6. Parseo de `--output` y registro del comando citados en el lugar equivocado - Severity: Major
* **Id:** `cd-1-6`
* **Reviewer Lens:** `egm-codebase-details`
* **Affected Scope:** línea 277; job.py:2300-2366
* **Discrepancy Description:** el plan cita job.py:2342-2366, pero la lista blanca de opciones está en 2335 (`("--file","--risk","--surfaces","--scope","--check")`), fuera de ese rango. Sin `--output` ahí, `parse_args` lo trata como posicional y `args["output"]` no existe.
* **Rationale & Recommendation:** nombrar las ediciones: añadir `--output` a la tupla de 2335, `quota-hit` a la tupla de "requiere posicional" (2346) y a `COMMANDS` (2363), una línea en USAGE (2300-2317), y que `quota-hit` salga con 1 sin `--output`.

#### Major 7. El plan de tests omite la infraestructura nueva - Severity: Major
* **Id:** `cd-1-7` (también: `ir` Major 4)
* **Reviewer Lens:** `egm-codebase-details`, `egm-implementation-readiness`
* **Affected Scope:** líneas 286-301 (en particular 292, 296-298)
* **Discrepancy Description:**
  * `FAKE_AGENT` (test_factory.py:561) no tiene modo de cuota; hace falta un `FAKE_MODE` que salga distinto de cero e imprima el texto de límite.
  * `make_config` (82-112) elimina `safety`: cada test debe pasar `cfg_over={"safety": {...}}`, como `BudgetTests.make` (692).
  * `make_config` deja `runner` como la plantilla real de claude; el test de `run.py --once` (296) debe sobrescribir `cfg_over["runner"]`, o lanzará `claude` real.
  * `RunLaunchTests.launch` (612) usa un directorio temporal sin repo de factory, así que `job.py quota-hit` fallaría ahí. Los tests con job real van en una clase basada en `Factory`. No se dice en qué clase va cada test ni dónde colocar la nueva (después de `BudgetTests`, o compartir su `make()`).
  * El test de "hora pasada" (297) necesita fijar `quota_reset_at` (`edit_job` o `quota_reset_hours: 0`). "Dos golpes seguidos" (292) necesita un `resume` entre golpes.
* **Rationale & Recommendation:** listar estos cambios con el mismo detalle que el código de producción.

#### Major 8. Huecos de cobertura en la lista de tests - Severity: Major
* **Id:** `cd-1-8` (también: `st-1-3`, `st-1-10` parcial)
* **Reviewer Lens:** `egm-codebase-details`, `egm-style`
* **Affected Scope:** líneas 278, 289-300, 306, 347
* **Discrepancy Description:** (a) ningún test cubre golpe, auto-reanudación y nuevo golpe acumulando `quota_hits` (tercer golpe a `blocked`), que es el propósito del tope. (b) La línea 278 afirma que `job why` y `job status --stuck` ya leen `parked_kind` y `NEXT_ACTION` y a la vez pide "verificar"; ningún test lo comprueba, pese a que la línea 347 exige un test por rama nueva. (c) El test de la línea 296 cubre el estacionado con `--once` pero no la reanudación en la siguiente ejecución (línea 306).
* **Rationale & Recommendation:** añadir esos tres tests y reescribir la línea 278 como "según job.py:1904 leen ...; el test del archivo 5 lo comprueba".

#### Major 9. Archivo 8 etiquetado "Create" para un archivo que ya existe - Severity: Major
* **Id:** `st-1-1` (también: nit de `ir`)
* **Reviewer Lens:** `egm-style`, `egm-implementation-readiness`
* **Affected Scope:** líneas 317-320
* **Discrepancy Description:** `docs/designs/piloto-real.md` está versionado y modificado. Quien siga el plan al pie de la letra intentaría crear un archivo existente. Cambia solo la línea de estado `Proposed` a `Approved`.
* **Rationale & Recommendation:** cambiar a "Modify" y nombrar el único cambio, o eliminar el ítem.

### Nit

#### Nit 1. Archivos 9-12: rutas no relativas al repositorio - Severity: Nit
* **Id:** `ir-1-7` (también: `cd-1-12`)
* **Reviewer Lens:** `egm-implementation-readiness`, `egm-codebase-details`
* **Affected Scope:** líneas 322-340
* **Discrepancy Description:** los archivos 11 y 12 viven en otro repo y rama; el 10 es un glob de directorio (`docs/piloto/<issue>/`).
* **Rationale & Recommendation:** nombrar rutas fijas (`docs/piloto/README.md`, `docs/piloto/<issue>/fila.md`) o justificar el glob como salida generada. Para el 11, listar las rutas que produce `install` o apuntar a su manifiesto.

#### Nit 2. `safety.get(CFG)` puede ser `None` - Severity: Nit
* **Id:** `ir-1-8`
* **Reviewer Lens:** `egm-implementation-readiness`
* **Affected Scope:** línea 272; job.py:288
* **Discrepancy Description:** sin bloque `safety`, `quota-hit` manual sobre una config antigua se rompe.
* **Rationale & Recommendation:** usar `(safety.get(CFG) or safety.DEFAULTS)` como `stuck_minutes()`.

#### Nit 3. `park_human` publica comentario y etiqueta en GitHub en cada golpe - Severity: Nit
* **Id:** `ir-1-9`
* **Reviewer Lens:** `egm-implementation-readiness`
* **Affected Scope:** línea 272; job.py:1274-1276
* **Discrepancy Description:** para una espera por reloj, el comentario "Responde con /factory feedback..." y la etiqueta `needs_human` son ruido engañoso.
* **Rationale & Recommendation:** decir si se acepta o se suprime para `kind="quota"`.

#### Nit 4. Deriva de números de línea en README y tests - Severity: Nit
* **Id:** `cd-1-13` (también: `cd-1-15`, `ir-1-10`, `st-1-7`)
* **Reviewer Lens:** `egm-codebase-details`, `egm-implementation-readiness`, `egm-style`
* **Affected Scope:** líneas 273, 289, 306
* **Discrepancy Description:** README 155-157/199-201 está en ~153-158/197-199; `test_factory.py:746` es `test_raise_budget_...` (las pruebas de presupuesto empiezan ~679); las citas `job.py:1835`/`1848` derivarán. El párrafo `done` del README (202-204) también necesita una línea ("un job de cuota no espera a una persona") y no está listado. El README debe decir que los estacionados por cuota nunca suben los topes USD.
* **Rationale & Recommendation:** anclar por nombre de sección ("topes de gasto", "Jobs atascados") y listar el párrafo `done`.

#### Nit 5. Verificación del instalador y baseline del selftest sin comando - Severity: Nit
* **Id:** `cd-1-14` (también: `ir-1-11`)
* **Reviewer Lens:** `egm-codebase-details`, `egm-implementation-readiness`
* **Affected Scope:** líneas 345, 348-352
* **Discrepancy Description:** las claves nuevas de `config.json` podrían afectar un test de fusión del instalador; "selftest igual que antes" no nombra el comando base ni la salida esperada.
* **Rationale & Recommendation:** verificar con `grep safety tests/test_installer.py` o decir que la fusión está cubierta; añadir una frase con el comando y la salida esperada.

#### Nit 6. Archivos sin seguimiento en la frontera del commit - Severity: Nit
* **Id:** `ir-1-12`
* **Reviewer Lens:** `egm-implementation-readiness`
* **Affected Scope:** líneas 248-340
* **Discrepancy Description:** `design_draft.md` y `concepts_brief_piloto.md` existen sin seguimiento en el worktree.
* **Rationale & Recommendation:** confirmar que no forman parte de la lista permitida del commit.

#### Nit 7. `_resume_after_budget` y `_resume_parked` sin descripción - Severity: Nit
* **Id:** `st-1-8`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** línea 274
* **Discrepancy Description:** "como `_resume_after_budget`" nombra una función que no aparece en otro lugar del documento.
* **Rationale & Recommendation:** añadir una cláusula descriptiva o cita (ver Major 4).

#### Nit 8. Línea 273 demasiado cargada - Severity: Nit
* **Id:** `st-1-7`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** línea 273
* **Discrepancy Description:** mezcla la regla, los dos usos (`("budget",)` y `("budget","quota")`) y la exclusión de `raise-budget`.
* **Rationale & Recommendation:** separar en regla, dos sitios de llamada y la exclusión.

#### Nit 9. Texto repetido o vago en archivos 1-2 - Severity: Nit
* **Id:** `st-1-4` (también: `st-1-5`, `st-1-6`)
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** líneas 257, 263, 266, 300
* **Discrepancy Description:** "la misma regla de siempre" (257) es vago y su "Motivo" duplica la frase anterior; "devuelve `None` como hoy, o una marca de cuota" (263) no nombra el tipo (ver Major 5); "no debe romper el spawn" aparece también como test en 300; el "Motivo" del archivo 2 (266, "run.py solo orquesta") repite la línea 144.
* **Rationale & Recommendation:** citar la regla de relleno de `DEFAULTS`, dejar cada afirmación en un solo lugar, eliminar el "Motivo" duplicado.

#### Nit 10. "Sin patrones, el comportamiento no cambia" repetido - Severity: Nit
* **Id:** `st-1-9`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** líneas 130, 138, 275, 283-284, 306
* **Rationale & Recommendation:** enunciarlo una vez (criterio de fusión de la 138) y remitir a él.

#### Nit 11. Relleno en Verificación - Severity: Nit
* **Id:** `st-1-10`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** líneas 344-346
* **Discrepancy Description:** "no aplica; Python sin compilación" es relleno; "(no se prevé)" es una cobertura sin decisión asociada.
* **Rationale & Recommendation:** quitar la línea de Compilation o escribir "no aplica"; sustituir "(no se prevé)" por el disparador exacto ("se regenera si el diff toca `agents/`"). Mantener la sección "Lo que no se puede comprobar antes del piloto" (352).

#### Nit 12. Placement del nuevo bloque de tests y `NEXT_ACTION["quota"]` - Severity: Nit
* **Id:** `ir-1-13`
* **Reviewer Lens:** `egm-implementation-readiness`
* **Affected Scope:** líneas 276, 289
* **Discrepancy Description:** confirmar que `NEXT_ACTION["quota"]` sin `{id}` se formatea bien con `.format(id=...)`, y `st-1-1`-style: el `quota_wait`/`NEXT_ACTION` deben coincidir con el test.
* **Rationale & Recommendation:** una frase de confirmación en el plan.

## Notas del sintetizador

* El revisor de estilo encabezó su hallazgo 1 con dos observaciones que resultaron consistentes (rangos 1-7/8-12 y referencias a "archivo 2" y "archivo 9"); solo se conservó la parte válida (etiqueta "Create" errónea).
* Severidades divergentes entre revisores (Blocker 2 y Blocker 1 de `ir` frente a Major en `cd`) se resolvieron al nivel más alto, porque ambos fallos anulan la función a menos que se especifiquen.
