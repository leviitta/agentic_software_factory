# Goldfish Annotated Review Report (Etapa 9, re-auditoría)

**Target:** `docs/designs/fabrica-uso-real-riesgo-bajo.md`, DetailedRange (líneas 338..436)
**Fuente:** `implementation_readiness_report.md` (IR2-01 a IR2-26). Informes previos: `goldfish_review_report_stage7.md`, `goldfish_review_report_stage9_round1.md`.
**Status:** resolved (auto accept: 26 hallazgos IR2 aplicados; IR2-19 con contestación parcial)

Resumen: 25 PROPOSE FIX (12 Major, 13 Nit), 1 PROPOSE FIX parcial con CONTEST (IR2-19). 0 ESCALATE. Verificado en código: `git_root` sale con `sys.exit` antes de `install()` (`cli.py:100-105`); `_resume_after_budget` deja el job estacionado y devuelve exit 0 si hay tope excedido (`job.py:1808-1822`); `known_bypass` significa «`expect_exit` es lo que DEBERÍA pasar» (`bench/guard_cases.json:2`, `test_guard.py:122`).

## Major

### IR2-01 - PROPOSE FIX
*   **Edit:** borrar el caso «destino sin git» (`git_root` sale antes). Regla nueva: si `git check-ignore --stdin` sale con código distinto de 0 o 1 (por ejemplo 128) o falta el binario, avisar y omitir la comprobación; la prueba lo fuerza con un `subprocess.run` simulado. El error del instalador es `sys.exit("ERROR: ...\n<lista de archivos>")`. `planned_paths` excluye el `factory/config.json` existente (que `copy` conserva, `cli.py:181-182`) y pierde el parámetro `root` si no hace falta.

### IR2-02 - PROPOSE FIX
*   **Edit:** `bench_config` fija `cfg["policy"]["surface_risk_floor"]["app"] = "low"` y `["tests"] = "low"`; agregar una aserción sobre el resultado de `bench_config`; quitar la afirmación de que `self_test` verifica el comportamiento.

### IR2-03 - PROPOSE FIX
*   **Edit:** opción (a), la más pequeña: `unclassified_files` ejecuta su propio `git diff --name-only --no-renames <merge_base(job)> HEAD`; `changed_files` y el gate no cambian. Corregir el ítem 1 y la sección de `merge_base` en consecuencia.

### IR2-04 - PROPOSE FIX
*   **Edit:** línea nueva exacta para revisor y aprobador: «El diff completo está en el bloque DIFF de este prompt; no ejecutes git diff». `wrap_diff` devuelve una lista de líneas que se agrega a `lines` dentro del bucle por revisor, con un nonce nuevo por llamada (no por `make_spawn`); `did = diff_id(job)`, `base` = la referencia que usó `merge_base`; git corre con `cwd=job["worktree"]` (el spawn del aprobador sigue en `REPO`). Los topes salen de una función `review_caps()`, no de una constante de módulo (`CFG` es `None` al importar, `job.py:97`).

### IR2-05 - PROPOSE FIX
*   **Edit:** `cmd_summary` imprime tras el bucle `sin clasificar: N job(s) estacionados por archivos sin clasificar`, solo si N > 0; la prueba (c) se divide en aserciones separadas.

### IR2-06 - PROPOSE FIX
*   **Edit:** quitar `.claude/settings.json` de la lista del CUJ 3; la prueba del instalador nombra `factory/config.json` y un `.claude/agents/<x>.md`.

### IR2-07 - PROPOSE FIX
*   **Edit:** `cmd_resume` no llama a `_resume_after_budget` para `diff_size`. Extraer la cola común (`alloc_slot`, limpiar `parked_reason` y `parked_kind`, `transition` a `parked_from`, `gh_label`, `save_job`) como `_unpark(job, dest, note)` para ambos llamadores. Helper sin excepción `diff_stats(d) -> (líneas, bytes, excede)` compartido por `diff_text` y `cmd_resume`. `cmd_resume` ramifica por `parked_kind == "diff_size"` antes de `_require_budget_park`; `_require_budget_park(job, kind)` usa un mensaje según el tipo; dar los textos de `Refused`; `test_raise_and_resume_refuse_jobs_not_parked_by_budget` se actualiza por nombre.

### IR2-08 - PROPOSE FIX
*   **Edit:** marcar el Cambio 5 como bloqueado en el paso (b) del orden y en la verificación de `doctor` sobre la config de ProyectoIS; decir que el PR del núcleo y sus pruebas no dependen de los ítems 9 y 10; etiquetar cada parte del ítem 9 con su Cambio y fijar el piso y los revisores de `auth` y `data` (o decir que ya existen); partir el punto de `cmd_doctor` en `[Cambio 3]` y `[núcleo]`; etiquetas únicas `[PR núcleo]`, `[PR Cambio 3]`, `[PR Cambio 4]` en todos los ítems.

### IR2-09 - PROPOSE FIX
*   **Edit:** alinear el Cambio 1 del Plan Técnico con la división `diff_text` (diff crudo y tope) / `wrap_diff` (bloque con nonce).

### IR2-10 - PROPOSE FIX
*   **Edit:** ampliar el ítem README: tope blando por job, aviso de terminar o rehacer jobs en vuelo tras el Cambio 4, «sin clasificar» también en `autonomous`, `review.diff_max_*`, el estacionamiento `diff_size`, `install --force`, y nombrar qué aviso de `doctor` (nombres sensibles y `.gitignore`).

### IR2-11 - PROPOSE FIX
*   **Edit:** «todas las pruebas pasan, incluidas las nuevas»; decir que `selftest` ejecuta `test_factory.py`; quitar la frase del linter; escribir «no hay paso de build; verificación de sintaxis: `python3 -m compileall ...`».

### IR2-12 - PROPOSE FIX
*   **Edit:** «≤ 1 en total (suma de `reviewer-*` y `approver`)» en el orden y en el E2E.

## Nit

*   **IR2-13 PROPOSE FIX:** `.factory-backup/` está en `GITIGNORE` (`cli.py:24-25`): el manifiesto no se versiona, así que «falta el manifiesto» saltaría en todo clon nuevo; decir que es esperado y avisar solo si `factory/` está rastreado; nombrar `.factory-backup/manifest.json`, que `owned` es un diccionario por `rel` y que `doctor` omite los archivos MERGED.
*   **IR2-14 PROPOSE FIX:** definir el formato de `write_review_md` y el texto del aviso de `doctor`; incluir `SENSITIVE_WORDS` completa (`auth`, `security`, `token`, `password`, `secret`, `limiter`, `rate`, `proxy`, `env`).
*   **IR2-15 PROPOSE FIX:** decir que el recálculo del aprobador vive dentro de `if v in (None, "INVALID")` y estaciona con `parked_from="approve"`; agregar una prueba de ese caso; fijar dónde va la comprobación de `diff_size` en `cmd_approve` (antes de la de la gate).
*   **IR2-16 PROPOSE FIX:** decir que `merge_base` cae a `base_ref()` donde las copias viejas usaban `CFG["base_branch"]` (inocuo: `create_worktree` siempre fija `job["base_ref"]`); agregar al aviso de jobs en vuelo que `diff_id(job)` puede cambiar respecto de uno aprobado con `base_ref == "origin/main"` e invalidar la aprobación.
*   **IR2-17 PROPOSE FIX:** (a) repo `local` con `git remote add` a un bare; (e) `Factory` corre `job.py` como subproceso, así que el fallo observable es el job estacionado con `parked_kind=error` y un mensaje de `git fetch` (o monkeypatch de `jobmod.REPO`/`jobmod.CFG`); «se espera `RuntimeError`»; (d2) `git add -A` y commit tras `install --no-deps` antes de `git rm --cached`; (b2) receta de config (`routing.always=[]`, `risk=low`); etiquetas regulares.
*   **IR2-18 PROPOSE FIX:** «`tests/` está clasificado por la ruta fija»; «se espera que fallen» y pedir una corrida completa de `selftest` tras editar las configs.
*   **IR2-19 PROPOSE FIX parcial / CONTEST parcial:** acepto dar los nombres de los casos y su `env` (`FACTORY_AGENT`, `FACTORY_JOB`) y `agent_type` como en `guard_cases.json:21-22`, y la nota de que `git diff *` ya está permitido para el aprobador (`safety.py:30`). Contesto que `known_bypass` sea la etiqueta equivocada: el documento del banco dice que marca un fallo conocido y `expect_exit` es lo que debería pasar, que es justo este caso.
*   **IR2-20 PROPOSE FIX:** una línea: `git check-ignore --stdin` revisa solo la ruta del enlace de `.claude/skills/<sk>` (copia en Windows sin privilegios).
*   **IR2-21 PROPOSE FIX:** un solo nombre de archivo (`NN-nombre.md`) y quitar la repetición de «diferido».
*   **IR2-22 PROPOSE FIX:** unificar «fusionar» salvo el estado `merged`.
*   **IR2-23 PROPOSE FIX:** convertir el orden (a)-(e) en lista.
*   **IR2-24 PROPOSE FIX:** quitar `egm_full.surfaces` y «`commands.holdout` sin cambio» del ítem 9, que documentan lo que no cambia.
*   **IR2-25 PROPOSE FIX:** nombrar `app` y `tests` en el ítem 12 (ver IR2-02).
*   **IR2-26 PROPOSE FIX:** una sola afirmación sobre `auth` y `data` (ver IR2-08).
