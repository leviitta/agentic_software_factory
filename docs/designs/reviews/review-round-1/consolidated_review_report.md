# Informe de revisión consolidado

**Documento:** `docs/designs/factory-trustworthy.md` (534 líneas)
**Modo:** flujo completo sin pausas (etapas 5 → 6 → 7 → 8 → 9).
**Fecha de la revisión:** 2026-11-29.

## Veredicto

**No está listo para implementarse.** Hay 7 bloqueantes, 18 mayores y 10 menores. Ninguna etapa dejó revisores sin correr.

Lo que sí resiste: las referencias a funciones y líneas del código (`make_spawn` 888, `run_checks` 726, `run_gate` 801, `park_human` 928, `human_required` 346, `tick` 984, `do_merge` 1228, `cmd_approve` 1386, `cmd_doctor` 1529, `run.py:65`, `guard.py:72`) fueron verificadas contra el código real y coinciden. La única excepción es `tick`, citado en la línea 991 cuando la definición está en la 984.

Los cuatro problemas del documento ("The Problem") están bien identificados. Las objeciones están en tres sitios: el alcance es mayor que esos cuatro problemas, tres garantías que el Overview promete no se cumplen tal como están diseñadas, y el plan de implementación deja decisiones sin tomar.

## Informes de cada etapa

| Etapa | Archivo | Revisores |
| --- | --- | --- |
| 5. Zoom out inicial | `zoom_out_report.md` | egm-zoom-out, egm-inventive-catalyst |
| 6. Comprensión | `comprehension_report.md` | egm-comprehension |
| 7. Crítica | `critic_report.md` | egm-design, egm-structural, egm-style |
| 8. Zoom out intermedio | `intermediate_zoom_out_report.md` | egm-zoom-out |
| 9. Preparación para implementar | `implementation_readiness_report.md` | egm-implementation-readiness, egm-codebase-details, egm-style |

## 🔴 Bloqueantes

**B1. El alcance es mayor que los cuatro problemas.** Nueve objetivos, 16 grupos de archivos y 10 PRs. G9 (modo local con fast-forward y `review.md`) no responde a ninguno de los cuatro problemas; de G8 (`init` universal) solo se justifica `derive_surfaces` con respaldo cerrado y el aviso de `doctor`. El bench capa 2 es verificación, no resuelve ningún dolor, y depende de datos que aún no existen. Los revisores recomiendan un mínimo: PR 0, guard con falla cerrada, timeout y costo, tope por job y día, aprobación atada al sha, gate vacía con `unknown` como vacío, `done` corregido más `job why`, y `derive_surfaces` mínimo. **Decisión del dueño:** este punto contradice la elección de "un solo documento con las ocho piezas" (alternativa R); lo decide el dueño, no los revisores.

**B2. La detección de gate vacía admite `unknown` y se evade.** Un conteo `unknown` pasa la gate, así que `fstep test true` y cualquier runner fuera de la tabla (unittest, rspec, phpunit) no se detectan; es lo contrario de la garantía "una compuerta que haya demostrado poder fallar". Además no hay `fstep` literal ni regex por runner, y `go test` con `ok pkg [no tests to run]` derrota la condición del conteo cero. Tampoco se define qué pasa con `set -euo pipefail`, con `--fast` sin `FACTORY_CHECKS_REPORT`, ni con pytest que solo tiene tests omitidos.

**B3. El tope de gasto falla abierto.** "Los spawns de costo no medido no suman al tope": un spawn matado por timeout y los cuatro harnesses que no son claude cuentan como cero. El tope nunca dispara para ellos, lo que contradice el Overview ("no gasta más que un tope conocido") y G3 ("nunca como cero"). El documento admite además que el tope solo se evalúa entre spawns.

**B4. Las alternativas rechazadas no traen razón técnica y faltan alternativas esperables.** A, L y O se rechazan citando una secuencia, "el plan" o "el brief"; O es circular. Faltan: el tope nativo del harness, sandbox del sistema operativo o contenedor, protección de rama de GitHub contra `git push origin main`, y aprobación atada a `patch-id` o al árbol en vez del sha de commit.

**B5. La salida de una gate vacía no está definida.** Si el registro no es PASS, `cmd_approve` lo rechaza y solo quedan `feedback` (nueva ronda con costo) o `reject`. Si se marca PASS con `vacuous=true`, `approve` pasa de `needs-human` a `merging` y se salta `review` y `approve`: un humano que aprueba una gate vacía fusionaría código que nadie revisó. Y `park_human` lleva a `needs-human`, no a `gate`, como dice el texto.

**B6. La allowlist de Bash del guard no está especificada.** Faltan la sintaxis de patrones, las claves de rol, los valores iniciales, cómo se expanden los `commands.*` (que además no incluyen comandos de test ni lint), cómo se segmenta respetando comillas (`git commit -m "a; b"` es legítimo), cómo se validan rutas en argumentos como `-C`, `--git-dir` o `$VAR`, y cómo obtiene el guard el worktree desde `FACTORY_JOB`. El implementador y `git commit` ejecutan código del repo (conftest, hooks) que puede escribir o hacer push en cualquier lugar.

**B7. El orden de los PRs se contradice y no hay mapa PR → archivos.** El texto dice "los puntos 0 y 1 no dependen de nada" y después "los puntos 1 y 3 dependen de sus respuestas". El PR 0 verifica el hook leyendo `guard.log`, que nace en el PR 1; necesita `_common.py`, que pertenece al PR 9; y el tope de 0,50 USD choca con `FACTORY_BENCH_MAX_USD` de 5 por defecto. `job.py`, `test_factory.py`, `config.json`, `cli.py`, `SKILL.md` y `README.md` se tocan en varios PRs sin decir qué edición va en cada uno.

## 🟡 Mayores

**M1. `policy.autonomy: autonomous` quita la aprobación humana en auth y payments.** Contradice el Problema 1, no tiene un CUJ que lo pida, y detecta auth/payments por nombre de directorio, así que un fallo de detección es una fusión silenciosa. Opciones: quitarlo de la v1, o mantener la aprobación humana para auth/payments incluso en `autonomous`.

**M2. La aprobación atada al sha genera bucles en jobs paralelos.** Cada merge hermano mueve la base, cambia el `HEAD` y obliga a re-aprobar. Además `cmd_approve` ya llama a `integrity_ok`, que impone `HEAD == gate.sha`: parte del chequeo ya existe y debe reutilizarse. Faltan: de dónde leer el sha si el worktree ya no existe, y qué hace `cmd_approve` con un `human_approval` antiguo sin sha. La alternativa de atar la aprobación a `git patch-id` más el conjunto de archivos (con serialización de `merging`) se propone como solución.

**M3. Las garantías del Overview rebasan lo que se entrega.** "No escribe fuera de su alcance" (Overview, G5, CUJ 1) solo vale para claude y dual con `run.py`. G5 debe llevar el mismo calificativo que la sección 5 ("solo agentes de la fábrica"), y el tope debe declarar el margen de sobrepaso por oleada.

**M4. El presupuesto es mayor que el problema y tiene huecos.**
*   Excede el Problema 2: `spend.jsonl`, ventana semanal, `--scope`, `parked_from` y cinco transiciones nuevas.
*   Los aumentos diario y semanal no reanudan jobs, y `raise-budget <id> 0` re-estaciona si el tope diario sigue alcanzado; el orden de operaciones no se define. La ventana se reinicia sola y el job sigue estacionado hasta que vuelva un humano.
*   `cmd_raise_budget` omite `alloc_slot`, `gh_label` y `save_job`, que sí hacen `feedback` y `approve`.
*   El desglose "por etapa y agente" no tiene campo fuente: `costs.jsonl` no guarda `stage`.
*   Falta qué ocurre con jobs estacionados antes de la actualización, y con `parked_from` en `merging` o `gate`.

**M5. El modo local se contradice.** CUJ 4 dice "el job rebasa" y la sección 6 integra la base; un fast-forward con commits de merge de la base no da "historial lineal"; la sección 6 reintegra hasta tres veces sin pedir aprobación mientras CUJ 4 exige volver a pedirla; G9 dice que cada job deja `review.md` pero solo se escribe cuando `human_required` es verdadero. El contador de reintentos no tiene campo. El chequeo de limpieza actual excluye `factory/backlog.md`; si no se reutiliza, cada job de backlog deja al siguiente en conflicto.

**M6. El diagnóstico de atascos usa cinco mecanismos y no arregla el síntoma citado.** El síntoma del lock que ocupa un slot sigue sin arreglo propio. Quedan sin definir: el efecto de un timeout sobre `attempt` y `fail_round`; `parked_kind="error"` en una etapa activa (queda "estacionado", fuera de "atascado"); los jobs que esperan lock no tienen `parked_kind` (existe `lock_conflicts()` para reutilizar); `job why` sin tabla de "siguiente acción" por etapa; y `done` sin estructura de datos para el dueño del lock. La prueba de caracterización del bug de `done` está en el texto técnico pero no en la lista de pruebas.

**M7. `factory_lock` sigue bloqueando los comandos humanos.** `approve`, `feedback`, `reject` y `raise-budget` fallan tras 10 s hasta por 30 minutos de gate. Las entradas `raise` las escribe otro proceso, y el candado de hilos de `run.py` no las cubre; en `/mnt/c` la atomicidad del append no está garantizada. La ruta Windows ya espera unos 10 s con `msvcrt.LK_LOCK`, así que el cambio solo es para Unix; `reply` y `create` también toman el lock y no se listan.

**M8. Falta una sección de Riesgos y Mitigaciones.** El material está disperso (límites de la sección 1 y 3, riesgo de la allowlist, NFR). Faltan además: tope inmedible en cuatro harnesses, bypass del parser, bucle de aprobación, pérdida del libro con `uninstall --purge-jobs` y comportamiento de `/mnt/c` en WSL.

**M9. Referencias a cosas que el lector no puede ver.** "Decisión 1, opción A", "decisión 2, opción B" y "decisión 3, opción A" no existen en el documento (las alternativas van de A a R y la A es otra cosa). "El brief" y "la definición del brief" no se enlazan, aunque `concepts_brief.md` existe en el repo.

**M10. La configuración se describe de forma inconsistente.** El texto dice "un único bloque de primer nivel" y luego reparte `policy` y `safety`; dice que los valores por defecto son "el comportamiento actual" y la instalación nueva trae topes de 5/25/100 USD. Una config existente sin `safety` queda sin timeout, así que el bug de G4 persiste en toda instalación previa, y no hay ruta de actualización. `apply_config` no agrega `safety` a una config instalada. No se define si el guard con falla cerrada depende de `safety`, ni los valores por defecto de un bloque `safety` parcial. Falta agregar `policy.autonomy: "supervised"` al `config.json` que se entrega.

**M11. Términos y vocabulario sin definir.**
*   Sin definición: `holdout`, `surfaces`, `implementers`, `protected_paths`, `allowed_paths`, `validate_tasks`, `revert_paths`, `park_human`, `NeedsHuman`, `fail_round`, `rounds_used`, `dual`, `drive()`, `needs-info`, `gate.sha`, "oleada" y las seis integraciones.
*   Tres nombres para lo mismo: `kind`, `parked_kind` y `NeedsHuman(kind=...)`; "esperando", "estacionado" y "atascado".
*   Dos significados de "lock": el lock por job y `factory_lock`.
*   Dos numeraciones con la palabra "punto": el orden 0-9 y los archivos 1-16.

**M12. Altitud del documento y preguntas abiertas que condicionan lo decidido.** El plan lleva números de línea, `taskkill /F /T /PID`, `os.killpg`, cadencia del latido y secuencias de `update-ref`: eso pertenece a los PRs. Las preguntas abiertas sobre `agent_type`, `FACTORY_AGENT` y `--max-budget-usd` condicionan el guard y el tope, que ya están "decididos".

**M13. Lo que se pide de `run.py` no se puede implementar tal como está escrito.**
*   "`Popen` con `timeout`" no existe: el timeout va en `communicate(timeout=)` o `wait`, y hay que conservar el log tras matar el proceso (hoy se escribe después, en la línea 66).
*   El latido de 60 s choca con `t.join()` y "progreso" no se define.
*   `start_new_session` no existe en Windows, y hace que el grupo del agente ignore Ctrl-C en `run.py`.
*   `run.py` no tiene acceso a `doctor`: hay que elegir entre importar, invocar `job doctor` o duplicar.
*   `run.py` parsea `config.json` por su cuenta, y `launch()` no recibe `safety`.
*   `test_factory.py` nunca invoca `run.py` (`Factory.drive` llama a `job.py`); el plan no cambia la clase `Factory` para probarlo.

**M14. Cambios en `job.py` sin cubrir.** `cmd_gate` llama `run_gate` fuera de `tick`, y `main()` solo captura `Refused` y `NoSlot`: una `NeedsHuman` de la gate vacía escaparía como traza. `parse_args` solo reconoce `--file`, `--risk` y `--surfaces` y guarda solo `pos[0]`: faltan `--scope`, `--stuck` y el segundo posicional `usd`; además `status` exige un id y `cmd_status` imprime el `job.json` crudo.

**M15. `run_checks`, `run_gate` y `do_merge` no se coordinan.** `run_checks` devuelve `(ok, motivo, pasos)` pero `run_gate` debe escribir `holdout` y `vacuous`, y el estado de holdout se decide en `job.py:747-750`. `do_merge` trataría una gate vacía como fallo y entraría a `fail_round`, que la alternativa D rechaza. El caso en que la verificación de alcance falla no define `vacuous`. El holdout omitido solo se anota y no se actúa, aunque el Problema 1 lo lista como falla.

**M16. Los permisos se solapan.** `config.json` ya pasa `--allowedTools "Bash,..."` al runner de claude, de modo que el guard es la aplicación real y la allowlist del fragmento de settings colisiona con la sección 5 (`git add|commit`). Dos de los prefijos nuevos ya existen en el fragmento; solo los prefijos de git son nuevos. Las instalaciones previas conservan `Bash(git:*)`. El esquema de `usage` e `is_error` no está definido.

**M17. `init` universal.** "Directorios de código" no está definido; la forma de la salida debe calzar con `surfaces.<name>.{paths,reviewers}`; `pnpm-workspace.yaml` requiere YAML y `Cargo.toml` requiere TOML con CI en Python 3.9 (sin `tomllib`) y sin dependencia nueva autorizada; la "vista previa en forma de diff" aparece en el plan de archivos pero no en la sección 8.

**M18. Perfiles, bench y pruebas incompletos.** `agents/claude/*.md` y `agents/opencode/*.md` son globs sobre fuentes escritas a mano y el texto a agregar no se da; `bench/golden/` y `tasks/` son directorios sin archivos; "20 a 30 casos" deja la lista al implementador. Pruebas que faltan: lunes UTC de semana; `raise-budget` sobre un job no estacionado por presupuesto; `cmd_approve` con sha distinto de `gate.sha`; `do_merge` tras tres reintentos; los checks de `doctor`; el límite de 100 ms del guard; compatibilidad de `costs.jsonl` antiguo; latido y `run_max_idle_sec`; la ruta `parked_kind="error"`; el timeout del lock; la propagación de `FACTORY_AGENT` y `FACTORY_JOB`.

## 🟢 Menores

*   **N1.** La fecha del encabezado es "2026-11-30" y la revisión ocurre el 2026-11-29; los tres revisores de la etapa 7 lo señalaron.
*   **N2.** El documento tutea ("tu sesión normal") siendo impersonal; usar "el dueño" o "el usuario".
*   **N3.** Idioma mezclado: encabezados y etiquetas en inglés con cuerpo en español; "Rejected by author:" aparece 18 veces, y las alternativas L, M, N, P y Q son historia del proceso que podría acortarse.
*   **N4.** "Future Improvements" cuelga de "Non-Functional Requirements" como H3 y debería ser H2; los H3 numerados y sin numerar se mezclan.
*   **N5.** Conteos que no coinciden: "ocho piezas" frente a nueve objetivos; G7 dice "2-3 tareas doradas con tres trampas" y la sección 9 dice cinco tareas.
*   **N6.** La meta de 100 ms por llamada del guard no tiene medición y el arranque de Python en `/mnt/c` suele superarla; el umbral de `stuck_minutes` (60) se compara con segundos (1800) sin unificar unidades.
*   **N7.** Las citas de línea derivan con cada PR; preferir nombres de función. La referencia "ver el orden más abajo" apunta fuera del rango.
*   **N8.** Frases ilegibles o con superlativos sin prueba: la oración del guard (unas doce cláusulas), `cmd_raise_budget` en una sola viñeta de unas 100 palabras, "la única opción que mide…" (alternativa C), "nunca llega a `merging`".
*   **N9.** Detalles menores: `SCRIPT_OWNED` está duplicado en `job.py:29` y `guard.py:26` (`merge.md` solo está en el del guard); el encabezado de `checks.sh` generado no debe repetir el marcador de plantilla; los casos de symlink fallan en runners Windows sin privilegio; ventanas UTC pueden no coincidir con el día del dueño; dos `run.py` a la vez no están impedidos (sin pidfile).
*   **N10.** Candidatos de reutilización no mencionados en el plan: `integrity_ok`, `lock_conflicts`, `job_env` (ya exporta `FACTORY_JOB`), `alloc_slot`, `git_identity_args`, el chequeo de limpieza de `do_merge`, `detect._git`/`_git_info` y `under`/`deny`/`norm` de `guard.py`.

## Fuera de alcance según los revisores (decisión, no corrección)

Estas propuestas harían crecer el diseño sin cambiar los cuatro problemas. Los revisores recomiendan registrarlas en Future Improvements o como alternativas, no adoptarlas ahora: sandbox del sistema operativo en `launch()` con credenciales de push retiradas (en Windows el guard sigue siendo la única capa); reservas de peor caso del presupuesto; cola de merges con `patch-id`; lease para ejecutar la gate sin sostener `factory_lock`; endurecer el guard con `shlex` y listas de opciones por verbo; canario de comportamiento cacheado por hash de `checks.sh` (alternativa C, cuyo costo por `doctor` desaparece si se cachea; da un camino a `autonomous` a los repos solo lint y typecheck).

## Matriz de trazabilidad

Claves de las fuentes: `S5-ZO#` y `S5-CAT#` (informe de la etapa 5, zoom-out y catalizador); `S6-#` (comprensión); `S7-D-B#/M#/N#`, `S7-ST-#`, `S7-SY-#` (crítica: diseño, estructura, estilo); `S8-#` (zoom out intermedio); `S9-IR-B#/M#/N#`, `S9-CD-B#/M#/N#`, `S9-SY-#` (preparación: readiness, codebase, estilo).

| Ítem | Hallazgos de origen |
| --- | --- |
| B1 | S5-ZO1, S5-ZO8, S8-1, S8-3, S8-6, S8-7, S8-8 |
| B2 | S5-ZO2, S5-CAT2, S6-3, S7-D-M4, S9-IR-B3, S9-CD-M11 |
| B3 | S7-D-B2, S5-ZO4, S5-CAT1, S7-D-N4 |
| B4 | S7-D-B1, S7-ST-3, S7-ST-4, S7-SY-5, S6-2 |
| B5 | S9-CD-B1 |
| B6 | S9-IR-B2, S9-CD-M10, S7-D-M1, S5-ZO3 |
| B7 | S9-IR-B1, S9-CD-M1, S9-CD-M2, S9-SY-1, S9-SY-2, S6-1, S6-2 |
| M1 | S8-2, S7-D-M3, S6-4 |
| M2 | S7-D-M5, S5-CAT5, S9-IR-M8, S9-CD-M12 |
| M3 | S7-D-M2, S7-SY-2, S7-SY-3, S8-9, S5-ZO10 |
| M4 | S5-ZO4, S5-CAT4, S6-5, S9-IR-M7, S9-CD-M6, S9-CD-M7, S8-4 |
| M5 | S7-D-M6, S5-ZO8, S9-CD-N3, S8-1 |
| M6 | S5-ZO7, S7-D-M8, S8-6, S9-IR-M4, S9-IR-M5, S9-IR-M6, S9-CD-N4, S9-CD-N5, S6-6 |
| M7 | S7-D-M7, S5-CAT6, S9-CD-N2 |
| M8 | S7-D-M9, S7-ST-1 |
| M9 | S6-7, S6-2, S7-ST-2 |
| M10 | S7-D-M10, S7-ST-6, S7-SY-1, S9-IR-M1, S9-CD-M10 |
| M11 | S6-8, S6-15, S6-9, S7-SY-11, S9-SY-2 |
| M12 | S5-ZO5, S5-ZO6, S8-1, S7-D-N7 |
| M13 | S6-10, S7-D-N2, S9-IR-M2, S9-IR-M3, S9-CD-M8, S9-CD-M9, S9-CD-N7 |
| M14 | S9-CD-M4, S9-CD-M5 |
| M15 | S9-CD-M3, S7-D-M4 |
| M16 | S9-IR-M9, S9-CD-M10, S9-CD-N8, S9-IR-M14 |
| M17 | S9-IR-M10, S9-IR-M11 |
| M18 | S9-IR-M12, S9-IR-M15, S9-IR-M16, S9-CD-M2, S9-SY-5, S9-SY-6 |
| N1 | S7-D-N8, S7-ST-13, S7-SY-15, S5-ZO10 |
| N2 | S6-14, S7-SY-6 |
| N3 | S7-ST-9, S7-SY-14, S5-ZO10 |
| N4 | S7-ST-7, S7-ST-8 |
| N5 | S6-11, S7-ST-5 |
| N6 | S7-D-N1, S7-SY-4, S7-SY-11, S7-D-N5 |
| N7 | S6-16, S7-ST-12, S7-ST-14, S7-SY-17 |
| N8 | S7-SY-12, S9-SY-3, S9-SY-4, S9-SY-6, S9-SY-20 |
| N9 | S9-CD-N1, S9-IR-N1, S9-IR-N4, S7-D-N6 |
| N10 | S9-CD (candidatos de reutilización) |
| Fuera de alcance | S8-5, S5-CAT1, S5-CAT3, S5-CAT5, S5-CAT6, S7-D-M1, S7-D-B1 |

## Qué falta decidir

Solo el dueño puede cerrar estos puntos:
1.  **B1 / alcance:** ¿se recorta a un mínimo (y G8, G9 y el bench capa 2 pasan a otros documentos), o se mantiene un solo documento con las nueve piezas y se trabaja el resto de hallazgos sobre él?
2.  **B2:** ¿`unknown` cuenta como vacío (se estaciona el job) o se adopta el canario cacheado por hash de `checks.sh`?
3.  **B3:** ¿cómo se trata el costo no medido: estimación conservadora por spawn, tope por número de spawns y segundos, o restringir el tope y `autonomous` a claude?
4.  **M1:** ¿`autonomous` sale de la v1, o se mantiene la aprobación humana en auth y payments?
5.  **B6:** ¿se mantiene la allowlist por rol de Bash (y se especifica por completo), o se pasa a un conjunto fijo de comandos o a los permisos del propio harness?

Con esas cinco respuestas, el resto de hallazgos son correcciones de redacción y especificación.
