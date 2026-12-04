# Goldfish Annotated Review Report (Etapa 9)

Status: resolved (auto accept). Aplicados 17 PROPOSE FIX (2 Blocker, 9 Major y 6 Nit); 6 Nit declinados; 0 CONTEST; 0 ESCALATE; 0 pendientes.

**Target:** `docs/designs/piloto-real.md` (`DetailedRange` 246..356). Fuente: `implementation_readiness_report.md`, ronda 1.

Resumen: 2 Blocker y 9 Major, todos PROPOSE FIX (verificados contra el código). 12 Nit: 6 PROPOSE FIX y 6 DECLINE. Ningún CONTEST ni ESCALATE. Dos fixes toman una decisión de diseño que antes no existía y quedan a tu aprobación: B2 (qué hace `tick-all` cuando falta slot) y M3 (cuándo se reinicia `quota_hits`).

Hechos verificados en el código antes de clasificar: la etapa `review` devuelve un spawn por revisor faltante en una sola llamada (`factory/bin/job.py:1480-1488`) y `run.py` los lanza en hilos; `safety.parse_at` existe (`safety.py:111`); `NoSlot` es subclase de `Refused` (`job.py:42`); `spend_report` suma todo `usd` numérico de `costs.jsonl` (`job.py:1168-1190`); la lista blanca de opciones está en `job.py:2335`.

## Findings

### [B1] `quota-hit` pierde intentos con spawns en paralelo - Blocker
*   **Affected Scope:** archivos 2 y 3 (líneas 263–264, 272); test en 290–300.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Verificado. Con varios revisores en vuelo, el primer `quota-hit` estaciona el job y los siguientes encuentran un job ya estacionado. Si se rechazan, su intento no se devuelve y el job cae en «no produjo contrato válido».
*   ***Proposed Edit:*** en `cmd_quota_hit`: si el job ya está en `needs-human` con `parked_kind` `quota` o `blocked` y `key` está en `job["spawns"]`, solo resta el intento de esa `key`; no re-estaciona ni suma a `quota_hits`. Se rechaza (`Refused`, salida 1) cualquier otro estado. `launch()` imprime el error de `quota-hit` si sale con código distinto de cero y no lo reintenta. Agregar un test con dos spawns de revisor en la misma etapa `review`.

### [B2] Orden y errores de `cmd_tick_all` sin especificar - Blocker
*   **Affected Scope:** archivo 3 (línea 275).
*   ***AI Suggestion:*** PROPOSE FIX (**necesita tu aprobación: fija qué pasa sin slot**)
*   ***Justification:*** Verificado. Un `needs-human` no ocupa slot, así que el bucle `while free_slot() is not None` (`job.py:1684`) arrancaría un job en cola antes de reanudar el de cuota. `alloc_slot` lanza `NoSlot`, que abortaría todo `tick-all` sin captura.
*   ***Proposed Edit:*** orden en `cmd_tick_all`: (1) al entrar, reanudar los jobs en `quota` cuya `quota_reset_at` (leída con `safety.parse_at`) ya pasó; cada reanudación va en `try/except Refused`, y si falla (por ejemplo `NoSlot`) el job queda estacionado hasta el siguiente tick; (2) el bucle de creación de jobs nuevos solo corre si no queda ningún job en `quota`; (3) `quota_wait` es `true` mientras exista un job en `quota`, aunque su hora haya pasado y aún no tenga slot; (4) `waits_for_human()` devuelve `False` para `parked_kind=="quota"` como **primera** comprobación de la función, antes del chequeo de etapa.

### [M1] El spawn de cuota suma USD estimado y salta `quota_max_hits` - Major
*   **Affected Scope:** archivos 2, 3, 5; `per_job_usd: 2` en la sección 1.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Verificado. Un spawn sin `total_cost_usd` se registra con 1,0 USD estimado; con `per_job_usd: 2`, dos golpes disparan `budget_check` antes del tercero.
*   ***Proposed Edit:*** cuando `launch()` detecta cuota, escribe la línea de `costs.jsonl` con `usd: 0.0`, `measured: false`, `estimated: false` y no llama a `append_spend` con costo estimado. Se elimina la marca `"quota": true`, que nadie lee. Test: dos golpes con `per_job_usd: 2` no producen `parked_kind="budget"`.

### [M2] «Spawn en vuelo» sin definir - Major
*   **Affected Scope:** archivo 3 (línea 272), test en 294.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** No existe un marcador de spawn en vuelo en `job.json`; la condición de rechazo no es verificable.
*   ***Proposed Edit:*** predicado exacto de aceptación: `stage` en `{intake, spec, build, review, approve}`, `parked_kind` sin establecer (o `quota`/`blocked` según B1) y `key` presente en `job["spawns"]`. `merging` y `gate` no lanzan agentes: se rechazan. El test usa la misma redacción.

### [M3] Sin regla de reinicio de `quota_hits` - Major
*   **Affected Scope:** archivos 3 y 5.
*   ***AI Suggestion:*** PROPOSE FIX (**necesita tu aprobación: decide cuándo se reinicia**)
*   ***Justification:*** Válido. Sin regla, un job que cruce tres ventanas legítimas termina `blocked`, y tras `feedback` el contador sigue en el tope.
*   ***Proposed Edit:*** `quota_hits` se reinicia a 0 en `cmd_feedback` y en `cmd_resume` manual, y solo ahí. La reanudación automática de `tick-all` no lo reinicia: tres golpes sin intervención humana pasan el job a una persona, que lo reanuda con `resume`. Valor por defecto `job.get("quota_hits", 0)` para jobs existentes. Test de la regla.

### [M4] `_resume_parked` y `cmd_resume` ambiguos - Major
*   **Affected Scope:** archivo 3 (líneas 273–274).
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** `_resume_after_budget` mezcla el chequeo de gasto con la reanudación; el plan no dice qué conserva y qué delega.
*   ***Proposed Edit:*** `_resume_after_budget` conserva su chequeo de `spend_report` y luego llama a `_resume_parked(job, dest, note)`, que hace `alloc_slot`, limpia `parked_reason`, `parked_kind` y `quota_reset_at`, hace `transition` y retira la etiqueta `needs_human`. `cmd_resume` para `quota` omite el chequeo de gasto y, si la hora de reinicio no pasó, imprime el aviso y continúa. `_require_park` conserva el texto «solo aplica a jobs estacionados por presupuesto» cuando `kinds == ("budget",)`, y nombra los kinds aceptados cuando hay más de uno. Separar en el texto la regla, los dos sitios de llamada y la exclusión de `raise-budget`. Test con aserción propia para `quota`.

### [M5] Detalles de detección en `launch()` sin fijar - Major
*   **Affected Scope:** archivo 2 (líneas 263–264).
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Verificado: `launch()` es objetivo de un `threading.Thread` (`run.py:184`), así que su valor de retorno no se lee.
*   ***Proposed Edit:*** `launch()` no devuelve nada; su único efecto es llamar a `quota-hit`. Detección: `re.search(patrón, out + "\n" + err, re.IGNORECASE)` por cada patrón, solo si el exit no es 0 o `is_error`. Un regex inválido se ignora y su aviso se imprime una vez, usando un conjunto a nivel de módulo protegido por `_WRITE`. El subproceso usa `sys.executable`, la ruta de `job.py` y `cwd=root`, igual que `tick_all`.

### [M6] Parseo de `--output` y registro del comando en el lugar equivocado - Major
*   **Affected Scope:** archivo 3 (línea 277).
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Verificado: la lista blanca está en `job.py:2335`, fuera del rango citado.
*   ***Proposed Edit:*** nombrar las ediciones: agregar `--output` a la tupla de opciones (`job.py:2335`), `quota-hit` a la tupla de comandos que exigen posicional y a `COMMANDS`, y una línea en `USAGE`. `quota-hit` sale con código 1 si falta `--output`.

### [M7] Infraestructura de tests omitida - Major
*   **Affected Scope:** archivo 5 (líneas 286–301).
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** `FAKE_AGENT` no tiene modo de cuota, `make_config` elimina `safety` y deja el `runner` de claude real, y `RunLaunchTests.launch` no tiene repo de factory.
*   ***Proposed Edit:*** listar: un `FAKE_MODE` de cuota en `FAKE_AGENT` que sale distinto de cero e imprime el texto de límite; `cfg_over={"safety": {...}}` en cada test, como `BudgetTests.make`; `cfg_over["runner"]` apuntando al agente falso en el test de `run.py --once`; una clase nueva basada en `Factory`, después de `BudgetTests`, para los tests con job real; y `quota_reset_hours: 0` o `edit_job` para fijar `quota_reset_at` en el test de la hora pasada.

### [M8] Huecos de cobertura en los tests - Major
*   **Affected Scope:** archivo 5 y líneas 278, 306, 347.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Faltan los tests del propósito del tope y de la reanudación con `--once`.
*   ***Proposed Edit:*** agregar: golpe, reanudación automática y nuevo golpe hasta el tercero (`blocked`); reanudación en la siguiente ejecución tras `--once`; y un test que compruebe que `job why` y `job status --stuck` muestran `NEXT_ACTION["quota"]`. Reescribir la línea 278 como «según `job.py:1904`, leen `parked_kind` y `NEXT_ACTION`; el test del archivo 5 lo comprueba».

### [M9] Archivo 8 marcado «Create» siendo un archivo existente - Major
*   **Affected Scope:** líneas 317–320.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Verificado: `docs/designs/piloto-real.md` ya existe y está versionado.
*   ***Proposed Edit:*** cambiar a `(Modify)` y nombrar el único cambio: la línea `Status` de `Proposed` a `Approved`.

## Nits

| Id | Hallazgo | Categoría | Nota |
|---|---|---|---|
| N1 | Rutas de archivos 9–12 | PROPOSE FIX | Nombrar `docs/piloto/README.md` y `docs/piloto/<issue>/fila.md`; para el 11, listar lo que produce `install`. |
| N2 | `safety.get(CFG)` puede ser `None` | PROPOSE FIX | Usar `(safety.get(CFG) or safety.DEFAULTS)`, como `stuck_minutes()`. |
| N3 | `park_human` publica comentario y etiqueta en cada golpe | DECLINE | Se acepta: en modo `local` no hay GitHub y en `github` el ruido es tolerable. |
| N4 | Deriva de números de línea en README y tests | PROPOSE FIX | Anclar por nombre de sección («topes de gasto», «Jobs atascados») y listar el párrafo `done` del README. |
| N5 | Verificación del instalador y baseline del selftest | PROPOSE FIX | Nombrar `factory/bin/selftest` con salida esperada `OK` y comprobar con `grep safety tests/test_installer.py` que la fusión no se ve afectada. |
| N6 | Archivos sin seguimiento en el worktree | DECLINE | `design_draft.md` y `concepts_brief_piloto.md` no entran en el commit; se confirma al commitear. |
| N7 | `_resume_after_budget` sin descripción | DECLINE | Resuelto por M4. |
| N8 | Línea 273 demasiado cargada | DECLINE | Resuelto por M4. |
| N9 | Texto repetido o vago en archivos 1–2 | PROPOSE FIX | Citar la regla de relleno de `DEFAULTS` y quitar el «Motivo» duplicado del archivo 2. |
| N10 | «Sin patrones, no cambia» repetido | DECLINE | Se acepta como referencia cruzada útil. |
| N11 | Relleno en Verificación | PROPOSE FIX | Quitar la línea de Compilation y cambiar «(no se prevé)» por «se regenera si el diff toca `agents/`». |
| N12 | `NEXT_ACTION["quota"]` y `.format(id=...)` | DECLINE | El texto propuesto lleva `{id}`; se formatea bien. |
