# Informe de Revisión Zoom Out (Etapa 5)

**Target:** `docs/designs/factory-trustworthy.md` (líneas 1-739)

## Estado de los revisores

| Revisor | Estado |
| --- | --- |
| `egm-zoom-out` | completed |
| `egm-inventive-catalyst` | completed |

---

## 1. egm-zoom-out

**Veredicto:** el contexto es suficiente (Overview, Problem, Goals), pero el diseño no pasa el estándar de simplicidad: reúne nueve piezas con maquinaria especulativa. 2 Blocker, 6 Major, 3 Nit. Nota: el revisor contrastó contra `job.py` y `run.py`; no leyó `guard.py`, `detect.py`, `cli.py` ni `concepts_brief.md`.

### Blocker

**Z1. Nueve piezas y 10 PRs en un solo diseño (líneas 22, 504-508, 584-595)**
- Cita: "El documento cubre las nueve piezas en un solo diseño."
- Cita (alternativa R): "Rejected by author: un solo documento con las nueve piezas. El riesgo declarado es que G7 y G8 se diseñen antes de tener los datos del PR 0".
- El propio autor admite diseñar G7 (banco) y G8 (`init` universal) sin los datos del PR 0, lo cual es diseño especulativo. "Comparten claves" se resuelve con un contrato de claves de una página.
- Recomendación: limitar este documento a G1 (gate vacía), G3 y G4 (tope por job y timeout), G5 (guard fail-closed) y G6 (bug de `done`). G7, G8 y G9 pasan a diseños posteriores condicionados al PR 0.

**Z2. Lista de permitidos de Bash = parser de shell propio que el documento declara no-sandbox (líneas 279, 287-291, 390)**
- Cita: "No es un sandbox: un comando permitido (`bash factory/checks.sh --fast`, `git commit`) ejecuta código del repo (tests, hooks de git) que puede hacer cualquier cosa."
- Se propone `shlex`, 4 reglas, `realpath`, lista de opciones de git denegadas y 24 casos adversariales, pese a que su modelo de amenaza dice que no impide el daño.
- La alternativa I (permisos nativos del harness) se rechaza sin verificar: "depende de cómo Claude Code compara comandos compuestos, sin verificar". Ese es justo el experimento barato del PR 0.
- La regla 3 admite `"*"` al final: con `git add *` y `git commit -m *` se reabre la superficie de hooks de git.
- Recomendación: decidir tras el PR 0. Alternativa mínima: denegar Bash por defecto, con excepción por igualdad de argv para `bash factory/checks.sh --fast` y git de lectura.

### Major

**Z3. Doble libro de gasto (líneas 212, 219-226, 432-442, 492-496, 611-614)**
- Cita: "`spendlog.py`, un módulo pequeño nuevo… Define `append(entry)` y `read_since(ts)` y toma `factory/spend.lock`".
- `run.py` ya escribe `costs.jsonl` por job (líneas 70-73) y `cmd_summary` ya lo lee (línea 1464). `prices_usd_per_1m_tokens` está sin usar en `config.json:40`.
- Los topes de día y semana, el libro central, las entradas `raise` y `--scope day|week` son escala especulativa; subir un tope global "no reanuda" a los demás jobs (línea 223).
- Recomendación: G3 solo por job sobre `costs.jsonl`; reutilizar `factory_lock` en vez de un candado portable nuevo. Las alternativas F, G y P pierden objeto.

**Z4. Estimación de costo no medido por alias de modelo (líneas 57, 185, 211, 534-538)**
- Cita: "`usd` igual a `safety.budget.unmeasured_usd_per_spawn[<alias del modelo>]`".
- Los valores no están medidos ("Los números no salen de una medición"), y se añaden `measured`, `estimated` y compatibilidad con líneas viejas sobre cifras inventadas.
- Recomendación: un escalar único, o un tope de número de spawns por job para harnesses sin costo.

**Z5. Aprobación atada al diff con `patch_id` (líneas 131-137, 270-275, 528-532)**
- Cita: "`patch_id` como `git patch-id --stable` del diff entre `merge-base` y `HEAD`, más un hash de la lista ordenada de archivos cambiados".
- El bug real (líneas 34-36) es que `do_merge` sobrescribe `gate.sha`. El arreglo mínimo es no sobrescribirlo y re-estacionar si `HEAD` difiere del aprobado.
- La alternativa V descarta `HEAD` por un bucle de re-aprobación entre jobs paralelos, que es ergonomía y no seguridad. No se aclara por qué `integrity_ok` ya no basta.

**Z6. Gate vacía: canario + `fstep` + tabla de regex por runner + marcador de plantilla (líneas 231-263, 486-490)**
- Cita: "pytest: `(\d+) passed`… `go test`: se ejecuta con `-json`… `cargo test`: `test result: ok\. (\d+) passed`".
- Tres mecanismos solapados para el mismo hueco. El conteo por regex es lo frágil (se admite `unknown`), así que el canario es el mecanismo real.
- Recomendación: un solo mecanismo (canario, o `fstep` con conteo solo para pytest) y "no verificable" estaciona por defecto. La alternativa C descarta el canario con un argumento débil, porque el hash de `checks.sh` ya cubre el caso.

**Z7. Taxonomía de estados nueva y transiciones desde `needs-human` (líneas 105, 221, 256, 333-343, 456-460)**
- Cita: "Esto requiere transiciones nuevas de `needs-human` hacia las etapas `intake`, `spec`, `gate`, `review` y `approve`".
- `parked_kind` (siete valores), `parked_from`, y los comandos `raise-budget`, `resume`, `regate`, `canary` y `why`. La alternativa J rechaza una etapa nueva por "rompe el rollback", pero esto replica el efecto con más superficie.
- Para G6 basta `job why` de solo lectura; `resume`/`regate`/`raise-budget` pueden ser `job resume <id> [--raise-usd N]` o reutilizar `feedback`.
- `feedback` reinicia `rounds_used` y el diseño lo acepta: queda abierto un ciclo infinito con humano. Debe acotarse con un contador total, no delegarse al tope de gasto.

**Z8. Altitud: detalles de implementación en secciones de arquitectura (líneas 208, 270, 285, 289, 323-324, 331, 347-348, 601-637)**
- Cita: "POSIX: grupo propio con `start_new_session=True` y `os.killpg`. Windows: `creationflags=CREATE_NEW_PROCESS_GROUP` y `taskkill /F /T /PID`."
- También firmas (`launch(sp, template, root, dry, safety)`), campos TSV, regex, pasos de `update-ref` y números de línea de `job.py` ("`make_spawn` (888)", "`park_human` (928)", "`do_merge` (1228)") que el documento dice que "derivan" (línea 162).
- Pertenecen al PR; se desactualizan. Referir solo a nombres de función.

**Z9. Modo local: ff-only con `update-ref` y reintentos (líneas 315-326)**
- Cita: "`git update-ref refs/heads/<base> <after> <base_sha>`… el contador `merge_retries` del job (campo nuevo) se incrementa y a la tercera vez el job se estaciona."
- G9 es una funcionalidad nueva, no un arreglo de confiabilidad; ningún dolor del Problem motiva ff-only. Se paga complejidad de worktree activo/inactivo/sucio y una pregunta abierta de WSL. Diferir; `review.md` es una función de unas 10 líneas independiente.

### Nit

**Z10. Duplicación de reglas (líneas 241-246, 254-258, 267-269, 596, 111)**: la regla de gate vacía está en tres sitios; las precondiciones de `autonomous` se repiten. La ruta `../../concepts_brief.md` de la línea 111 resuelve a la raíz desde `docs/designs/`; verificar de todos modos.

**Z11. Preguntas abiertas mezcladas con decisiones tomadas (líneas 79-89)**: siete preguntas condicionan las secciones 5, 1 y 2, pero el documento fija detalles asumiendo la respuesta favorable. La línea 81 dice "Las tres primeras las resuelve el PR 0" mientras que la lista tiene cuatro del PR 0 (incluye "Hook en otros harnesses", que se resuelve en el PR 9). Reconciliar el conteo.

**Z12. Harnesses "experimentales" mantenidos (líneas 74, 313, 386)**: se declara que opencode, codex, antigravity y pi no son aptos para desatendido, y aun así se reserva trabajo (smoke por harness en PR 9, regeneración de perfiles en PR 1). Dejarlos fuera hasta tener evidencia.

**Recorte sugerido:** cuatro frentes: gate que puede fallar con un solo mecanismo; guard fail-closed con Bash denegado por defecto; timeout más tope por job; `done` más `job why`. El resto a documentos posteriores.

---

## 2. egm-inventive-catalyst (Mode: REVIEW)

Se detectaron falsos compromisos, por lo que no aplica la frase de "sin falso compromiso". El revisor leyó el documento completo (1-739) pero no los archivos baseline; los hallazgos salen del texto del diseño. No se encontraron Blocker.

### Major

**C1. El canario no demuestra que los tests puedan fallar (sección 3, líneas 244-251; garantía 1, línea 15)**
- Falso compromiso, cita: "un `fstep test true` o un repo con solo lint y typecheck pueden pasar, pero únicamente si se demostró que `checks.sh` falla ante código roto" (línea 246).
- El canario agrega un error de sintaxis que lint o typecheck atrapan primero. Bajo `set -euo pipefail` el script aborta y nunca ejecuta el paso `test`. Así `fstep lint ruff` más `fstep test true` obtiene un canario válido y levanta la condición 3 (línea 244) con un paso de tests vacuo.
- Resolución: Segmentación y Preliminary Action. En `FACTORY_CANARY=1`, `fstep` no aborta y registra el exit de cada paso en `$FACTORY_CHECKS_REPORT`. El canario pasa solo si falló al menos un paso `test`.
- Pasivos: un modo más en `fstep`, y el canario corre todos los pasos. Un error de sintaxis puede romper la recolección sin ejercitar la lógica: documentar que demuestra "el runner detecta código que no compila", no "los tests detectan regresiones".

**C2. `factory_lock` retenido durante toda la gate (sección 7, línea 348; mejoras futuras, línea 571)**
- Falso compromiso: se acepta que `factory_lock` se mantiene "durante todo `tick-all`, incluidos gates de hasta 1800 s", y que "`approve`, `feedback`, `reject`, `reply`, `create`, `raise-budget`, `resume` y `regate` esperan sin avisar" y fallan tras 10 s con "reintenta". La CUJ 2 (recuperación de presupuesto) puede bloquearse hasta 30 minutos y las gates se serializan.
- Resolución: Extracción con Intermediary (lease en `job.json`): `tick` marca la gate "en curso" con pid y hora y suelta el lock; ejecuta `checks.sh`; retoma el lock solo para escribir `gate.json` y la transición. Reutiliza el lease con pid y hora ya previsto para el archivo de lock.
- Pasivos: recuperación de leases huérfanos; definir qué gana si llega `approve` o `reject` durante la gate; estado más difícil de razonar.

**C3. El tope de gasto "se pasa en una oleada" aunque el reparto es serial (sección 1, línea 215; líneas 57, 387, 567)**
- Falso compromiso: "una oleada paralela puede pasarse (tanto como la suma de las estimaciones de esa oleada)". `budget_check` lee solo `costs.jsonl`, escrito al terminar, pero `make_spawn` se invoca secuencialmente bajo `factory_lock`, donde se puede reservar sin concurrencia.
- Resolución: Preliminary Action. `make_spawn` suma al gasto medido la estimación de cada spawn en vuelo o emitido en la oleada y la escribe en `budget_reserved_usd` de `job.json` (para día y semana, una línea `{"type":"reserve"}` en `spend.jsonl`). `run.py` la reemplaza por el costo real al terminar.
- Pasivos: reservas huérfanas si `run.py` muere (expiración o reconciliación al arrancar); reservas conservadoras estacionan jobs antes de tiempo; más contabilidad en `spendlog.py`.
- Nota de síntesis: esto choca con Z3 (recortar el libro central); si se adopta el recorte, la reserva queda solo en `job.json`.

**C4. Un solo `run.py` por convención y no por mecanismo (líneas 397, 556, 573; garantía 2, línea 16)**
- Falso compromiso: "Dos `run.py` a la vez duplican spawns y gasto... No soportado; `autonomous` no lo impide hoy". Contradice la garantía 2 en el escenario más probable (reinicio o segundo terminal).
- Resolución: Self-Service. `run.py` toma un lock exclusivo no bloqueante `factory/run.lock` con el mismo helper y sale con código 2 si está tomado; el SO lo libera al morir.
- Pasivos: locks heredados por hijos tras un crash; `flock` poco fiable en `/mnt/c` bajo WSL (riesgo ya marcado en la línea 396); no detecta un `run.py` en otro checkout.

**C5. Protección contra escrituras y `git push` depende del harness y del guard, no cubre el código del repo (sección 5, líneas 279, 313, 386, 391; alternativa S, 510-514)**
- Falso compromiso: se presenta como binario (sandbox completo o nada) cuando hay pasos intermedios baratos. Con `bash factory/checks.sh --fast` permitido, un test o un hook de git puede hacer `git push`, y cuatro harnesses sin hook quedan "experimentales".
- Resolución: Extracción y Beforehand Cushioning a nivel de git y entorno: quitar `GH_TOKEN`, `GITHUB_TOKEN` y `SSH_AUTH_SOCK` en `launch()` y fijar `GIT_CONFIG_GLOBAL=<archivo vacío>`; `core.hooksPath` propio con `pre-push` que rechaza todo y `pre-commit` que reutiliza `revert_paths`; `remote.origin.pushurl` a un destino inválido. Funciona igual en los cinco harnesses. No es un sandbox, pero permitiría ampliar la garantía 3 a "sin push".
- Pasivos: rompe flujos con red autenticada (lista blanca); no cubre `rm -rf` fuera del worktree; el agente puede reescribir `core.hooksPath` salvo que el guard lo bloquee (ya bloquea `-c`).
- Nota de síntesis: complementa a Z2 (reemplazar el parser por denegación por defecto).

### Nit

**C6. El aprobador LLM sin identidad de diff (sección 4, línea 275; riesgo, línea 393)**
- Cita: "el merge aprobado por el LLM de un diff que cambió tras integrar la base sigue sin aprobación humana, y es un riesgo aceptado".
- Resolución: Self-Service. Guardar `approver_patch_id` en el veredicto y devolver el job a `review` o `approve` si cambia tras integrar la base. Pasivos: un spawn extra por cambio de base, re-aprobaciones en cadena (acotadas por `merge_retries`). Nota: choca con Z5 si se recorta `patch_id`.

**C7. Estimación fija de costo no medido como constante (línea 180; riesgo, línea 388)**
- `{haiku: 0.25, sonnet: 1.0, opus: 3.0}` se recalibra a mano con datos del PR 0, aunque `costs.jsonl` ya recolecta `usd` medido de claude. Resolución: Dynamics, `max(configurado, p90 medido del mismo modelo y etapa)` con la constante como piso. Pasivos: comportamiento impredecible con pocos datos; un spawn caro aislado infla las estimaciones; solo sirve para el mismo modelo. Nota: choca con Z4 (simplificar a un escalar).

**C8. Topes diario y semanal no reanudan solos al cambiar la ventana (líneas 222-223, 568)**
- Cita: "subir el tope no los reanuda. Cada job se reanuda con `resume <id>`". El modo desatendido espera a una persona aunque la ventana se abra a las 00:00 UTC. Resolución: Self-Service, `tick` reanuda los jobs con `parked_kind="budget"` por día o semana cuando ya están bajo todos los topes, opcional (`safety.budget.auto_resume`). Pasivos: gasto simultáneo de todos los jobs; contradice la pausa humana de G3 para quien la quiera.

---

## Observación de síntesis

Los dos lentes tiran en direcciones opuestas en varios puntos: zoom-out pide recortar (topes día/semana, `patch_id`, estimación por modelo, parser de Bash) y el catalizador propone añadir mecanismo (reservas, `approver_patch_id`, p90 dinámico, auto-resume, hooks de git). Conviene resolver primero el alcance (Z1) y luego aplicar solo las propuestas del catalizador que sobrevivan al recorte. Las de C1, C4 y C5 son compatibles con el recorte porque refuerzan el núcleo (gate, guard, ejecución única).
