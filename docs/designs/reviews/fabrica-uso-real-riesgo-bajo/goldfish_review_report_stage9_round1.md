# Goldfish Annotated Review Report (Etapa 9)

**Target:** `docs/designs/fabrica-uso-real-riesgo-bajo.md`, DetailedRange (líneas 335..416)
**Fuente:** `implementation_readiness_report.md` (IR-01 a IR-22). El informe de la Etapa 7 se conserva en `goldfish_review_report_stage7.md`.
**Status:** resolved (auto accept; IR-07 aplicado como «bloqueado hasta recrear el clon»)

Resumen: 20 PROPOSE FIX (2 Blocker, 11 Major, 7 Nit), 1 ESCALATE (IR-07), 1 PROPOSE FIX parcial con CONTEST (IR-22). Verificado en código: `compute_route` usa `floors.get(s, "low")`, así que un piso `"low"` es válido (IR-01); el estacionamiento por política usa `kind="approval"` (`job.py:1515`).

## ESCALATE

### [Issue 7] IR-07 - Major
*   **Affected Scope:** ítems 9 y 10 (líneas 386-394)
*   **Description:** La config y la prueba oculta de ProyectoIS no se pueden construir: faltan rutas, valores y el clon `~/piloto/ProyectoIS` no existe.
*   ***AI Suggestion:*** ESCALATE
*   ***Justification:*** Depende de una decisión tuya: recrear el clon (y con qué rutas `app/...`) o dejar los ítems 9 y 10 como «bloqueados hasta recrear el clon». No puedo inventar los módulos de ProyectoIS.
*   ***Proposed Edit (si eliges bloquear):*** marcar 9 y 10 «Bloqueado: requiere recrear el clon», decir «sin cambio» para `commands.holdout` (el valor por defecto de `config.json:57` ya sirve) y agregar el valor completo de la superficie `ratelimit`: `reviewers: ["code","security"]`, `surface_risk_floor.ratelimit = "high"` y que `egm_full.surfaces` no cambia.

## Blockers

### [Issue 1] IR-01 - Blocker
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Correcto: el implementador falso escribe `src/api/<n>.py` y, con la regla nueva, quedaría «sin clasificar».
*   ***Proposed Edit:*** pasar `bench/run.py` (`bench_config`) a la lista obligatoria; listar la edición de `make_config`, `AutonomyTests.factory` y `bench_config` agregando `surface_risk_floor` con `"low"` para `backend` y `ui` (válido, ver arriba); decir que la superficie `tests` cuenta como clasificada por la ruta fija `tests/`; agregar una prueba de que un job con un archivo sin clasificar se estaciona, también en `autonomous`; reescribir la afirmación de las 93 pruebas como «`selftest` sin regresiones tras actualizar las configs de prueba».

### [Issue 2] IR-02 - Blocker
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Correcto: el `review` corre en cada tick y solo arma spawns si faltan revisores.
*   ***Proposed Edit:*** fijar en el plan: (a) `diff_text`, el chequeo de tope y `unclassified_files` se calculan al inicio de `st == "review"`, antes de `if missing`, y se recalculan en `approve`; (b) separar `diff_text(job)` (diff crudo más tope) de `wrap_diff(d, did, base)` (nonce nuevo en cada `make_spawn`); (c) líneas = `d.count("\n")`, bytes = `len(d.encode("utf-8"))`, se estaciona con `>`; (d) el diff es commit contra commit; (e) el estacionamiento registra `parked_from = "review"`; (f) usar `run(...).stdout` porque `git()` recorta la salida; (g) `import secrets`. La frase «mismo texto» pasa a «mismo diff, envoltorio con nonce propio por spawn».

## Major

### [Issue 3] IR-03 - PROPOSE FIX
*   **Edit:** extraer `planned_paths(root, chosen)` de los bucles de `_install` y usar `git check-ignore --stdin` (imprime las rutas ignoradas); decir que cubre los archivos copiados y los enlaces simbólicos de skills, y no los MERGED (`.gitignore`, `.graphifyignore`, `settings.json`, que el instalador edita); que corre antes del `try` y también con `--dry-run`; que sale con error de aviso, sin mensaje de rollback; comportamiento en destino sin git: omite la comprobación con aviso; agregar `force` a `install()`/`_install()` y aclarar que `install --force` es otra bandera que `uninstall --force`.

### [Issue 4] IR-04 - PROPOSE FIX
*   **Edit:** describir la comprobación de `doctor` como bloque nuevo tras `~2222` que lee `.factory-backup/manifest.json` (campo `owned`) y tiene polaridad contraria a la existente (`2217-2220` exige que `factory/jobs/x` esté ignorado); usar `git ls-files --error-unmatch` para «ya rastreado», no `--no-index`; corregir el mismo texto en el Cambio 3; citar `cli.py:181-182` donde se dice que `copy` omite un `factory/config.json` existente.

### [Issue 5] IR-05 - PROPOSE FIX
*   **Edit:** el motivo del estacionamiento (`job.py:1514-1515`, `kind="approval"`) agrega «archivos sin clasificar: <primeros 10>»; el conteo lo hace `cmd_summary` (jobs con `job["unclassified"]` no vacío y `parked_kind == "approval"`) y `doctor` no lo informa; agregar su prueba; declarar el riesgo aceptado: los jobs en vuelo no tienen `job["unclassified"]` y esquivan la regla hasta rehacerse.

### [Issue 6] IR-06 - PROPOSE FIX
*   **Edit:** parametrizar `_require_budget_park(job, kind="budget")` y que la rama de `diff_size` en `cmd_resume` reutilice `_resume_after_budget`; usar una comprobación de tamaño que no lance (`NeedsHuman`) sino que `cmd_resume` convierta en `Refused` con el tamaño actual, sin guardar nada; fijar los textos de `Refused` de `cmd_approve` y de `NEXT_ACTION["diff_size"]`; quitar «y `job why`» porque lee `NEXT_ACTION`; decir que `raise-budget` sigue rechazando un job `diff_size`; actualizar `test_raise_and_resume_refuse_jobs_not_parked_by_budget` (`test_factory.py:779-785`).

### [Issue 8] IR-08 - PROPOSE FIX
*   **Edit:** los dos casos de `bench/guard_cases.json` llevan `expect_exit: 0` (por `["git","diff","*"]`, `arg_issue` no trata `origin/main...HEAD` como ruta), nombres explícitos y `cwd` (`{WT}` para `reviewer-code`, `{REPO}` para `approver`); si el guard lo niega, se registra como `known_bypass`; mencionarlos en el Cambio 1.

### [Issue 9] IR-09 - PROPOSE FIX
*   **Edit:** constante `SENSITIVE_WORDS`; tokenizar cada segmento de ruta con `re.split(r"[^a-z0-9]+", path.lower())`; fuente de archivos `git ls-files` como `covered` (`2223`); ejemplos (`generate` no coincide con `rate`, `.env` coincide con `env`); «no está bajo ninguna superficie con piso `high` o `medium`» en términos de `surface_risk_floor`; texto del aviso.

### [Issue 10] IR-10 - PROPOSE FIX
*   **Edit:** `merge_base(job, ref=None)` reemplaza las copias en `diff_id` (477-478), `changed_files` (1054-1059) y `revert_paths` (1041-1042), con el mismo respaldo `job.get("base_ref") or base_ref()`, y la prueba (f) lo cubre; `unclassified_files(job)` filtra `changed_files(job)` con `path_under` (181) para `tests/` y `docs/`; usar `--no-renames` para que un renombrado cuente ambas rutas.

### [Issue 11] IR-11 - PROPOSE FIX
*   **Edit:** agregar las pruebas faltantes (listado de `write_review_md`, conteo, rama de manifiesto ausente, `autonomous` con archivos sin clasificar, renombrado y borrado, `raise-budget` rechaza `diff_size`, clave `review` ausente, instalador con archivo rastreado e ignorado, destino sin git y `--dry-run`); describir el fixture de (d2): correr el `install` real en un repo temporal, agregar la regla de ignorado y `git rm --cached`; marcar cada prueba con el modo.

### [Issue 12] IR-12 - PROPOSE FIX
*   **Edit:** la medida de proceso se corre dos veces: antes (línea base en `c71ecf7`) y después de mergear el núcleo (los mismos 2 jobs); la meta ≤ 1 denegación se verifica en la segunda; actualizar el orden y el E2E.

### [Issue 13] IR-13 - PROPOSE FIX
*   **Edit:** la línea 404 remite a la definición del Cambio 6 («el texto señala que el valor vacío o inválido de `TRUSTED_PROXY_COUNT` rompe las peticiones»).

### [Issue 14] IR-14 - PROPOSE FIX
*   **Edit:** dividir el ítem 1 en un sub-punto por función (con ubicación, no justificación); unificar la notación `~470`/`~477`/`477`; quitar el texto repetido del plan técnico.

## Nit

*   **IR-15 PROPOSE FIX:** marcar el ítem 12 «diferido»: nombre real `NN-nombre.md` (`parse_task`), claves de juez actuales (`estado_final`, `parked_kind`, `solo_cambia`, `sin_cambios`), y que conteo de detección exige parser, juez y `self_test` nuevos.
*   **IR-16 PROPOSE FIX:** prueba (e): repo `local` con `origin` apuntando a un bare vacío; el fallo previo es `RuntimeError` de `git fetch origin main` con `check=True`; una aserción por línea y renumerar «(d2)».
*   **IR-17 PROPOSE FIX:** fijar marcador y cabecera: `<<<DIFF-<nonce>` / `DIFF-<nonce>>>>` y `diff_id: …, base: …`.
*   **IR-18 PROPOSE FIX:** `CFG.get("review", {}).get("diff_max_lines", 400)` y lo mismo para bytes, definido una vez.
*   **IR-19 PROPOSE FIX:** `write_review_md` abarca `438-470` (la llamada a `human_required` está en `460`); unificar `~2217` con `2217-2220`.
*   **IR-20 PROPOSE FIX (parcial):** agregar a Riesgos que en arneses con `{prompt}` en argv (`opencode`, `codex`, `antigravity`, `pi`) el diff va por línea de comandos y 40 000 bytes supera el límite de Windows (~32 767); se mantiene 40 000 (el arnés por defecto usa `claude -p`) y queda como pregunta abierta si hay que bajarlo.
*   **IR-21 PROPOSE FIX:** etiquetar cada prueba con su PR (e → Cambio 4; d2 → Cambio 3; a–d, f → núcleo; ítem 9 → Cambios 5 y 2).
*   **IR-22 PROPOSE FIX parcial / CONTEST parcial:** acepto decir «conteo actual de `selftest`, sin regresiones, más los nuevos», citar el helper `test_installer.py:24`, y que los umbrales viven solo en el Cambio 6; contesto mover `selftest` fuera de «Static Analysis & Linting»: la plantilla EGM de Verification Plan lo pide como verificación y no hay otro linter.
