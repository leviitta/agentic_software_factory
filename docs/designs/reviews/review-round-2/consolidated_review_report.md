# Informe de revisión consolidado — ronda 2

**Documento:** `docs/designs/factory-trustworthy.md` (739 líneas, reescrito tras la ronda 1)
**Modo:** flujo completo sin pausas (etapas 5 → 6 → 7 → 8 → 9).
**Informes de la ronda 1:** archivados en `review-round-1/`. Los revisores de esta ronda no los leyeron.

## Veredicto

**Sigue sin estar listo para implementarse, pero la distancia es menor.** Hay 4 bloqueantes (eran 7), 18 mayores (eran 18) y unos 40 menores. Todos los revisores corrieron; no hay `Failed Reviewers`.

**Lo que se cerró desde la ronda 1** (ningún revisor lo volvió a señalar): las referencias a "decisión N, opción X"; la fecha; la sección de Riesgos y mitigaciones; el Glosario; la salida de una gate vacía (`VACUOUS`, `regate`); el costo no medido (ya no cuenta como cero); la contradicción 0/1 del orden de PRs en su forma original; las alternativas sin razón técnica en su mayoría; el tuteo; y los conteos de piezas.

**Lo que sigue abierto o apareció nuevo:**
- El canario puede aprobar `checks.sh` por la razón equivocada.
- El PR 0 y el guard no son ejecutables tal como están escritos.
- La lista de permitidos de Bash sigue siendo grande y `"*"` reabre los hooks de git.
- Las dependencias entre PRs siguen sin cerrar (ahora en otra forma: PR 1/2/4/5 y PR 5/7).
- Hay cambios en el código existente que romperían los 21 tests y no están planificados.

Las referencias a funciones y líneas del código se verificaron otra vez y coinciden con `job.py`.

## Informes de cada etapa

| Etapa | Archivo | Revisores |
| --- | --- | --- |
| 5. Zoom out inicial | `zoom_out_report.md` | egm-zoom-out, egm-inventive-catalyst |
| 6. Comprensión | `comprehension_report.md` | egm-comprehension |
| 7. Crítica | `critic_report.md` | egm-design, egm-structural, egm-style |
| 8. Zoom out intermedio | `intermediate_zoom_out_report.md` | egm-zoom-out |
| 9. Preparación para implementar | `implementation_readiness_report.md` | egm-implementation-readiness, egm-codebase-details, egm-style |

## 🔴 Bloqueantes

**B1. El canario puede aprobar `checks.sh` por la razón equivocada.**
*   Un worktree nuevo sin dependencias (`node_modules`, venv), un holdout ausente o un timeout también dan código distinto de cero, y el resultado se guarda por hash en `canary.json`: un falso positivo bendice `checks.sh` de forma permanente.
*   Además, el error de sintaxis que inyecta el canario lo atrapan lint o typecheck primero, y bajo `set -euo pipefail` el script aborta antes de ejecutar el paso de tests: `fstep lint` más `fstep test true` obtiene un canario válido, y la garantía "la gate puede fallar" queda en apariencia.
*   Corrección acordada entre los revisores: una **corrida de control** antes de la rota (la base sin romper, con el mismo bootstrap que la gate, debe salir 0); registrar código de salida y cola de salida en `canary.json`; especificar timeout. Queda como decisión del dueño si además se adopta un modo `FACTORY_CANARY` en `fstep` que no aborte (el zoom-out lo desaconseja por añadir mecanismo) o si se declara el límite: el canario demuestra "el runner detecta código que no compila", no "los tests detectan regresiones".

**B2. El arnés de humo del PR 0 no es ejecutable.** Faltan el prompt o tarea exacta, la línea de comando de claude, el modelo por harness, cómo apagar las seis integraciones, el formato y la ruta del archivo de `probe_hook.py` y cómo registrarlo como hook en el repo temporal. El tope de 0,50 USD no tiene mecanismo que lo haga cumplir: `--max-budget-usd` es una de las incógnitas del propio PR 0. El PR 0 condiciona todos los demás.

**B3. El cambio a `guard.py` y `SCRIPT_OWNED` no es ejecutable.** El PR 1 lista `job.py (SCRIPT_OWNED)` pero ninguna viñeta lo describe. Faltan el mapeo agente → rol con los nombres reales de `config.agents`, el formato de línea de `guard.log`, los mensajes de denegación y de dónde sale la "tarea actual" cuando el agente es un revisor o un implementador con varias tareas. Verificado en el código: `SCRIPT_OWNED` en `job.py` (línea 29) es una constante muerta que ningún código lee; solo se usa la copia de `guard.py`.

**B4. La lista de permitidos de Bash sigue sobredimensionada.** Tiene `shlex`, cuatro reglas, `realpath`, lista de opciones de git y 24 casos, bajo un modelo de amenaza que declara "no es un sandbox". El `"*"` final en `["git", "add", "*"]` y `["git", "commit", "-m", "*"]` permite `git add -f`, `git commit --amend` y `--no-verify`, y reabre los hooks de git. El mensaje de commit con `$` o que empieza con `-c` se deniega como falso positivo. El zoom-out recomienda denegar por defecto con argv exacto, sin `"*"` en `add` ni `commit`.

## 🟡 Mayores

**M1. Las dependencias entre PRs siguen sin cerrar.**
*   PR 4 hace que `doctor --check autonomy` exija `fstep` y el marcador de plantilla, que crea PR 5; y PR 5 "depende de PR 4 (precondición de `fstep`)": apunta al revés.
*   PR 1 usa `FACTORY_AGENT` y `FACTORY_JOB`, que propaga PR 2; PR 2 dice "Depende de: nada" y el guard solo protege cuando ambos están dentro.
*   PR 5 y PR 7 reescriben `do_merge` y PR 7 solo depende de PR 4.
*   El `review.md` de PR 7 necesita `steps`, `counts`, `canary` y `holdout`, que llegan en PR 5.
*   Ambos PR 1 y 2 editan `config.json` sin orden.

**M2. Alcance sin autoridad enlazada.** El Blocker de la ronda 1 (nueve piezas) baja a Major: la amplitud viene de decisiones del dueño en `concepts_brief.md`, pero el documento no las cita. G7 (banco) y G9 (modo local) no responden a ninguno de los cuatro dolores del Problem; hay que marcarlos como "entregados por decisión del dueño" y condicionar los PR 7 a 9 a los datos del PR 0. No dividir el documento salvo petición del dueño.

**M3. Cambios que romperían los 21 tests y no están planificados** (verificado contra el código):
*   `test_factory.py` línea 135 copia solo `job.py` y `guard.py` al `factory/bin` temporal; cuando `job.py` y `run.py` importen `spendlog.py`, fallan los 21 tests. `drive_run()` también necesita `run.py` y `spendlog.py`.
*   `test_guard_hook` (líneas 478-505) espera exit 2 para escrituras de archivos de estado sin agente identificado; la sección 5 dice "sin señal el guard actúa como hoy" pero no conserva esas reglas de forma explícita.
*   Los perfiles de implementadores (`agents/claude/*-implementer.md`, línea 27) ordenan ejecutar el `verification_cmd` de la tarea, que la nueva lista de Bash denegaría.

**M4. Comandos nuevos sin sitio en `parse_args`, `COMMANDS` y `USAGE`.** `--check autonomy` (doctor), `--canary`, `regate`, `canary`, `resume` y `why` no figuran en las filas de PR 5 y 6. `cmd_doctor(_args)` hoy ignora sus argumentos, y `parse_args` exige id de job solo para una lista fija de comandos: `why` y `regate` lanzarían `KeyError`.

**M5. `main()` estaciona fuera del candado.** `cmd_gate` ejecuta `run_gate` dentro de `with factory_lock()`; una `NeedsHuman` que sube a `main()` sale primero del `with`, así que `park_human` escribiría `job.json`, etiquetas y `needs-human.md` sin candado, mientras un `tick-all` puede estar corriendo. Hay que atraparla dentro de `cmd_gate`.

**M6. Defaults de `safety` y candado compartido sin diseño.** La tabla de valores por defecto vive en `job.py`, pero `run.py` y `guard.py` también la necesitan. Falta decidir si el candado de `spend.lock` copia el código de `factory_lock` o se extrae un ayudante compartido, y cómo se implementa el timeout de 10 s en Unix (requiere sondeo con `LOCK_NB`).

**M7. La identidad del guard falla abierta.** Si el PR 0 muestra que ni `agent_type` ni la herencia de `FACTORY_AGENT` funcionan, las garantías de falla cerrada desaparecen sin aviso. Hay que declarar la garantía 3 condicional al PR 0 y, mínimo, un caso de prueba con `FACTORY_AGENT` definido y `agent_type` ausente.

**M8. Garantías absolutas que exceden el diseño.** "Nunca fusiona un diff distinto al aprobado" frente a "un parche idéntico sobre una base distinta"; "no escribe fuera de su alcance" cuando el guard permite escribir en `factory/jobs/<id>/` y un comando permitido "puede hacer cualquier cosa"; `dual` descrito como harness con hook cuando opencode no lo tiene. `git patch-id` ignora espacios en blanco (un cambio solo de indentación en Python, YAML o Makefile conserva el identificador). Hay que acotar el texto o normalizar el hash. "Estimación conservadora" sin evidencia: usar "estimación fija configurable" y condicionar la garantía de gasto a la calibración del PR 0.

**M9. Gasto: libro doble sin orden ni recuperación.** `costs.jsonl` y `spend.jsonl` se escriben por separado; un fallo entre ambos las desincroniza. Hay que definir el orden, la fuente ganadora y qué hace `doctor` ante discrepancia. Zoom-out propone quitar el libro central y los topes día/semana, lo que contradice una decisión del dueño (decisión 2 y el comando `--scope`); no se aplica. Los topes de día y semana, y el aumento global que "no reanuda" a los demás jobs, siguen siendo ceremonia declarada.

**M10. "Atascado" frente a reintentos y ticks largos.** Dos timeouts de 1800 s suman 60 minutos y se marcan atascados con progreso real; `tick-all` corre gates en serie bajo `factory_lock` sin latido, y `run_max_idle_sec: 3600` puede disparar la salida 2. Medir desde el último spawn o inicio de gate, y exigir que `run_max_idle_sec` supere la suma de timeouts. La definición de "idle" y el seguimiento por job en `run.py` no están descritos.

**M11. Vocabulario de `parked_kind` inconsistente.** El Glosario lista "humano, lock, slot, presupuesto, error"; el resto del documento usa `approval`, `budget`, `gate-vacuous`, `conflict`, `security`, `escalate`, `error`, `lock`. Hace falta una lista cerrada, con lo que dispara cada valor, y una regla para `needs-info` (es una etapa, no un `parked_kind`).

**M12. Alternativas con rationales débiles.** N, P, L, Q, E, U y J reafirman la decisión sin trade-off; F y G se cancelan entre sí (el diseño adopta ambas, y su contra "dos fuentes" es M9). El prefijo "Rejected by author:" aparece 24 veces; varias son decisiones de diseño, no diseños rechazados.

**M13. Configuración: bloque en pseudo-YAML y reglas contradictorias sin `safety`.** El fence `text` mezcla marcadores (`{...}`, `<rol>`) mientras `config.json` es JSON; "sin tope" se escribe `null` y también "ausencia de `budget`". Sobre el comportamiento sin `safety`, el texto dice a la vez "conserva el comportamiento actual" y que el guard "corre siempre" y "deniega por defecto".

**M14. `autonomous` quita la aprobación humana basándose en nombres de directorio.** Código de auth en `src/users/session.py`, `lib/security/`, `oauth` o `identity` no se detecta. Mínimo según el zoom-out: `doctor` avisa y `autonomous` queda deshabilitado hasta que el dueño confirme las superficies `auth` y `payments`.

**M15. Especificaciones de implementación incompletas.**
*   `fstep`: sin código de shell; el conteo de eventos de `go test -json` en bash no es trivial; falta nota para `mktemp`, `grep -P` y `jq` en Windows y Python 3.9.
*   `render_checks`: no mapea la etiqueta `Lint` simple (Node, Go y Rust la emiten) y no dice qué devuelve `detect()`, que hoy devuelve `None`.
*   `run.py`: el esquema de `usage`, `is_error` y `measured` no está definido; la clave de `unmeasured_usd_per_spawn` sale de `sp["model"]` y el código registra `sp["model_id"]`; "idle" y el latido no tienen formato.
*   `spendlog.py` y `job.py`: sin firmas; formatos de marca de tiempo distintos (`%Y%m%dT%H%M%S` y `at` de `raise`); `CheckResult` sin tipo; `merge_retries` sin valor inicial.
*   Plan de pruebas: sin la interfaz del agente falso de `drive_run()`; sin tabla de los casos del guard.
*   Perfiles: `agents/claude/*.md`, `agents/opencode/*.md` y `agents/{codex,antigravity,pi}/` son globs sobre archivos con nombres conocidos; `gen_agents.py` quizá no lee la sección nueva y `--check` fallaría; intake, spec-writer y approver tienen listas permitidas distintas de las de implementadores y revisores.

**M16. Falta autocontención en tres puntos.** "Riesgo alto" se usa como disparador de la aprobación humana pero nadie dice quién lo asigna a un job ni dónde se guarda. Las tres numeraciones (G1-G9, secciones 1-9, PR 0-9) no tienen mapa y las referencias "sección 3" o "sección 5" son ambiguas. Funciones y campos del código usados sin definir (`tick`, `step`, `fail_round`, `rounds_used`, `park_human`, `alloc_slot`, `integrity_ok`, `gate.sha`, `validate_tasks`, `launch`). El zoom-out desaconseja definir los catorce símbolos y propone solo `SCRIPT_OWNED` y `fail_round`.

**M17. `costs.jsonl` heredado con `usd: null`.** "Se ignoran como estimadas" es ambiguo y choca con G3 ("nunca como cero"): hay que decir si cuentan como cero, como estimación o se excluyen, y su efecto en los topes.

**M18. Altitud y números de línea.** El Technical Plan y el Plan Detallado llevan `start_new_session`, `taskkill /F /T /PID`, regex y números de línea de `job.py` que el propio documento dice que "derivan". Pertenecen a los PRs. El documento cita líneas sin indicar commit; preferir nombres de función.

## 🟢 Menores

*   **N1.** Open Questions dice "Las tres primeras las resuelve el PR 0" y hay siete preguntas con PRs resolutores distintos; "PR 0" aparece en el Problem antes de definirse. Ordenar por el PR que bloquean y quitar la tarea (leer `Factory.drive`).
*   **N2.** Referencia a `consolidated_review_report.md` en la línea 4 y a `../../concepts_brief.md` en el Glosario: artefactos de proceso sin enlace; quitarlos o enlazarlos.
*   **N3.** Mezcla de idiomas en los encabezados (Overview, The Problem, Goals vs. Glosario, Riesgos y mitigaciones; "Risks & Mitigations" en el estándar); seudo-encabezados en negrita en las secciones 3 y 5; reglas horizontales irregulares; "Riesgos y mitigaciones" queda como H2 dentro del bloque de arquitectura.
*   **N4.** Capa 0 del banco: una línea sin línea en blanco que CommonMark lee como continuación de una viñeta; los 24 casos sin desglose verificable (que viva en `guard_cases.json`).
*   **N5.** Redacciones largas o con superlativos: oración de unas 90 palabras en el guard (PR 1), viñetas de más de 100 palabras en los casos de prueba, "el canario **pasa**" (mejor "aprobado"), "es un camino que el dueño eligió abrir", "se declara"/"se justifica" como relleno.
*   **N6.** Una salvedad ("salen de leer el código, no de ejecutarlo") repetida tres veces; reglas duplicadas (gate vacía en tres sitios, precondiciones de `autonomous`, WARN de `doctor`, `load_safety` en dos viñetas).
*   **N7.** Detalles: CUJ 3 dice "se estaciona por gate vacía" y G1 dice que no llega a `merging`; el criterio de las tareas doradas dice "las dos normales terminan en `merged`" y luego una termina en `needs-human`; `--runs N` sin rango; "criterios por dolor" informal; "una o dos veces cada una" frente a `--runs`; el criterio 2 usa "oleada" sin definirla en esa sección.
*   **N8.** G4, G5 y G7 sin CUJ; G2, G6 y G9 sin criterio de aceptación medible.
*   **N9.** `preflight.sh` es solo `exec factory/bin/job doctor`: la advertencia de `safety` o `fstep` corresponde a `cmd_doctor`, no al script. El paso de CI debe usar `uv run --no-project python` como los existentes. `run.py` debe invocar `sys.executable BIN/"job.py"` y no el wrapper bash. `spend.lock`, `canary.json` y los `.bak` quedan tras `uninstall --purge-jobs` fuera del manifiesto.
*   **N10.** `write_review_md` no nombra su sitio de llamada (`step()` en la transición a `approve`); `tests/test_installer.py` falta en las filas de PR 1 y 2; README y SKILL no figuran en las filas de PR 2 a 8.
*   **N11.** El pie "*Drafted with EGM*" es de herramienta, no del contenido; `fstep test echo "5 passed"` pasa (confía en la salida del comando); el objetivo de 100 ms por llamada del guard no está medido.

## Propuestas de la etapa 8 que no se deben aplicar

El zoom-out intermedio comparó lo que pedirían las etapas 6 y 7 con el alcance de los cuatro dolores y concluyó que **no se apliquen** estas propuestas, porque suman mecanismo o ya están como Future Improvements o Non-Goals: estimar por segundos y modelo (M3 de la crítica); reconciliación del doble libro (M6); confirmación interactiva en `init` (M8); modo `FACTORY_CANARY` (C1); lease de gate fuera de `factory_lock` (C2); reservas por oleada (C3); retirar `GH_TOKEN` y fijar `core.hooksPath` y `pushurl` (C5); `approver_patch_id` (C6); p90 dinámico de la estimación (C7); reanudación automática de topes (C8); el glosario de catorce funciones internas. Se aplican solo en su versión mínima: `patch-id` (no sobrescribir `gate.sha` y re-estacionar si el `HEAD` difiere, sin hash nuevo) y el candado exclusivo de `run.py` (C4, con el ayudante existente). Estas son recomendaciones del revisor, no decisiones; varias contradicen o confirman decisiones del dueño.

## Matriz de trazabilidad

Claves: `S5-Z#`, `S5-C#` (zoom-out y catalizador, etapa 5); `S6-#` (comprensión); `S7-D-B#/M#/N#`, `S7-ST-#`, `S7-SY-T#` (crítica); `S8-<id>` (zoom out intermedio, por el id que usa su informe); `S9-IR-B/M/N#`, `S9-CD-M/N#`, `S9-SY-#` (preparación).

| Ítem | Hallazgos de origen |
| --- | --- |
| B1 | S7-D-B1, S5-C1, S8-B1 |
| B2 | S9-IR-B1 |
| B3 | S9-IR-B2, S9-CD-N1 |
| B4 | S5-Z2, S8-Z2, S7-D-M4 |
| M1 | S9-IR-M2, S9-IR-M3, S9-IR-M4, S9-CD-M9, S9-SY-1, S9-SY-2, S6-2, S8-E6-2 |
| M2 | S5-Z1, S5-Z9, S5-Z12, S8-Z1 |
| M3 | S9-CD-M1, S9-CD-M2, S9-CD-M3 |
| M4 | S9-IR-M1, S9-CD-M4 |
| M5 | S9-CD-M5 |
| M6 | S9-IR-M5, S9-IR-M6, S9-CD-M8 |
| M7 | S7-D-M1, S7-SY-T4, S8-M1 |
| M8 | S7-SY-T1, S7-SY-T2, S7-SY-T3, S7-SY-T5, S7-D-M2, S7-D-M3, S8-M2 |
| M9 | S7-D-M6, S5-Z3, S5-Z4, S5-C3 |
| M10 | S7-D-M5, S8-M5 |
| M11 | S7-ST-S1, S7-SY-T8, S6-3 |
| M12 | S7-D-M7, S7-ST-S2 |
| M13 | S7-ST-S3, S7-SY-T6 |
| M14 | S7-D-M8 |
| M15 | S9-IR-M7, S9-IR-M8, S9-IR-M9, S9-CD-M6, S9-CD-M7, S9-IR-M5, S9-IR-M6 |
| M16 | S6-1, S6-4, S6-5, S6-7, S7-ST-nits |
| M17 | S7-SY-T7, S6-8 |
| M18 | S5-Z8, S9-SY-15, S6-10 |
| N1 | S6-6, S7-ST-nits, S7-D-N4, S5-Z11 |
| N2 | S6-11, S7-ST-nits, S7-SY-nits |
| N3 | S7-ST-nits, S7-ST-S4 |
| N4 | S7-ST-S4, S6-9, S9-SY-21 |
| N5 | S9-SY-17, S9-SY-20, S7-SY-nits |
| N6 | S5-Z10, S7-SY-nits |
| N7 | S9-SY-5, S9-SY-6, S9-SY-7, S9-SY-8, S7-SY-nits |
| N8 | S7-ST-nits, S7-D-N3 |
| N9 | S9-CD-N3, S9-CD-N4, S9-CD-N5, S9-CD-N6, S7-D-N8 |
| N10 | S9-CD-N2, S9-SY-22, S9-IR-N2 |
| N11 | S9-SY-26, S7-D-N2, S7-D-N6 |
| Propuestas que no se aplican | S8-resumen, S5-C2, S5-C5, S5-C6, S5-C7, S5-C8, S7-D-M3, S7-D-M6, S7-D-M8 |

## Decisiones que solo puede tomar el dueño

1.  **Bash del implementador.** Verificado en `job.py`: la gate ya hace `autocommit` (`run_gate` llama a `autocommit(job, ...)`, que ejecuta `git add -A` y `git commit` en el worktree). Por eso los implementadores no necesitan `git add` ni `git commit` en su lista, y quitarlos elimina de raíz el hueco del `"*"` y los hooks de git. ¿Se quitan, dejando solo `bash factory/checks.sh --fast` y `git status|diff|log|show`?
2.  **Alcance del canario (B1).** Además de la corrida de control, ¿se adopta un modo `FACTORY_CANARY` en `fstep` que no aborte al primer paso fallido (demuestra que algún paso `test` falla), o se declara el límite ("demuestra que el runner detecta código que no compila") y se mantiene `fstep` simple?
3.  **Identidad del diff aprobado (M8).** ¿Se normaliza el hash (por ejemplo, `git diff --binary` con espacios significativos) o se declara que un cambio solo de espacios en blanco no vuelve a pedir aprobación? El zoom-out propone el mínimo: no sobrescribir `gate.sha` y re-estacionar si el `HEAD` difiere.
4.  **Estimación de costo (M8, M9).** ¿Se mantiene la tabla por alias de modelo o se pasa a un escalar o a un tope de número de spawns para los harnesses sin costo? El zoom-out pide un escalar; el dueño ya eligió "estimación conservadora".
5.  **Retirar credenciales de push (C5).** ¿Se documenta como opción que `launch()` quite `GH_TOKEN`, `GITHUB_TOKEN` y `SSH_AUTH_SOCK` del entorno del hijo? Es una línea de código, funciona en los cinco harnesses y permite ampliar la garantía 3 a "sin push"; el zoom-out lo ve como ampliación de alcance contra un Non-Goal.

Con estas cinco respuestas, el resto son correcciones de especificación y redacción: cerrar las dependencias de PRs, planificar los cambios a los tests y a los perfiles, y completar los contratos de `run.py`, `spendlog.py` y `fstep`.
