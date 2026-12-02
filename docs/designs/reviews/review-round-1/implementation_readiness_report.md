# Informe de Implementation Readiness (Etapa 9)

**Target:** `/mnt/c/Users/avdia/OneDrive/Desktop/Proyectos/Personales/AgenticSoftwareFactory/.claude/worktrees/concepts-brief/docs/designs/factory-trustworthy.md` (líneas 391..fin, "Detailed Implementation Plan")

**Veredicto:** NO LISTO. 4 Blockers distintos (B1 a B3 de readiness y B1 de codebase), 27 Majors y múltiples Nits entre los tres revisores. Las referencias de línea del plan al código real (`make_spawn` 888, `run_checks` 726, `run_gate` 801, `park_human` 928, `tick` 984, `do_merge` 1228, `cmd_approve` 1386, `cmd_doctor` 1529, `run.py:65`, `guard.py:72`) fueron verificadas y son correctas.

## Estado de revisores

| Revisor | Estado |
| --- | --- |
| `egm-implementation-readiness` | completed |
| `egm-codebase-details` | completed |
| `egm-style` | completed |

---

## 1. egm-implementation-readiness

### Blockers

**B1. Orden y fases se contradicen y no hay mapa PR a archivos (líneas 395, 397, 408-520).**
- L395: "Los puntos 0 y 1 no dependen de nada". L397: "los puntos 1 y 3 dependen de sus respuestas". El punto 1 depende y no depende del 0.
- El punto 0 (`bench/smoke_harness.py`) verifica el hook leyendo `guard.log` (L483), que solo existe tras el punto 1; `FACTORY_AGENT`/`FACTORY_JOB` solo se fijan en el punto 2. El punto 0 no puede cumplir su criterio antes.
- El punto 0 necesita `_common.py` (tope de gasto), listado solo en el archivo 9, que pertenece al punto 9.
- "Cada punto es un PR", pero `job.py` (#2), `test_factory.py` (#7), `config.json` (#4), `SKILL.md` (#14), `cli.py` (#11) y `README.md` (#15) se tocan en varios PR sin decir qué edición va en cuál. No hay allowlist de escritura por fase.
- Corrección: una lista por PR con archivos exactos, funciones tocadas y pruebas que deben pasar en ese punto de control.

**B2. La allowlist de Bash del guard no está especificada (L443, L448; sección 5 en L199).**
- L448: "`guard.bash_allow` por rol". No se define sintaxis (regex, glob, prefijo), claves de rol ni valores iniciales.
- L199 lista "los comandos de `commands.*`", pero ese bloque es dinámico y no se dice cómo se expande a patrones.
- L443 "Bash con segmentación": no se dice cómo dividir por `&&`, `||`, `;`, `|` respetando comillas (`git commit -m "a; b"` es legítimo).
- No se define cómo validar "ruta absoluta o contenga `..`" en argumentos como `-C <dir>`, `--git-dir=`, `$VAR` o `~`.
- No se dice cómo el guard obtiene worktree y `allowed_paths` desde `FACTORY_JOB` (hoy lo deriva de la ruta, guard.py 125-152).
- Corrección: gramática de patrones, JSON literal de `bash_allow` por rol, regla de tokenizado (por ejemplo `shlex`) y tabla de casos esperada alineada con `bench/guard_cases.json`.

**B3. La extracción de conteo de pruebas de `fstep` no es implementable (L458, sección 3 L175).**
- L458: "definir `fstep` (con la tabla de patrones de conteo por runner)", sin patrones.
- Para `go test`, L175 ofrece "`--- PASS` con `-v` o `ok` por paquete": dos unidades distintas; `ok pkg [no tests to run]` cuenta como `ok` con cero pruebas.
- No se define el caso de pytest con solo skips o solo fallos, ni el formato `N passed, M failed`.
- No se dice qué hace `fstep` si `FACTORY_CHECKS_REPORT` no está definido (`--fast`), ni cómo conserva código de salida bajo `set -euo pipefail`.
- No se elige si `detect.py` `render_checks` (L490) duplica el cuerpo de `fstep` o lee la plantilla (#6 y #10).
- Corrección: función shell literal, regex por runner y una salida de ejemplo por runner.

### Majors

- **M1 (L424).** "Nuevo `load_safety()`: devuelve `CFG.get("safety")` o `None`": no define defaults para un bloque parcial (`spawn_timeout_sec`, `budget`, `stuck_minutes`, `run_max_idle_sec`, `per_day_usd` nulo). `run.py` parsea `config.json` por su cuenta (run.py:82), no importa `job.py`.
- **M2 (L417).** "negarse a arrancar con el mensaje de `doctor`": `run.py` no tiene acceso a `doctor`; no se elige entre importar, invocar `job doctor` o duplicar.
- **M3 (L414).** "`Popen` con `timeout=`" no es válido; falta `communicate(timeout)` más kill, captura de stdout en `TimeoutExpired` (el log se escribe después, L66), y detección de Windows para `start_new_session` (CI incluye Windows, L527). El latido de 60 s no dice si se cambia `t.join()` por `join(timeout=60)` (run.py 94-95) ni cómo se imprime la "razón de espera" al cambiar.
- **M4 (L434).** `parked_kind="error"`: hoy `tick` ya estaciona con `"error"` si `needs-human` es alcanzable (job.py 991-997). En el otro caso (`needs-info`) el job queda sin `parked_reason` y se reintenta en cada tick; choca con la definición de "atascado" (L220).
- **M5 (L435).** La definición de `done` ("espera directa y transitiva a personas", "un lock cuyo dueño espera a una persona") no da estructura de datos del dueño del lock ni detección de ciclos; no se da la salida esperada de la prueba de caracterización.
- **M6 (L433).** `job why`: "la siguiente acción" sin tabla por etapa y `parked_kind`; "de qué espera" sin campo fuente; el log del agente se escribe solo al terminar el spawn (run.py:66).
- **M7 (L427, L169).** `raise-budget`: sin definir qué pasa con jobs estacionados antes de la actualización o con `parked_from` en `merging`/`gate`; `budget_check` solo corre en `make_spawn`; suma de `budget_extra_usd` y entradas `raise`; `raise-budget <id> 0` re-estaciona para siempre; L168 "Solo `raise-budget` las usa" sin mecanismo de aplicación.
- **M8 (L430-432).** Semántica del sha en `cmd_approve`/`do_merge`: de dónde se lee `HEAD` si el worktree ya no existe; `human_approval` antiguo sin `.sha` (L247 lo da por opcional pero approve exige igualdad); no hay clase `approval` en `step` hoy.
- **M9 (L453).** La allowlist de `claude-settings.fragment.json` (solo git de lectura) choca con la sección 5 (L199, `git add|commit`); además `config.json` L316 ya pasa `--allowedTools "Bash,..."`, y el plan no dice qué capa limita Bash.
- **M10 (L228-230, L490).** `derive_surfaces`: "directorios de código" indefinido; forma de salida debe calzar con `surfaces.<name>.{paths,reviewers}` (config.json 76-152); `pnpm-workspace.yaml` exige YAML y `Cargo.toml` exige TOML, con CI en Python 3.9 (sin `tomllib`) y sin dependencia nueva autorizada; `surface_risk_floor`/`human_approval` referencian `auth` y `payments`.
- **M11 (L495).** `init()` "con vista previa en forma de diff" no figura en la sección 8 (L226-234) ni tiene formato.
- **M12 (L502).** `agents/claude/*.md` y `agents/opencode/*.md` son globs sobre fuentes escritas a mano; el texto a agregar ("una sección breve con los comandos de Bash permitidos") no se da y debe coincidir con `bash_allow`; no se listan salidas generadas `agents/{codex,antigravity,pi}/`.
- **M13 (L443).** `SCRIPT_OWNED` está definido en job.py:29 y guard.py:26; solo se edita el del guard; `merge.md` ya está.
- **M14 (L415, L159).** Esquema de `usage` e `is_error` sin definir; no se dice qué campos debe registrar el punto 0.
- **M15 (L463-471).** Pruebas faltantes: lunes UTC de semana; `raise-budget` sobre job no estacionado por presupuesto; `cmd_approve` con sha distinto de `gate.sha`; `do_merge` tras tres reintentos; todos los checks de `doctor` (L438); límite de 100 ms del guard; compatibilidad de `costs.jsonl` antiguo (L248); latido y `run_max_idle_sec`; ruta `parked_kind="error"`; timeout de lock de 10 s.
- **M16 (L478, L484).** `bench/golden/` y `bench/golden/tasks/` son directorios sin archivos; el tope de 0,50 USD (L397) contradice el default de 5 de `FACTORY_BENCH_MAX_USD` en `_common.py`.

### Nits

- N1 (L458): el comentario de cabecera de `checks.sh` generado (detect.py 96-98) no debe repetir el marcador o se dispara la condición (2) de L177.
- N2 (L428): `run_checks` pasa a `(ok, motivo, pasos)`; no se dice qué es `pasos` cuando `checks.sh` sale distinto de cero.
- N3 (L436): firma exacta de `factory_lock` y si `tick-all` sigue esperando.
- N4 (L476): casos de symlink fallan en runners Windows sin privilegio; falta regla de omisión.
- N5 (L520): no se aclara si el directorio de trabajo importa para `python bench/test_guard.py`.
- N6 (L410-416): faltan pruebas de propagación de `FACTORY_AGENT`/`FACTORY_JOB`.
- N7 (L525): "los 21 actuales más los nuevos"; no se dice si `selftest` usa glob o lista explícita.

---

## 2. egm-codebase-details

**Verificación de referencias:** coinciden `make_spawn` 888, `run_checks` 726, `run_gate` 801, `park_human` 928, `human_required` 346, `tick` 984, `do_merge` 1228, `cmd_tick_all` 1296, `cmd_approve` 1386, `cmd_summary` 1461, `cmd_doctor` 1529, `run.py:65`, `guard.py:72`, `job.py:750`, `:1267`, `:1333`, `:1375`. Las 21 pruebas existen y no hay referencias a archivos inexistentes.

### Blocker

**B1. La salida de gate vacía queda indefinida y puede saltarse la revisión (L428, L430, L436).**
- L428: "`run_gate` (línea 801) escribe `vacuous`, `steps`, `holdout` en `gate.json` y lanza `NeedsHuman(kind="gate-vacuous")` en vez de PASS cuando corresponde."
- Si el registro no es PASS, `cmd_approve` (job.py 1392-1394) rechaza salvo `gate.attempt == job.attempt` y `verdict == PASS`; las únicas salidas de `needs-human` son `feedback` (nueva ronda con coste) o `reject`. El plan no dice cuál usa el humano.
- Si se marca PASS con `vacuous=true`, `approve` pasa de `needs-human` a `merging` (transiciones 376-380) saltándose `review` y `approve`: un humano que aprueba solo la gate vacía fusiona código que nadie revisó.
- El plan técnico dice "El job queda estacionado en `gate`", pero `park_human` transiciona a `needs-human`; no se dice el `verdict` de `gate.json`.
- Corrección: elegir un resultado explícito y decir si el job reingresa a `gate` tras arreglar `checks.sh` (requiere una transición `needs-human` a `gate` no planificada) o va por `feedback`.

### Majors

- **M1 (L395-406).** Contradicción de dependencias 0/1/3; el punto 0 lee `guard.log` (L483) que nace en el punto 1 y necesita que el guard registre su stdin (`agent_type`, `FACTORY_AGENT`) sin que el plan lo agregue; el punto 4 (`doctor` y rechazo de `run.py`) depende de `fstep` y marcador del punto 5; la secuencia difiere de la Alternativa A (L257) y `concepts_brief.md:98` (se intercambian gate vacía y atascos y se inserta "Modo local" como 7); tope de 0,50 USD frente a `FACTORY_BENCH_MAX_USD` por defecto 5.
- **M2 (L393, L408-520).** Sin allowlist por PR; `job.py` tocado por PR 3 a 7; `bench/golden/` y `tasks/` solo directorios; globs `agents/claude/*.md`, `agents/opencode/*.md`, `agents/{codex,antigravity,pi}/`; "20 a 30 casos" deja la lista al implementador.
- **M3.** `run_checks` devuelve `(ok, motivo, pasos)` pero `run_gate` debe escribir `holdout` y `vacuous`; el estado de holdout se decide en job.py 747-750; no se dice quién calcula las tres condiciones; `do_merge` (L1245) trataría un resultado vacío como fallo por la rama `okc`/`fail_round` (1249-1251), lo que la Alternativa D rechaza; el caso de la línea 826 (scope falló) no define `vacuous`.
- **M4.** `cmd_gate` (job.py 1497-1505) llama `run_gate` fuera de `tick`; `main()` (1675) solo captura `Refused` y `NoSlot`, así que `NeedsHuman` escapa como traza. El plan no menciona `cmd_gate`.
- **M5 (L433).** `parse_args` (job.py 1634) solo reconoce `--file`, `--risk`, `--surfaces` y guarda solo `pos[0]` como `id`; faltan `--scope` (valorada), `--stuck` (booleana), segundo posicional `usd`; L1641 exige id para `status`; `cmd_status` (1456) imprime `job.json` crudo.
- **M6 (L427).** `cmd_raise_budget` omite `alloc_slot(job)` (job.py 1371, 1398), `gh_label(...)` y `save_job` que sí hacen `cmd_feedback`/`cmd_approve`; sin slot el job reanudado excede `concurrency` o lanza `NoSlot` (salida 3). Además, si `make_spawn` falla en el bucle de `review` (1127-1134), los spawns ya incrementados no se devuelven y se pierde un reintento.
- **M7 (L415, L159, L166).** El desglose "por etapa y agente" no tiene campo fuente: `costs.jsonl` no tiene `stage` y el dict de spawn (job.py:903) tampoco; formato de `at` compacto `%Y%m%dT%H%M%S` (run.py:57) frente a la entrada `raise` sin formato; `measured` sin definir.
- **M8 (L414-417).** `Popen` no tiene `timeout`; falta conservar el log tras kill y el formato `exit: "timeout"`; `launch(sp, template, root, dry)` (hilos en run.py:91) no recibe `safety`; el latido choca con `t.join()` (run.py:94); "progreso" sin definir y sin código de salida; `doctor` vive en `job.py` y sale 1 por errores ajenos (Headroom proxy, job.py:1586); si `--max-budget-usd` existe no se dice que va a `config.runner.claude` (config.json:316); si `agent_type` no llega no hay contingencia.
- **M9 (L463-471).** `test_factory.py` nunca invoca `run.py` (`Factory.drive` L204 llama `job.py`); no se planifica cambio a la clase `Factory` (L111): plantilla de runner con agente falso, timeout corto y `config.json` con `safety`.
- **M10 (L443, L448).** `bash_allow` sin sintaxis ni claves de rol; `commands` real (config.json 54-59) solo tiene `bootstrap`, `holdout`, `bootstrap_in_gate`, `gate_timeout_sec`, sin comandos de prueba o lint; no se dice agregar `policy.autonomy: "supervised"` al `config.json` entregado; `claude-settings.fragment.json` (L453) sin cadenas de regla (formato existente `Bash(git:*)`); el runner pasa `--allowedTools "Bash,..."` (config.json:316), por lo que el guard es la aplicación real.
- **M11 (L458, L490).** Sin regex de `fstep`; `go test ./...` (detect.py:69) imprime `ok pkg [no tests to run]` y derrota la tercera condición; el tipo (`lint`/`typecheck`/`test`) debe derivarse de tuplas `(label, cmd)` (detect.py 37-46) sin mapeo; propagación de fallo bajo `set -euo pipefail` sin definir.
- **M12 (L430-431).** Comparación de sha debe ser condicional a `human_approval` con `sha` (compat L247); orden respecto a la re-ejecución de checks; `cmd_approve` ya llama `integrity_ok` (job.py:1395) que impone `HEAD == gate.sha` y árbol limpio (711-720), duplicando el chequeo nuevo. Reutilizar: `sha = job["gate"]["sha"]` tras `integrity_ok`.

### Nits

- N1 (L443): `merge.md` ya está en `SCRIPT_OWNED` de guard.py:28; `guard.log` no. `job.py:29` tiene su propia copia (sin `merge.md`) sin otras referencias.
- N2 (L436): "desde hace N s" necesita marca de tiempo del dueño; el archivo de lock (job.py:114) no la guarda; la ruta Windows ya usa `msvcrt.LK_LOCK` con unos 10 s (job.py:119), el cambio es solo Unix; `reply` y `create` también toman el lock y no se listan.
- N3 (L431): el chequeo de limpieza actual (job.py:1264) excluye `factory/backlog.md` (`:!factory/backlog.md`); reutilizarlo o cada job de backlog dejará el siguiente en "conflict"; el contador de "tres reintentos" no tiene campo en la lista de campos nuevos (L247); reutilizar `git_identity_args` y los helpers `run`/`git`.
- N4 (L434): `tick` ya estaciona con `"error"` (job.py 993-994); un job con `parked_kind` sin `parked_reason` es "atascado" según el plan técnico; `stage_entered_at` sin respaldo si `history` está vacío.
- N5 (L435): no hay `parked_kind` para esperas de lock (job.py:1057 solo fija `parked_reason`); existe `lock_conflicts()` (461) para reutilizar; la prueba de caracterización previa está en el plan técnico pero no en la lista de pruebas.
- N6 (L438): falta "doctor lo lista" (entradas `raise`) y "doctor avisa cuando hay pasos `test` con conteo `unknown`"; severidades WARN/ERROR no dadas; tabla de mensajes de `job why` ausente; `write_review_md` sin spec de "resumen del spec".
- N7 (L495, L520, L414): "el siguiente paso sugerido apunta a `init`" ya es cierto (cli.py:260); `apply_config` no agrega `safety` a una config instalada; `bench/test_guard.py` con symlinks en `windows-latest` (selftest.yml:17); `start_new_session=True` hace que el grupo del agente ignore Ctrl-C en `run.py`, conviene documentarlo.
- N8 (L453): `Bash(factory/bin/job:*)` y `Bash(bash factory/checks.sh:*)` ya existen en el fragmento (L18 y L20); solo los prefijos git son nuevos; instalaciones previas conservan `Bash(git:*)` (cli.py 218-221); `FACTORY_JOB` ya se exporta en `job_env` (job.py:698), `FACTORY_CHECKS_REPORT` puede sumarse ahí.

**Candidatos de reutilización no mencionados:** `integrity_ok` (job.py:711), `lock_conflicts` (461), `job_env` (696), `alloc_slot` (296), `all_jobs`/`jdir`/`attempt_dir`, `git_identity_args`, el chequeo de limpieza de 1264, `detect._git` y `_git_info` (detect.py 8, 20), y `under`/`deny`/`norm` en guard.py (33-52).

---

## 3. egm-style

El revisor confirmó que `test_factory.py` tiene 21 funciones de prueba y que `selftest.yml:30` ejecuta `gen_agents.py --check`; no abrió los demás archivos de contexto.

### Majors

1. **L395 vs L397:** "Los puntos 0 y 1 no dependen de nada; el resto sigue este orden porque cada uno usa lo anterior." frente a "...los puntos 1 y 3 dependen de sus respuestas". Además "cada uno usa lo anterior" excede la realidad: 6 (diagnóstico), 7 (modo local) y 8 (`init`) no declaran dependencia. Corrección: declarar las aristas reales.
2. **Dos numeraciones con la misma palabra "punto"** (orden 0-9 en L397-406; archivos 1-16 en L410-520) sin correspondencia; "Cada punto es un PR" (L395) deja ambiguos los límites. Etiquetar "PR n" con sus archivos.
3. **L443 (guard.py)** es una oración de unas 12 cláusulas con punto y coma; "fuera del artefacto propio y del worktree con `allowed_paths`" es ambigua. Dividir en viñetas.
4. **L466 (prueba de gate):** "gate vacía, las tres condiciones" y luego se listan más de cinco casos; mezcla casos que estacionan y que pasan. Separar en listas y nombrar las condiciones.
5. **L453:** "una reinstalación solo agrega lo que falte y nunca quita permisos que el usuario añadió." es absoluto y sin prueba (`tests/test_installer.py`, L499-500, no la tiene). Agregar la prueba o formularlo como intención.
6. **L530, criterio (1):** "un `checks.sh` sin pasos reales nunca llega a `merging`"; "nunca" no es verificable con las pruebas listadas. Acotar a los casos de L466.

### Nits

7. L414: "más el actual" sin referente. 8. L415: "Misma línea con `job` a `factory/spend.jsonl`" es elíptica. 9. L417: "el mensaje de `doctor`" ambiguo. 10. L448: "la sección de configuración" sin nombre. 11. L443: "artefacto propio" sin definir. 12. L482: "las seis integraciones apagadas" sin enumerar. 13. L483: "con el modelo más barato" es relativo. 14. L476 "20 a 30 casos" y L485 "una o dos veces cada una" sin regla de decisión. 15. L484: "tres trampas" informal; usar "tres tareas adversariales". 16. L505: "para reducir reintentos que quemen presupuesto" coloquial y sin medida. 17. L397: "se adelanta al lugar que ocupa en el brief" sin sección y "el gasto está acotado por el propio script" repite el tope de 0,50 USD. 18. L406: "capas 1 y 2 completas" sin definir "capas". 19. L529: "las tareas normales terminan en `merged` o `needs-human` con aprobación pendiente" admite dos resultados y no puede fallar donde debería; nombrar el estado esperado por tarea. 20. L427: `cmd_raise_budget` en una sola viñeta de unas 100 palabras con tres alcances; dividir por `--scope`.

---

## Resumen de prioridades

1. Definir la salida de gate vacía (PASS vacío puede fusionar sin revisión; `needs-human` no tiene regreso a `gate`).
2. Especificar la allowlist de Bash del guard (sintaxis, roles, segmentación, rutas).
3. Dar `fstep` literal con regex por runner (y el caso `ok [no tests to run]` de Go).
4. Reescribir el orden como PR n con archivos y pruebas por PR; resolver la contradicción L395/L397 y la dependencia de `guard.log`.
5. Cubrir huecos de `run.py` (`Popen` sin `timeout`, latido, Windows, rechazo con `doctor`), de `parse_args`, `cmd_gate` y `cmd_raise_budget` (`alloc_slot`).
