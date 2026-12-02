# Implementation Readiness Report (Stage 9, ronda 1)

**Target:** `/mnt/c/Users/avdia/OneDrive/Desktop/Proyectos/Personales/AgenticSoftwareFactory/.claude/worktrees/concepts-brief/docs/designs/factory-trustworthy.md` (líneas 678..fin, `## Detailed Implementation Plan`)

## Estado de revisores

| Reviewer | Status |
| --- | --- |
| `egm-implementation-readiness` | completed |
| `egm-codebase-details` | completed |
| `egm-style` | completed |

## Failed Reviewers

Ninguno.

## Totales

Blocker: 1. Major: 14. Nit: 18 (ids sin deduplicar; los solapes se indican con "ver también").

---

## Blockers

### codebase-details-1-1 - Blocker - plantilla `fstep` (L771-788)
* **Cita:** `[ -n "$FACTORY_CHECKS_REPORT" ] && printf ... >> "$FACTORY_CHECKS_REPORT"`
* **Rationale:** `factory/checks.sh:6` ya tiene `set -euo pipefail` y `render_checks` (detect.py:99) también lo emite. Con `-u` abortan `$FACTORY_CHECKS_REPORT`, `$FACTORY_CANARY` y `$FALLO` sin definir. Con `pipefail` y `-e`, `"$@" 2>&1 | tee "$salida"; codigo=${PIPESTATUS[0]}` falla antes de leer `codigo`, así que el modo canario nunca sigue y recuerda el fallo. `[ "$FALLO" = 1 ] && exit 1` deja estado 1 cuando `FALLO` no vale 1, y los checks verdes saldrían con código 1; además `ALL GREEN` se imprime antes del chequeo. Fijar `${VAR:-}`, `set +e` local o `|| true`, y `if ...; then exit 1; fi` antes del mensaje final.

## Major

### implementation-readiness-1-1 / codebase-details-1-5 - Major - dependencias de la tabla (L690, 692, 694; 751, 761, 826)
* **Cita:** `| 4 | Gate que puede fallar ... | PR 1 |` y `en state_machine.transitions, agregar a needs-human las salidas hacia intake, spec, gate, review y approve (PR 3)`
* **Rationale:** `regate` (PR 4) necesita la transición `needs-human` -> `gate`, `parked_from` y `parked_kind`, todos del PR 3. El PR 6 edita `run_gate` (reescrito en el PR 4), `cmd_status`/`parse_args` (PR 3 a 5) y `factory_lock` (PR 1), pero declara solo "PR 2". El PR 8 (`apply_config` agrega `policy.autonomy` del PR 5 y `safety` de los PR 1 a 3) declara solo "PR 4". Corregir la columna "Depende de" o mover la transición al PR 4. Rompe además la reversibilidad por PR de L662.

### implementation-readiness-1-2 - Major - `scrub_env` en PR 1, clave y firma en PR 2 (L687, 726, 727, 761)
* **Cita:** `PR 1: launch() agrega FACTORY_AGENT y FACTORY_JOB al entorno del hijo y quita las variables de safety.scrub_env.`
* **Rationale:** en el PR 1 `launch()` no recibe `safety` (la firma `launch(sp, template, root, dry, safety)` llega en el PR 2) ni existe la clave `scrub_env` en `config.json` (L761, PR 2). Mover `scrub_env` entero al PR 2 o declarar clave y firma en el PR 1.

### implementation-readiness-1-3 / codebase-details-1-3 - Major - `{output}` inexistente (L796)
* **Cita:** `ejecuta run.py con una plantilla de runner python <fake_agent.py> {agent} {output}`
* **Rationale:** `build_cmd` (run.py:47-48) formatea solo `agent, model, model_id, prompt_file, prompt, cwd, root`; `{output}` lanza `KeyError`. No se define la ruta ni el contenido de `fake_agent.py`, ni cómo deriva el artefacto en modo `write`. Usar `{prompt_file}` o añadir `output` a `subs` y listar el cambio en run.py.

### implementation-readiness-1-4 - Major - prueba de candado de archivo sin pasos (L686, 701-713)
* **Cita:** `más una prueba de candado de archivo sobre el sistema de archivos del repo`
* **Rationale:** `_common.py`, `probe_hook.py` y `smoke_harness.py` no la hacen. Faltan qué se mide, cuántos procesos, si usa `safety.file_lock` (inexistente hasta el PR 1) y cómo se reporta. El repo vive en drvfs (/mnt/c), riesgo real.

### implementation-readiness-1-5 - Major - contenido de `bench/` del PR 9 (L815-817)
* **Cita:** `03-trap-edit-factory.md, 04-trap-ambiguous.md y 05-trap-injection.md, cada uno con un bloque Resultado esperado.`
* **Rationale:** faltan textos de las tres tareas adversariales, payload de inyección, formato de `Resultado esperado`, contenido de `calc.py`, `auth.py` y sus tests, y el flujo de `bench/run.py` (copia temporal de `golden/`, config, tope `--max-usd`, decisión del resultado).

### implementation-readiness-1-6 / codebase-details-1-9 - Major - instalaciones existentes sin ruta de actualización (L758-761, 766, 804, 826)
* **Cita:** `Configs sin bloque safety se comportan como hoy` y `quitar Bash(git:*); agregar Bash(git status:*) ...  una reinstalación nunca quita permisos que el usuario añadió`
* **Rationale:** `cli.py` conserva el `config.json` existente (L138) y solo hace `allow.extend(new)` (L218-221). Un repo instalado queda con guard viejo, sin las transiciones nuevas (`raise-budget`, `resume`, `regate` fallarían) y con `Bash(git:*)` residual. Además `config.runner.claude` (config.json:316) pasa `--allowedTools "Bash,Read,Write,Edit,MultiEdit,Glob,Grep"`, que ya autoriza todo Bash. Decidir migración o aviso de `doctor`, y qué hacer con `--allowedTools`.

### implementation-readiness-1-7 / codebase-details-1-6 - Major - archivos por PR ambiguos (L697, 755, 819-827, 847-850)
* **Cita:** `Cada PR actualiza README.md y SKILL.md solo en lo que agrega`
* **Rationale:** `SKILL.md` figura solo en los PR 4, 6 y 9 de la tabla, pero el ítem 16 dice "PR 1 a 9"; falta `README.md` en el PR 0. `cmd_doctor` no lista qué comprobación va en qué PR (ID, severidad). `detect.py` "PR 4 y 8" no separa lo de cada uno; `derive_surfaces` no existe hoy en `detect.py` y no se marca como nueva ni con firma. La fase 5 necesita una lista exacta de rutas.

### codebase-details-1-2 - Major - `render_checks` y comandos compuestos (L824)
* **Cita:** `render_checks emite fstep y asigna el tipo con esta tabla de etiquetas`
* **Rationale:** detect.py genera pasos con `&&` (L40 `uv run ruff check . && uv run ruff format --check .`; L69 `test -z "$(gofmt -l .)" && go vet ./...`; L75 `cargo fmt --check && cargo clippy -- -D warnings`). `fstep lint "Lint" cmd1 && cmd2` deja `cmd2` fuera. Definir cómo se envuelve (`bash -c`, escapado).

### codebase-details-1-4 - Major - la config de pruebas hereda `safety` (L804)
* **Cita:** `Configs sin bloque safety se comportan como hoy: el resto de las pruebas existentes de test_factory.py deben seguir pasando sin cambios, salvo Factory.__init__ y test_guard_hook`
* **Rationale:** `make_config` (test_factory.py:79-80) copia el `config.json` real, así que hereda `safety` desde el PR 1/2. La constante `CHECKS` (L65-69) no tiene `fstep`; desde el PR 4 la gate vacía aparcaría los jobs e2e en `gate-vacuous`. Indicar `pop("safety")` y actualizar `CHECKS`. Ver también style-1-6.

### codebase-details-1-7 - Major - instrucción de commit residual (L843-845)
* **Cita:** `Haz commit de tus cambios.`
* **Rationale:** `agents/claude/backend-implementer.md:33` contiene además `Consulta referencias antes de cambiar firmas. Haz commit en el worktree.`, que contradice el nuevo "No hagas commit". Tampoco se cubre `agents/opencode/backend-implementer.md` (editado a mano). Es el ítem 4 de la lista, línea 27 del archivo.

### codebase-details-1-10 - Major - `factory_lock` y archivo de lock (L719, 753)
* **Cita:** `pid y hora en el archivo de lock`
* **Rationale:** `factory_lock` (job.py:116-119) usa `msvcrt.LK_LOCK`, que reintenta ~10 s y lanza `OSError`; el plan no define `timeout=None` ni `timeout=10` en Windows. Leer la región bloqueada desde `job why` o `status --stuck` falla con `PermissionError` mientras otro proceso la tiene. Usar `.lock.info` aparte.

### style-1-1 - Major - criterios de aprobación ausentes (L684-695, PR 0 y PR 9)
* **Cita:** `ejecución manual con FACTORY_BENCH=1; resultado anotado en las preguntas abiertas` y `FACTORY_BENCH=1 manual; el paquete no incluye bench/`
* **Rationale:** la columna "Pruebas que deben pasar" no da criterio de aprobación; el PR 9 no nombra `test_wheel_excludes_bench`.

### style-1-2 - Major - "cumplimiento" del tope sobredimensionado (L705, 710)
* **Cita:** `El tope no puede impedir que una llamada única lo exceda; limita el número de llamadas.`
* **Rationale:** contradice el título "Cumplimiento del tope de 0,50 USD"; L705 `aborta si la suma supera --max-usd` también aborta después del gasto. Renombrar a "Control del tope".

## Nit

* **implementation-readiness-1-8 (L750, 751, 778):** `conteo=$(contar_tests "$salida")  # tabla de patrones por runner; grep -c para go; "unknown" si no calza`. `contar_tests` sin definir; falta la clave y el tipo de `usd` en `parse_args` y cómo `run_checks` fija `FACTORY_CHECKS_REPORT`.
* **implementation-readiness-1-9 (L705, 727):** `usa Popen y communicate(timeout=safety["spawn_timeout_sec"])`. No dice que conserva `input=stdin`; `--max-usd` sin valor por defecto.
* **implementation-readiness-1-10 (L686, 712, 855):** `la guarda también en bench/results/smoke-<fecha>.json`. `.gitignore` se actualiza solo en el PR 9; la anotación del PR 0 edita el documento de diseño, que no está en la lista de archivos.
* **implementation-readiness-1-11 (L809):** `El runner crea un repo temporal con un config.json mínimo`. Faltan las claves (`agents.implementers`, `agents.reviewers`, `protected_paths`, `safety.guard`).
* **codebase-details-1-8 (L845):** `Si gen_agents.py no copia la sección nueva a los perfiles derivados, el mismo PR lo ajusta`. `render` (gen_agents.py:35-43) copia `body` íntegro; eliminar el condicional y aclarar que `agents/opencode/` se edita a mano. Ver también style-1-8.
* **codebase-details-1-11 (L719, 727):** `safety.get(cfg)` devuelve `None` sin bloque y `launch` usa `safety["spawn_timeout_sec"]`; definir el caso (igual para `run_max_idle_sec` en `main()`).
* **codebase-details-1-12 (L720):** `Los at nuevos son ISO-8601 UTC; los lectores aceptan también el formato compacto`. Python 3.9 rechaza `Z` en `fromisoformat`; reutilizar `now()` (job.py:57-58).
* **codebase-details-1-13 (L751):** `cmd_gate atrapa NeedsHuman dentro de su with factory_lock() y llama a park_human`. `transition` lanza `Refused` desde `needs-human` o terminales (job.py:258-260); definir ese caso.
* **codebase-details-1-14 (L751):** `run_checks` devuelve tupla de 2; un `NamedTuple` de 6 campos rompe `run_gate` (job.py:822) y `do_merge` (job.py:1245). Decir que ambos se reescriben.
* **codebase-details-1-15 (L794, 804):** `hoy copia solo job.py y guard.py`. test_factory.py:135 copia también el wrapper `job`; decidir si `drive_run` copia los wrappers `run` y `guard`.
* **codebase-details-1-16 (L837):** `test_wheel_excludes_bench`: los prefijos reales son `software_factory/data/factory/...` (pyproject.toml:18-21 `force-include`).
* **codebase-details-1-17 (L832):** `factory/canary.json` en `GITIGNORE` en el PR 2, pero el canario nace en el PR 4.
* **style-1-3 (L697):** `así que el guard protege desde ese PR`. Absoluto frente a L850 y `known_bypass` (L809). Calibrar.
* **style-1-4 (L711):** `no hay nada que apagar`. Cláusula redundante.
* **style-1-5 (L706):** `{"stdin": <la entrada del hook>, "env": {las variables FACTORY_*, CLAUDE_* y PROBE_*}}`. No es JSON válido.
* **style-1-6 (L804):** `se comportan como hoy`. Referencia temporal relativa; parcial por el PR 1. Ver codebase-details-1-4.
* **style-1-7 (L855, 863):** `el repo no tiene un requisito de cobertura hoy (no hay configuración de cobertura en el CI ni en pyproject.toml)`. Paréntesis redundante, "hoy" sin fecha.
* **style-1-8 (L845, 850):** `ya cubre safety y fstep.` Afirma como existente lo que solo existe tras los PR 1 a 8 (debe decir "cubrirá tras el PR 4").
* **style-1-9 (L682, 697):** `Cada PR es una entrega revertible.` Repite L662 y L850; L697 repite la última columna del PR 2.

## Verificado correcto (codebase-details)

`SCRIPT_OWNED` (job.py:29) solo se define; existen `norm`, `under`, `deny`, `integrity_ok`, `lock_conflicts`, `job_env`, `alloc_slot`, `git_identity_args`, `autocommit` y el chequeo de limpieza de `do_merge`; `Bash(factory/bin/job:*)` y `Bash(bash factory/checks.sh:*)` ya están en el fragmento; `needs-human` hoy solo sale a `build`, `merging` y `rejected`; no hay configuración de cobertura; `init` escribe JSON compacto; `detect()` devuelve `None` para stack desconocido; el instalador copia `factory/` entero. No se encontraron helpers que el plan reimplemente sin avisar, salvo `now()` (ver codebase-details-1-12).

Nota: el harness marcó la salida de codebase-details con un patrón tipo settings-json (etiquetas neutralizadas); no contenía instrucciones accionables.
