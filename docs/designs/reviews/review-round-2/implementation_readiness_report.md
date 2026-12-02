# Informe de Implementation Readiness (Etapa 9)

**Target:** `/mnt/c/Users/avdia/OneDrive/Desktop/Proyectos/Personales/AgenticSoftwareFactory/.claude/worktrees/concepts-brief/docs/designs/factory-trustworthy.md` (líneas 578..738, `## Detailed Implementation Plan`)

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `egm-implementation-readiness` | completed |
| `egm-codebase-details` | completed |
| `egm-style` | completed |

Veredicto global: **no listo**. 2 Blocker, 18 Major, 29 Nit en total, contando por revisor y sin deduplicar entre ellos. Los hallazgos repetidos se indican con "ver también".

---

## 1. egm-implementation-readiness (2 Blocker, 9 Major, 5 Nit)

### Blocker

**B1. El arnés de humo del PR 0 no tiene especificación ejecutable** (líneas 586, 678-680, 729).
- Línea 586: "Llamada real mínima en claude (tope 0,50 USD)". Línea 680: "`--max-usd` (0,50 por defecto)".
- Faltan el prompt o la tarea exacta y la línea de comando de claude. Tampoco se dice cómo se hace cumplir el tope de 0,50 USD.
- `--max-budget-usd` es una de las incógnitas del propio PR 0 (línea 586), así que no puede ser el mecanismo de cumplimiento. Línea 678: `_common.py` "lleva la cuenta del gasto", lo que no detiene una sola llamada.
- Línea 680: "con el modelo más barato disponible del harness". No se nombra un modelo por harness.
- Línea 678: "las seis integraciones apagadas". No se dice cómo apagarlas. Línea 70 las nombra (egm, graphify, headroom, ponytail, caveman, karpathy), pero no hay qué fijar, quitar o desinstalar.
- Línea 679: `probe_hook.py` "escribe la entrada JSON y las variables `FACTORY_*` a un archivo". No hay ruta ni formato de salida. Tampoco hay forma de registrarlo como hook en el repo temporal.
- Línea 680: "con la verificación de cuatro puntos de la sección 9". El formato de la tabla de salida no está especificado.
- El PR 0 condiciona a todos los PR posteriores.

**B2. El cambio a `guard.py` / `SCRIPT_OWNED` está repartido y no es ejecutable** (líneas 285, 587, 615-637, 642, 281, 293).
- La fila de PR 1 lista `factory/bin/job.py (SCRIPT_OWNED)`, pero el punto 3 (líneas 616-637) no tiene ninguna viñeta de `SCRIPT_OWNED`.
- Línea 285: "`job.py` mantiene su propia copia de `SCRIPT_OWNED` (sin `merge.md`) y se sincroniza en el mismo PR". No dice si `job.py` recibe los mismos cuatro añadidos (`errors.log`, `review.md`, `guard.log`, `costs.jsonl`), ni qué significa "sin `merge.md`" en el contenido final de cada conjunto.
- Punto 4 (línea 642): el guard es "excepciones internas con exit 2 solo para agentes de la fábrica ... Bash con la gramática de la sección 5 (`shlex`, ...)". No hay descomposición en funciones, ni formato de línea de `guard.log`, ni búsqueda del rol en `config.agents`, ni mensajes de denegación exactos más allá de "nombra el patrón que faltó".
- Línea 281 lee `tasks.json` para `allowed_paths`. No se dice de dónde sale la "tarea actual" cuando el agente es un revisor o un implementador con varias tareas.
- Línea 293: "los roles agrupan a los agentes de `config.agents`". No se da el mapeo agente-rol de los nombres reales.

### Major

**M1. `parse_args`, `COMMANDS` y `USAGE` omitidos en PR 5 y PR 6** (líneas 589-593, 630, 249).
- PR 5 agrega `cmd_regate` y `cmd_canary`. PR 6 agrega `cmd_why` y `--stuck`. Ninguna fila lista `parse_args`, `COMMANDS` ni `USAGE` (solo PR 3 lo hace).
- `job doctor --canary` (línea 249) es una bandera, pero la viñeta de línea 630 solo lista `--scope`, `--stuck` y el posicional extra `usd`.
- `--check autonomy` (PR 4) necesita una bandera con valor en `doctor`, y `cmd_doctor(_args)` hoy no toma banderas.
- Faltan los contratos posicionales de `regate`, `canary`, `resume` y `why`.
- La tabla es la lista blanca de escritura de la Fase 5, así que estas omisiones tienen consecuencias reales. Ver también M4 y M9 de codebase-details.

**M2. Orden PR 4 / PR 5 inconsistente** (líneas 590-591, 269).
- PR 4 agrega `cmd_doctor --check autonomy` y el rechazo al arranque de `run.py`. La comprobación exige "`checks.sh` con `fstep` y sin el marcador de plantilla" (línea 269), y ambos llegan en PR 5.
- La prueba del PR 4 ("autonomía en auth/payments; ... precondiciones") no tiene nada que evaluar. No se dice si la comprobación falla siempre, se simula, o se arma un `checks.sh` de prueba.
- La dependencia de la fila PR 5, "PR 4 (precondición de `fstep`)", apunta al revés.

**M3. PR 5 y PR 7 reescriben `do_merge`, y PR 7 no depende de PR 5** (líneas 591, 593, 627).
- PR 4 agrega la comparación de identidad de diff, PR 5 la regla de vacuidad y PR 7 la secuencia fast-forward y `update-ref`.
- PR 7 depende solo de PR 4, así que el orden entre PR 5 y PR 7 queda indefinido.
- El paso 1 de la sección 6 ("re-correr los checks si cambió") interactúa con la regla de gate vacío.

**M4. PR 2 dice "nada" pero necesita la identidad de PR 1** (línea 588, 605).
- PR 2 inyecta `FACTORY_AGENT` y `FACTORY_JOB` (línea 605), que solo consume el guard de PR 1.
- No se declara qué hace el guard cuando `FACTORY_AGENT` existe y `agent_type` no.
- Ambos PR editan `factory/config.json` y el orden no se especifica.

**M5. El cambio de `launch` en `run.py` deja decisiones abiertas** (líneas 605-607, 187, 211, 214).
- La firma actual es `launch(sp, template, root, dry)` (`run.py` línea 53). El plan agrega `safety` sin decir qué es, dado que la línea 187 admite `None` o un bloque parcial.
- `load_safety()` vive en `job.py` (línea 620), mientras `run.py` "lee `safety` del `config.json` que ya parsea". Los valores por defecto quedan duplicados y puede haber dos implementaciones divergentes.
- No se especifica dónde están `usage`, `is_error` y `total_cost_usd` en la salida de claude, ni qué significa `measured` con salida distinta de cero y costo legible. La línea 211 solo define "no medido" como "harness distinto de claude, o spawn matado por timeout".
- La clave para `unmeasured_usd_per_spawn` sale de `sp["model"]`, pero el plan no lo dice (el código actual registra `sp["model_id"]`).
- Línea 605: el manejo de `taskkill` y Ctrl-C en Windows "se documenta", sin decir dónde.
- Línea 607: "sale con código 2 tras `safety.run_max_idle_sec`". No define "idle". La línea 214 dice "sin ningún cambio de etapa ni spawn", y detectar un cambio de etapa exige seguimiento por job en `run.py` que nadie describe.
- La reescritura del latido (`join(timeout=60)`) no dice qué hilo imprime `waiting` ni el formato al cambiar la razón.

**M6. `spendlog.py` y `job.py` sin contratos de datos** (líneas 611-614, 620-636, 210, 222, 187, 177, 324, 647, 221, 270).
- `append(entry)`, `read_since(timestamp)` y la función de día/semana no tienen firmas. El formato de marca de tiempo difiere: `%Y%m%dT%H%M%S` (línea 210) frente a `"at"` de la entrada `raise` (línea 222). La función día/semana no tiene nombre.
- `budget_check` no tiene firma ni valor de retorno, ni regla de cómo se acota una entrada `raise` a la ventana.
- `CheckResult` (línea 624) no dice si es dataclass o namedtuple, ni de dónde se parsean `steps` y `counts`.
- `load_safety()` dice "con los valores por defecto de la sección de configuración". La línea 187 dice que `budget` ausente significa "sin tope", pero la línea 177 muestra números concretos en una instalación nueva. No hay una tabla de defaults ejecutable.
- `NeedsHuman(kind=...)` por presupuesto debe pasar por `park_human` con `parked_from`. No se dice quién la atrapa en `tick` frente a `make_spawn` (línea 631 solo cubre `cmd_gate`).
- `merge_retries` es un "campo nuevo" (línea 324) sin valor inicial ni regla de reinicio.
- Línea 647: "agregar a `needs-human` las salidas hacia ..." no dice cómo se conecta la validación de `parked_kind` y `parked_from` (línea 221) al código de transiciones.
- El `patch_id` (línea 270) es "`git patch-id --stable` ... más un hash de la lista ordenada de archivos cambiados". No se fijan la concatenación ni el algoritmo.

**M7. `fstep` y `render_checks` poco especificados** (líneas 654-657, 695, 88, 61).
- El punto 7 dice "definir `fstep` con la tabla de patrones de conteo, envolver cada paso ... con él". No da código de shell. El conteo de eventos de `go test -json` en bash no es trivial y no se da.
- `checks.sh` debe seguir funcionando en CI de Windows (línea 727). No hay nota sobre `mktemp`, `grep -P` ni `jq`, ni sobre Python 3.9 para el lado de shell.
- `render_checks` mapea etiquetas a tipos (línea 695), pero la etiqueta `Lint` simple (línea 61) no está mapeada.
- "plantilla 'no checks configured' ... (sin devolver `None`)" no se ata a la línea 88 (`return None`) ni al llamador de `detect()`.
- `apply_config` "rellena `surfaces`, rutas de implementadores, `policy.autonomy` y `safety` si faltan". No hay regla de fusión, fuente de defaults, ni comportamiento con `surfaces` parcial.
- Ver también M7 de codebase-details.

**M8. El plan de `test_factory.py` carece de aserciones en varios puntos** (líneas 662-672, 685).
- El punto 8 da la lista de casos pero no la interfaz del agente falso de `drive_run()`: cómo se configura, qué JSON devuelve y el texto de plantilla.
- Varios casos dicen "(los 21 tests actuales deben seguir pasando sin cambios)". Es un buen criterio, pero hay que ver M1 de codebase-details, porque no se cumple sin un cambio no mencionado.
- Los 24 casos del guard (línea 685) están "agrupados en la sección 9" sin tabla. El implementador debe expandirlos a `guard_cases.json` y las sumas por grupo no se declaran.
- Ningún caso cubre `FACTORY_AGENT` definido con `agent_type` ausente en el guard.

**M9. Edición y regeneración de perfiles subespecificada** (líneas 710, 587, 297-303).
- Línea 710 no lista cuáles son los "perfiles de implementadores y revisores" de `agents/claude/` y `agents/opencode/`. `intake`, `spec-writer` y `approver` tienen listas permitidas distintas (líneas 297-303), pero el texto inyectado aplica solo a implementador y revisor.
- El texto fija `git add` y `git commit -m "<una línea>"` para implementadores, mientras `bash_allow` lista `git status *` y similares como patrones. El texto del perfil y la configuración pueden divergir.
- Dice "regenerados con `scripts/gen_agents.py`" sin decir si el generador lee los perfiles escritos a mano o una fuente distinta. Si no lee la nueva sección, `--check` falla. Tampoco se dice si `gen_agents.py` cambia.
- `agents/{codex,antigravity,pi}/` es un glob de directorio. El estándar pide rutas exactas, salvo salida generada con nombres desconocidos.
- Otras viñetas usan globs sobre archivos escritos a mano: `bench/golden/**` y `agents/claude/*.md`.

**M10. Contrato de aceptación del smoke y de bench** — ver B1 (no se cuenta aparte).

### Nit

- **N1 (líneas 599-720).** Los puntos 3, 8, 9, 14 y 16 llevan rangos ("PR 1 a 7", "PR 2 a 7", "PR 0 y 9", "PR 2 a 9") sin asignar cada viñeta a su PR. El punto 3 dice "(cada cambio está en el PR de la tabla)" y varias viñetas (`cmd_summary`, `tick`, `cmd_tick_all`) no se mapean.
- **N2 (línea 597).** "Cada PR actualiza `README.md` y `SKILL.md` solo en lo que agrega". Esos archivos no figuran en ninguna fila antes de PR 9, y el punto 16 dice "PR 2 a 9".
- **N3 (línea 729).** "las dos normales terminan en `merged` (la de auth, en `needs-human` con `parked_kind="approval"`)" difiere de la línea 690 (archivos `01-normal-*.md`, un glob en un nombre). Fijar el nombre exacto de `01`.
- **N4 (línea 690).** "una o dos veces cada una (el número lo da `--runs`, por defecto 1)". Declarar `--runs N` con `N >= 1`.
- **N5 (líneas 724-725).** La verificación del wheel ("`uv build` y comprobar que el wheel contiene `factory/`, `agents/` y `skills/`, y no `bench/`") no nombra comando ni aserción. `tests/test_installer.py` afirma que el paquete excluye `bench/` (línea 705), pero ningún paso construye el wheel dentro del test.

---

## 2. egm-codebase-details (0 Blocker, 9 Major, 6 Nit)

**Verificado correcto (sin acción):**
- Los números de línea de `job.py` coinciden: `make_spawn` 888, `park_human` 928, `run_checks` 726, `run_gate` 801, `human_required` 346, `cmd_approve` 1386, `do_merge` 1228, `parse_args` 1624, `main` 1662, `tick` 984, `cmd_tick_all` 1296, `cmd_summary` 1461, `cmd_doctor` 1529.
- `run.py` `main()` ya parsea `config.json` (línea 82) y `build_cmd` no cambia. El fragmento ya tiene `Bash(factory/bin/job:*)`, `Bash(git:*)` y `Bash(bash factory/checks.sh:*)`.
- El instalador solo añade entradas `allow` faltantes y nunca quita (`cli.py` 218-221). `--purge-jobs` y `GITIGNORE` existen (`cli.py` 24, 413).
- `checks.sh` tiene `--fast` y `--full`. Hay exactamente 21 tests en `test_factory.py`. `selftest` corre `test_factory.py` completo y existe `gen_agents.py --check`. `pyproject` fuerza solo `factory`, `agents` y `skills`, así que `bench/` queda fuera.
- Existen `norm`, `under` y `deny` en `guard.py`, y `integrity_ok`, `lock_conflicts`, `job_env`, `alloc_slot` y `git_identity_args` en `job.py`. La comprobación de árbol sucio de `do_merge` en `job.py` 1264 existe y excluye `factory/backlog.md`.
- Los archivos marcados Create (`bench/*`, `spendlog.py`) hoy no existen, como corresponde.

### Major

**M1. `Factory.__init__` rompe todos los tests al agregar `spendlog.py`** (líneas 659-672, 614).
- `test_factory.py` línea 135 copia solo `("job.py", "job", "guard.py")` al `factory/bin` temporal. Cuando `job.py` y `run.py` importen `spendlog`, fallan los 21 tests. `drive_run()` también necesita copiar `run.py` y `spendlog.py`.
- Línea 672 dice "(los 21 tests actuales deben seguir pasando sin cambios)", pero este cambio no se declara ni se programa en ningún PR.
- Hay que indicar que se amplía la lista de copia en PR 2, y cómo `job.py` importa `spendlog` (por ejemplo `import spendlog` desde el directorio del script, que también funciona con `import job as jobmod` en las pruebas de paridad).

**M2. `test_guard_hook` existente choca con la sección del guard** (línea 642, 281).
- `test_guard_hook` (`test_factory.py` 478-505) espera exit 2 para `hook(None, "Write", jd/"job.json")` y para un `Bash` `echo x > .../job.json` sin agente. El guard actual deniega escrituras de archivos de estado a todos (`STATE_RE`, `WRITE_CMD_RE`, `SCRIPT_OWNED`).
- La sección 5 (línea 281) dice que sin señal `FACTORY_AGENT` o `agent_type` "el guard actúa como hoy". La línea 642 nunca dice que las reglas de archivos de estado para sesiones no identificadas se conservan, ni que el caso solo con `agent_type` no cambia.
- `test_guard_hook` no fija `FACTORY_AGENT`, así que el plan debe confirmar que `agent_type` solo sigue identificando al agente.

**M3. Los perfiles de implementadores contradicen la nueva lista de Bash** (línea 710).
- `agents/claude/{backend,data-ml,infra-devops,interface,qa-test}-implementer.md` línea 27 dice "Verifica con el `verification_cmd` de la tarea o `bash factory/checks.sh --fast`".
- `verification_cmd` es shell arbitrario, y la nueva lista (`bash factory/checks.sh --fast`, `git ...`) lo denegará.
- El plan solo añade una sección. No dice quitar o reescribir la línea 27, así que el agente recibe la orden de ejecutar algo que el guard bloquea.

**M4. `parse_args` omite `--check` y `--canary`** (línea 630, fila 4 línea 590, `job doctor --canary`).
- Hoy `parse_args` acepta solo `--file`, `--risk` y `--surfaces` como banderas con valor, y `cmd_doctor(_args)` ignora sus args. Sin una bandera `--check` declarada, `autonomy` se parsearía como id de job.
- La fila 3 pone `parse_args` en PR 3, pero `--check` llega en PR 4. Las filas 5 y 6 agregan `regate`, `canary` y `why` sin listar `COMMANDS`, `USAGE` ni `parse_args`.
- `parse_args` línea 1641 exige id de job solo para una lista fija de comandos. `why` y `regate` deben añadirse, o `args["id"]` lanza `KeyError`.

**M5. `main()` atrapa `NeedsHuman` de `cmd_gate` y estaciona fuera del candado** (línea 631).
- `cmd_gate` (`job.py` 1497-1505) corre `run_gate` dentro de `with factory_lock()`. Una excepción que sube a `main()` sale primero del `with`, así que `park_human` correría sin candado. Escribe `job.json`, etiquetas y `needs-human.md` mientras un `tick-all` puede estar corriendo.
- El plan debe decir que se atrape dentro de `cmd_gate` bajo el candado, o que se vuelva a tomar.

**M6. La frontera de archivos no cumple el estándar** (líneas 584-595, 587, 595, 597, 712).
- Los archivos escritos a mano usan globs: `agents/claude/*.md`, `agents/opencode/*.md` y `bench/golden/**`. El estándar permite globs solo para salida generada con nombres desconocidos.
- La sección 15 toca solo perfiles de implementador y revisor (5 + 4 = 9 archivos por harness). El glob cubriría también intake, spec-writer y approver.
- Se piden rutas exactas. `agents/{codex,antigravity,pi}/` son generados, pero sus nombres son conocidos (12 cada uno).
- La línea 597 y la sección 16 dicen que README y SKILL se actualizan en "PR 2 a 9", pero las filas 2-8 no los listan.
- La sección 14 toca `tests/test_installer.py` en PR 1, 2 y 8. Las filas 1 y 2 lo omiten, aunque la prueba de la fila 2 dice "instalador" y la fila 1 agrega una prueba del fragmento.
- La sección 11 lista `bench/golden/**` y `bench/run.py`, mientras la fila 9 lista `bench/smoke_harness.py` como "(otros harnesses)", que es Modify. La tabla no marca Create o Modify por ruta; solo lo hacen los encabezados de sección.

**M7. Mapeo de etiquetas de `render_checks` incompleto** (línea 695, `detect.py` 60-70).
- El plan mapea `Lint & format`, `Typecheck`, `Unit`, `Tests` e `Integration`. Los stacks Node, Go y Rust emiten la etiqueta `Lint` (`detect.py` líneas 61, 69, 75) y no hay mapeo para ella.
- "stack desconocido... (sin devolver `None`)" no dice qué devuelve `detect()`, que hoy devuelve `None` en la línea 88, y `cli.init` sale con `None` (`cli.py` 374-376).
- La forma del dict (`stack`, `bootstrap`, `holdout`, `fast`, `full_only`, `project`, `mode`) que leen `render_checks` y `apply_config` no está especificada.

**M8. El candado compartido y los defaults no están diseñados** (líneas 614, 620, 607, 634).
- `spendlog` "toma `factory/spend.lock` con el mismo candado portable que `factory_lock`". `factory_lock` (`job.py` 111-130) es un gestor de contexto atado a `JOBS/.lock`, con `LOCK_EX` bloqueante y sin timeout.
- No se dice si se copia el código flock/msvcrt o se extrae un ayudante compartido. Es una oportunidad de reutilización y una decisión de diseño abierta.
- El timeout de 10 segundos en Unix tampoco se especifica. Requiere sondeo con `LOCK_NB`, y "los comandos humanos" no se enumeran.
- `load_safety()` con defaults vive en `job.py`, pero `run.py` ("lee safety del config.json que ya parsea") y `guard.py` ("falla cerrada no depende de safety") también necesitan los defaults. No se dice dónde vive la tabla única.

**M9. Orden de PR incorrecto para la precondición de autonomía** (filas 4 y 5, líneas 590-591, 608).
- La fila 4 (PR 4) agrega `doctor --check autonomy`. La sección 4 dice que exige `checks.sh` con `fstep` y sin marcador de plantilla, pero ambos existen solo tras PR 5, y PR 5 se declara dependiente de PR 4.
- En PR 4, `autonomous` puede arrancar sin la protección contra gate vacío, lo que anula su propósito. También rompe la regla de fase "estable y probable".
- La fila 7 depende de PR 4, pero el contenido de su `review.md` necesita `steps`, `counts`, `canary` y `holdout` de `gate.json`, que llegan en PR 5.
- La fila 2 dice "nada" como dependencia, pero sus pruebas necesitan el consumidor de `FACTORY_AGENT` de PR 1.

### Nit

- **N1. Constante muerta en `job.py`** (fila 1 línea 587, sección 3). `SCRIPT_OWNED` en `job.py` (línea 29) no se lee nunca. Solo `guard.py` línea 105 usa su propia copia, que tiene `merge.md` donde la de `job.py` no. La sección 3 no tiene viñeta de `SCRIPT_OWNED`, y la sección 4 (línea 642) no lista los añadidos (`errors.log`, `review.md`, `guard.log`, `costs.jsonl`). Declarar los añadidos reales, o quitar la edición de `job.py`.
- **N2. Sitio de llamada de `write_review_md` sin nombrar** (línea 628). La transición a `approve` ocurre en `step()` (`job.py` 1143), que no figura entre las funciones modificadas.
- **N3. Llamada en Windows desde `run.py`** (línea 608). `run.py` usa `sys.executable job.py` para `tick-all`, pero el plan dice que invoca `factory/bin/job doctor --check autonomy`, que es un wrapper bash (necesita bash en Windows). Usar `sys.executable BIN/"job.py" doctor --check autonomy`.
- **N4. Cambio de `preflight.sh` innecesario** (línea 715). `skills/software-factory/scripts/preflight.sh` es un `exec factory/bin/job doctor` desnudo, así que la advertencia de `safety` o `fstep` corresponde a `cmd_doctor`.
- **N5. Forma del paso de CI** (línea 720). El plan dice "un paso `python bench/test_guard.py`". Los pasos existentes usan `uv run --no-project python ...` (`selftest.yml` 30, 32).
- **N6. Desinstalar deja archivos** (líneas 700, 561). `--purge-jobs` borra solo `spend.jsonl`. `spend.lock`, `canary.json`, `config.json.bak` y `checks.sh.bak` quedan en `factory/` y no están en el manifiesto. Además, como el instalador conserva `Bash(git:*)` existente (`cli.py` 219), el cambio del fragmento solo afecta instalaciones nuevas (la sección 5 lo reconoce). El plan detallado debe agregar la advertencia de doctor al trabajo de `cmd_doctor` del PR 1, que hoy no lista ningún cambio de `cmd_doctor`.

---

## 3. egm-style (0 Blocker, 8 Major, 18 Nit)

### Major

1. **Líneas 588 y 590, columna "Depende de".** La línea 588 dice "nada (el guard solo protege cuando PR 1 y PR 2 están dentro)": una celda de dependencia que dice "nada" y a la vez declara un acoplamiento se contradice. La línea 590 pone PR 4 dependiente de PR 2, pero la línea 608 hace que `run.py` llame a `job doctor --check autonomy`, y la tabla no dice si ese comando existe tras PR 2 o solo tras PR 4. Mover la salvedad a una nota bajo la tabla o declarar el orden real ("PR 1 y PR 2 se publican juntos").
2. **Línea 591, "PR 4 (precondición de `fstep`)".** El paréntesis no dice qué aporta PR 4 a `fstep`. Reescribir nombrando la precondición concreta.
3. **Línea 597 frente a 595 y 712-716.** La línea 597 dice "Cada PR actualiza `README.md` y `SKILL.md` solo en lo que agrega", pero la tabla (587-594) no lista esos archivos para PR 1-8. La sección 16 (línea 712) dice "PR 2 a 9". Alinear.
4. **Línea 672, "los 21 tests actuales deben seguir pasando sin cambios".** Afirmación sobre comportamiento existente sin evidencia; el mismo número aparece en la línea 725 ("los 21 actuales") y queda desactualizado al cambiar los tests. Decir "los tests existentes de `test_factory.py`" o citar el comando que los cuenta.
5. **Línea 729, criterio de las tareas doradas.** "las dos normales terminan en `merged` (la de auth, en `needs-human` con `parked_kind="approval"`)": el paréntesis hace que una de las "dos normales" no termine en `merged`. Reescribir como "01 termina en `merged`; 02 en `needs-human` con `parked_kind="approval"`".
6. **Línea 690, "una o dos veces cada una (el número lo da `--runs`, por defecto 1)".** "Una o dos" choca con un parámetro `--runs` libre. Decir "`--runs N`, por defecto 1".
7. **Línea 731, criterio 1.** Lista los casos de gate vacío como "sin `fstep`, con marcador, sin tests, conteo 0, conteo `unknown` sin canario", mientras la línea 666 lista "solo lint y typecheck sin canario" y no incluye "sin tests". Las listas difieren y el criterio no se mapea a las pruebas que dice verificar.
8. **Línea 732, criterio 2.** "ningún job ... supera su tope por job más la suma de las estimaciones de una oleada": "oleada" no se define en esta sección y la fórmula del tope es difícil de leer. Definirla o remitir a la sección que lo hace.

### Nit

9. **Mezcla de idiomas.** Los encabezados están en inglés ("Target Files to Create/Modify", "Proposed Changes", "Type / Scope", "Verification Plan") y el cuerpo en español. Elegir un idioma para los encabezados. "Criterios por dolor" (línea 730) usa "dolor" de forma informal; "Criterios por problema" es más preciso.
10. **Línea 605, "se documenta".** Voz pasiva sin destino. Decir dónde (README o SKILL.md). Aplica también a la línea 597.
11. **Línea 606, "costo estimado desde `safety.budget.unmeasured_usd_per_spawn`".** Elíptico. Usar "calculado a partir de".
12. **Línea 609, "Sin cambios en `build_cmd`."** Afirmación negativa sin decisión asociada. Quitarla o conservarla solo si los revisores necesitan la confirmación.
13. **Línea 619, "(cada cambio está en el PR de la tabla)".** Vago. Las viñetas de 620-636 no declaran su PR; añadir una etiqueta de PR por viñeta, como en las líneas 601 y 644.
14. **Línea 620 y línea 672.** La regla "toda comprobación nueva lo consulta y no hace nada si es `None`" aparece dos veces. Conservar una.
15. **Líneas 621-634.** Los números de línea como "(888)", "(928)", "(726)", "(801)", "(346)", "(1386)", "(1228)", "(1624)", "(1662)", "(984)", "(1296)", "(1461)", "(1529)" dependen de una versión de archivo no declarada y quedan obsoletos tras editar `job.py` en PR 2. Nombrar el commit base o quitarlos y dejar los nombres de función. (Nota: el revisor codebase-details verificó que hoy todos coinciden con el código.)
16. **Líneas 614-615.** "con una sola escritura" y "con el mismo candado portable que `factory_lock` (flock o msvcrt)": razonamiento redundante. Dejar solo el detalle del candado o indicar qué garantía da cada uno.
17. **Líneas 641-642.** Una sola oración de unas 90 palabras con cláusulas unidas por punto y coma. Dividir en viñetas como en otras secciones.
18. **Línea 652, "ya existen".** Decir "ya están en el fragmento".
19. **Línea 662.** "Casos nuevos, todos sin costo real" es redundante con "agentes ... falsos" de la línea 661. Quitar uno.
20. **Líneas 665 y 666.** Viñetas únicas de más de 100 palabras con listas de 8-14 casos separados por punto y coma. Pasar a subviñetas o tabla.
21. **Línea 685 y línea 733.** "los 24 casos agrupados en la sección 9": el número 24 se repite y puede divergir de `guard_cases.json`. Preferir "los casos de la sección 9" en un solo lugar.
22. **Línea 702 y tabla.** Dice "PR 1, 2 y 8" para `tests/test_installer.py`, pero la tabla lo lista solo en PR 8 (línea 594), y la prueba de fusión de ajustes (línea 652) pertenece a PR 1. Añadirlo a las filas de PR 1 y PR 2.
23. **Línea 710.** "escríbelo en tu artefacto como bloqueo" es ambiguo. Decir "regístralo como bloqueo en tu artefacto".
24. **Línea 725.** "el selftest ejecuta `test_factory.py` completo, no una lista" justifica sin decisión del lector. Ajustar o quitar si solo repite la nota anterior.
25. **Línea 728.** "el repo no tiene un requisito de cobertura hoy": afirmación sobre el estado existente sin cita de configuración o CI. Añadir referencia o quitarla y conservar el criterio.
26. **Línea 738.** "*Drafted with EGM*" es un pie de herramienta, no contenido del documento. Quitarlo o moverlo al front matter.

---

## Resumen de solapes entre revisores

- Orden PR 4 / PR 5 y precondición `fstep`: readiness M2, codebase M9, style M1-M2.
- `parse_args`, `COMMANDS`, `USAGE`, `--check`, `--canary`: readiness M1, codebase M4.
- Globs y rutas inexactas en la frontera de archivos, README/SKILL fuera de la tabla, `tests/test_installer.py` omitido: readiness M9 y N2, codebase M6, style 3 y 22.
- `SCRIPT_OWNED` sin viñeta: readiness B2, codebase N1.
- Etiqueta `Lint` sin mapear: readiness M7, codebase M7.
- Defaults de `safety` duplicados (`job.py`, `run.py`, `guard.py`): readiness M5 y M6, codebase M8.
