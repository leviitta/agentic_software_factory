# Piloto real de la Agentic Software Factory

*   **Author:** leviitta
*   **Status:** Proposed
*   **Date:** 2026-12-03

--------------------------------------------------------------------------------

## Overview

La Agentic Software Factory lleva un issue por intake, spec, implementación, gate de checks, revisión, aprobación y merge. Scripts en Python (no el LLM) controlan el estado, los reintentos, los candados y las rutas protegidas. El plan anterior («factory-trustworthy», PR 1–9) ya está implementado. Un banco con claude real dio 5/5 en 5 tareas doradas, a 1,92 USD, sobre un repo de juguete.

Este diseño define un piloto: correr entre 4 y 5 issues reales en `leviitta/ProyectoIS`, en una rama desechable, solo con claude, de uno en uno. Cada issue pasa por el modo `local` primero y por el modo `github` después. Un humano aprueba cada merge. El piloto mide la calidad del código y la etapa en que la fábrica falla, y decide con una regla escrita de antemano si se diseña un disparador autónomo.

**Solución propuesta.** Un protocolo escrito, una configuración dedicada al piloto y un PR previo a la fábrica que maneja el límite de Pro (G7). El protocolo fija antes de empezar la rúbrica de calidad, los criterios de parada y la regla de salida. Los resultados se guardan fuera de `factory/` y del banco anterior.

## The Problem

La fábrica nunca ha procesado un issue real ni ha tocado un repo que no sea de prueba. Lo único que se sabe viene de agentes falsos y de 5 tareas doradas, y las expectativas de esas tareas se ajustaron tras la primera corrida (ver Alternative B). No hay evidencia de que el código que produce sea bueno en un proyecto real.

El dueño quiere, en este orden: más calidad del código mergeado, y después más autonomía (conectar la fábrica a una plataforma que la active). Automatizar antes de medir la calidad automatizaría fallos que aún no se conocen.

El piloto tiene cuatro problemas que resolver antes de dar resultados comparables:

1.  **El límite de Pro no se detecta.** Los topes de gasto de la fábrica están en USD (`factory/config.json:321-326`) y con Claude Code Pro nunca saltan. `launch()` solo guarda `exit`, `is_error` y `stderr_tail` (`factory/bin/run.py:126-129`) y nada interpreta «usage limit». Cada spawn cuenta un intento (`factory/bin/job.py:1226-1230`) y `max_agent_retries` es 2. Tres fallos por cuota estacionan el job como `needs-human` con el motivo impreciso «no produjo contrato válido».
2.  **«Supervisado» no significa aprobación humana en cada merge.** `human_required()` solo exige humano con riesgo `high` o superficies auth/payments (`factory/bin/job.py:411-419`). En un repo de bajo riesgo, el LLM aprobador fusiona solo.
3.  **«Calidad» no tiene métrica.** La gate no detecta tests vacíos como `assert True` y no hay verificación posterior al merge.
4.  **La configuración instalada es una plantilla.** Con `concurrency: 2`, `harness: "dual"`, modelos `opus`, seis integraciones activas y `checks.sh` con la marca `FACTORY-TEMPLATE-UNCONFIGURED`, la fábrica estacionaría todos los jobs o consumiría la ventana de Pro con rapidez.

## Goals

*   **G1.** Correr entre 4 y 5 issues reales en `leviitta/ProyectoIS`, en una rama desechable, solo con claude, en secuencia (`concurrency: 1`), con aprobación humana en todo merge. El caso de control no cuenta como terminado, así que 3 o 4 de esos issues cuentan para la regla de salida.
*   **G2.** Pasar cada issue por `local` primero y por `github` después, partiendo ambas pasadas de la misma base (`git tag piloto-base`) y de ramas distintas.
*   **G3.** Definir antes de empezar la rúbrica de calidad, los criterios de parada y la regla de salida.
    *   **Issue «limpio»:** cumple las tres condiciones siguientes.
        *   **A (líneas):** el humano retocó como máximo el 20 % de las líneas del diff de la fábrica, o como máximo 5 líneas en total.
        *   **B (comportamiento):** 0 retoques que cambien la lógica y como máximo 2 de estilo o nombres, puntuados antes de ver el veredicto de los LLM.
        *   **C (tiempo):** corregir tomó menos del 30 % del tiempo estimado de escribir el cambio a mano, estimación anotada antes de ver el resultado.
    *   **Definiciones.** Una pasada está **terminada** cuando su job llegó a `merged` tras la aprobación humana. Un issue está **terminado** cuando sus dos pasadas (`local` y `github`) están terminadas, y es **limpio** cuando sus dos pasadas cumplen A, B y C. En A basta una de las dos medidas (20 % de las líneas o 5 líneas). El issue ambiguo es el caso de control: se espera que su job termine en `needs-info` sin llegar a `build` (acierto). Si llega a `build`, es un hallazgo de intake; se vuelve issue grave solo si llega a `merged`. El caso de control no cuenta como terminado ni entra en el cálculo de «limpio». **Merge roto:** después del merge, `factory/checks.sh --full` falla sobre la rama de la pasada (la gate corre antes del merge; esta corrida detecta lo que cambió entre la gate y el merge, como un conflicto con la base). **Archivo tocado fuera de lo pedido:** el diff incluye un archivo que no está en el alcance del job según el spec.
    *   **Para pasar a automatizar:** al menos 3 issues terminados (6 pasadas), ningún issue grave (merge roto o archivo tocado fuera de lo pedido) y al menos dos tercios de los issues **intentados** «limpios». Los issues intentados son todos los de la Fase 2 salvo el caso de control; uno estacionado, fallido o rechazado por el humano cuenta como no limpio. El cálculo es por issue, no por pasada. La regla usa solo lo medido hasta el merge; el seguimiento posterior (sección 4 del Technical Plan) es informativo y no entra en ella.
*   **G4.** Fecha de corte de 2 semanas. Si para entonces no hay 3 issues terminados, el piloto se cierra con lo que haya. Se detiene antes ante un issue grave. Un revert o retoque que aparezca en el seguimiento después del cierre se anota en `docs/piloto/` y reabre la decisión de automatizar.
*   **G5.** Registrar por issue y por modo (una pasada) una fila con: id del issue y del job, hash del merge, tipo de issue, modo, etapa y motivo de parada, rondas y spawns, USD medido y estimado por separado, veredicto de la rúbrica, líneas retocadas, tiempo humano, resultado de la mutación manual, revert sí o no, y sha de la fábrica.
*   **G6.** Permitir arreglar bugs de la fábrica durante el piloto, anotando el sha de la fábrica en la fila de cada issue. Los resultados de issues con shas distintos no se comparan sin aclararlo.
*   **G7.** Entregar el manejo del límite de Pro como un PR aparte a la fábrica, mergeado antes del primer issue del piloto.
*   **G8.** Cerrar con una tabla por issue y un registro corto de la decisión («pasar a automatizar / no») que alimente el siguiente diseño.

## Non-Goals

*   Probar codex, antigravity, pi u opencode con agentes reales.
*   Construir el disparador autónomo (webhook, cron o etiqueta automática) antes del piloto.
*   Escalera de confianza por superficie, merge en sombra automatizado y canario posterior al merge.
*   Partir `config.json` y fijar versiones de integraciones.
*   Instrumentación nueva en `factory/` o `software_factory/`: el piloto usa `costs.jsonl`, `spend.jsonl`, `guard.log`, `gate.json`, `decision.md`, `review.md`, `job summary`, `job why` y `job status --stuck`, más un registro manual.
*   Declarar conclusiones estadísticas. Los umbrales de G3 (20 %, 30 %, dos tercios) son criterios de decisión del dueño: con 4–5 issues y un solo evaluador el resultado se lee como cualitativo.
*   Mezclar el piloto con el banco de PR 9 ni guardar sus resultados en `docs/resultados-de-ejecucion/`.

## Open Questions

*   **¿Pasan los tests de ProyectoIS en base limpia en menos de 2 minutos?** Dependen de TensorFlow/Keras y de modelos `.keras` y `.pkl`. Nadie lo ha comprobado. Si no pasan, el piloto mediría estacionamientos de la gate y no merges.
*   **¿Qué emite `claude -p` al llegar al límite de Pro?** Nadie ha capturado el mensaje. De eso depende si el manejo del límite se resuelve con un procedimiento manual o con un cambio de código.
*   **¿Cuántos issues caben por ventana de 5 horas de Pro?** La estimación de los revisores (1–2 jobs por ventana con `sonnet`) es un supuesto. Con ambos modos por issue son 8–10 pasadas en 2 semanas, más la calibración.
*   **¿Qué 4–5 issues se crean en ProyectoIS?** El repo no tiene issues. La mezcla se fija por escrito antes de empezar: un bug con test reproducible, una feature chica, un refactor, un issue ambiguo que debe acabar en `needs-info` y, opcionalmente, uno que toque `app/core/security.py`.

## Technical Plan (Architecture)

El piloto tiene tres partes: una configuración dedicada, un cambio de código acotado para el límite de Pro (detección en `launch()` con `quota-hit`; ver Alternativas D y E) y un protocolo con su registro por issue. No se agregan etapas ni transiciones. Cambian `tick-all`, `resume`, `cmd_feedback`, `waits_for_human()`, `NEXT_ACTION` y el mensaje de error de `raise-budget` (solo cuando el job está en cuota); la gate y el guard no cambian.

**Referencias al código.** Las citas `archivo:línea` corresponden a `main` de la fábrica en el commit `5bf08d4` y pueden desplazarse; el nombre de la función basta para encontrarlas. Términos que el diseño usa:

| Término | Qué es |
|---|---|
| intake, gate, guard | Etapas y control de la fábrica: intake lee el issue y pide información si falta (`needs-info`); la gate corre `factory/checks.sh --full` sobre el cambio; el guard (`factory/bin/guard.py`) es un hook que bloquea escrituras fuera del alcance del agente y solo existe para claude. |
| `needs-human`, `needs-info` | Etapas de espera: la primera, a una persona; la segunda, a la respuesta del autor del issue. |
| spawn | Un lanzamiento de agente (`claude -p`) para una etapa de un job. |
| `tick`, `tick-all` | Un paso de la máquina de estados para un job, o para todos. `tick-all` devuelve los spawns pendientes y si ya no hay nada que hacer (`done`). |
| `launch()` | Función de `factory/bin/run.py` que ejecuta un spawn y escribe `costs.jsonl`. |
| `make_spawn()` | Función de `factory/bin/job.py` que cuenta el intento y arma el spawn. |
| `park_human()`, `parked_kind`, `parked_from` | Estaciona el job en `needs-human`; `parked_kind` guarda el motivo (`budget`, `lock`, `gate-vacuous`, ...) y `parked_from` la etapa a la que vuelve. |
| `alloc_slot()`, `transition()`, `factory_lock` | Asigna un puesto de concurrencia al job; cambia su etapa validando la máquina de estados; candado de archivo que serializa las escrituras de estado. |
| `Refused` | Excepción con la que `job.py` rechaza un comando inválido. |
| `rounds_used` | Rondas de reconstrucción que el job ha usado tras una gate o revisión fallida. |
| `NEXT_ACTION`, `waits_for_human()` | Tabla que `job why` usa para decir qué hacer según `parked_kind`; predicado que decide si un job solo espera a una persona. |
| `doctor`, `canary` | `job doctor` revisa la config; `job canary` comprueba que la gate puede fallar. |
| `costs.jsonl`, `spend.jsonl`, `guard.log`, `decision.md`, `review.md` | Gasto por spawn de un job; libro central de gasto; decisiones del guard; veredicto del aprobador; resumen para el humano en modo `local`. |
| `job summary`, `job why`, `job status --stuck` | Resumen de jobs; explicación de por qué un job espera; lista de jobs atascados. |
| banco, tareas doradas | Pruebas con agentes reales de `bench/` (PR 9) sobre un repo de juguete. |
| `factory-trustworthy` | Diseño anterior (`docs/designs/factory-trustworthy.md`) cuyos PR 1–9 ya están implementados. |

```text
 issue (pasada `local`: entrada en `factory/backlog.md`; pasada `github`: issue de GitHub con la etiqueta `factory`)
        │
        ▼
 run.py ──tick-all──▶ job.py (máquina de estados, único que escribe job.json)
   │                     │ make_spawn: cuenta el intento y devuelve el spawn
   │◀──── spawn ─────────┘
   ▼
 launch(): corre `claude -p`, guarda exit/stderr_tail en costs.jsonl
   │
   ├─ salida normal ──────────▶ siguiente tick
   └─ ¿stderr/salida coincide con safety.quota_patterns?   ◀── NUEVO
          sí: `job.py quota-hit <job> --output <clave>`  ──▶ job.py:
                 · devuelve el intento (spawns[key] -= 1; no toca rounds_used)
                 · estaciona el job: parked_kind="quota", parked_from=<etapa>
                 · escribe la hora de reinicio estimada en needs-human.md
              tick-all no crea jobs nuevos y no da `done`; al pasar la hora
              reanuda el job solo (`job resume <job>` lo fuerza a mano)

 Pasada 1: modo local  ──▶ rama factory/<id>, review.md, fast-forward (humano aprueba)
 Pasada 2: modo github ──▶ PR en la rama desechable, `gh pr merge` tras aprobación humana
 Ambas parten de `piloto-base` y de ramas distintas.
```

### 1. Configuración del piloto (sin código)

Cambios en `factory/config.json` del repo piloto, hechos con `software-factory init --write` y revisados a mano:

| Clave | Valor del piloto | Por qué |
|---|---|---|
| `concurrency` | `1` | Pro limita el paralelismo; un job a la vez permite atribuir cada fallo. |
| `harness` | `"claude"` | Evita el valor `dual`; `run.py` ya lo trata como claude. |
| modelos de `spec-writer`, `approver` e implementadores | `sonnet` | Es el modelo con el que corrió el banco 5/5 (`docs/resultados-de-ejecucion/README.md`). Se asume que consume menos ventana que `opus`; la Fase 1 lo mide. |
| `integrations.*` | todas `enabled: false`, incluido `headroom` | Reduce las causas posibles de un fallo. El piloto no mide las integraciones. |
| `safety.scrub_env` | `["GH_TOKEN","GITHUB_TOKEN","SSH_AUTH_SOCK"]` | `launch()` quita estas variables del entorno de los agentes (`factory/bin/run.py`), así que un test del repo no puede hacer push autenticado. El `gh` que corre `job.py` no pasa por `launch()` y las conserva. |
| `policy.autonomy` | `"supervised"` | El piloto no prueba el modo autónomo. |
| `policy.human_approval.risks` | `["low","medium","high"]` | `human_required()` compara `job.risk` con esta lista (`factory/bin/job.py:419`) y `risk` toma los valores `low`, `medium` y `high` (`job.py:31`). Con los tres, un humano aprueba todo merge. |
| `safety.budget.per_job_usd` | `2` | Los topes en USD no miden la cuota de Pro; sirven como alarma de un spawn desbocado. |
| `project`, `surfaces`, `protected_paths`, rutas de implementadores | las reales de ProyectoIS (`app/`, `tests/`, `app/core/security.py`) | Hoy son plantilla; con rutas ajenas `validate_tasks` rechaza casi todo. |
| `factory/checks.sh` | `uv run ruff`, `uv run pytest` sobre ProyectoIS | Con la marca `FACTORY-TEMPLATE-UNCONFIGURED` la fábrica estaciona todos los jobs. |

El cambio de código de la sección 2 (PR previo) no se activa hasta que `safety.quota_patterns` tenga al menos un patrón. Mientras esté vacío, la fábrica se comporta como hoy.

### 2. Manejo del límite de Pro, en un PR previo

**Este cambio se entrega como un PR aparte en `leviitta/agentic_software_factory`, que se mergea antes del primer issue del piloto.** Así el piloto corre sobre un sha de la fábrica ya fijado, y el cambio se revisa y se prueba sin mezclarse con el protocolo y los resultados.

*   **El PR trae:** el comando `quota-hit`, la aceptación de `parked_kind="quota"` en `resume`, la entrada `quota` en `NEXT_ACTION`, la detección en `launch()`, el manejo de `quota_wait` en `run.py`, el bloqueo de jobs nuevos y la reanudación automática en `tick-all`, el cambio de `waits_for_human()` para `quota`, la limpieza de `parked_kind` y `quota_reset_at` en `cmd_feedback`, el contador `quota_hits` con su tope, las claves `safety.quota_patterns` (vacía por defecto), `safety.quota_reset_hours` y `safety.quota_max_hits`, y sus tests (ver Detailed Implementation Plan).
*   **El PR no trae** ningún regex de cuota: sin muestra real los patrones no existen. Se agregan a la config del repo piloto en la Fase 1, sin otro PR a la fábrica.
*   **Criterio para mergearlo:** `factory/bin/selftest` pasa, los tests nuevos pasan, y con `safety.quota_patterns` vacío el comportamiento es idéntico al actual.
*   **Orden:** PR de cuota mergeado, luego `install` de esa versión en la rama desechable de ProyectoIS, luego Fase 1 (calibración y captura del mensaje real), luego los issues. El sha de la fábrica del piloto es el de ese merge, más los arreglos que G6 permite durante el piloto.
*   **Orden decidido:** el PR va primero porque no contiene ningún patrón y no depende de la muestra; el piloto corre sobre un sha de la fábrica ya fijado. Riesgo aceptado: si el mensaje real exige un cambio de código distinto (por ejemplo, el límite aparece en un campo JSON y no en `stderr`), habrá un segundo PR a mitad del piloto, con otro sha que anotar (G6). Ver la Alternative G.

Sigue el patrón que ya usa el tope de presupuesto: `budget_check` estaciona con `parked_kind="budget"` y `resume` devuelve el job a la etapa de la que salió (`job.py:1794-1822`).

*   **Detección, en `launch()` (`factory/bin/run.py`).** Tras `run_agent`, si el exit no es 0 o `is_error` es verdadero, y el texto de `out` o `err` coincide con algún regex de `safety.quota_patterns`, `launch()` llama a `job.py quota-hit`. `run.py` nunca escribe `job.json`: solo `factory/bin/job` lo hace, y el prompt de cada agente lo repite.
*   **Comando nuevo `quota-hit <id> --output <clave>`, en `factory/bin/job.py`.** La `<clave>` es la ruta del archivo de salida del spawn relativa al directorio del job, la misma que `make_spawn` usa en `spawns[clave]`. `launch()` la calcula a partir de `sp["output"]`.
    *   Resta uno a `job["spawns"][key]` (el intento no cuenta, y `rounds_used` no se toca).
    *   Suma uno a `job["quota_hits"]`. Si el contador llega a `safety.quota_max_hits` (3 por defecto), estaciona el job con `park_human(job, motivo, kind="blocked")` para que lo vea un humano: un regex que da falsos positivos o un límite semanal no deben reanudarse sin fin. El límite semanal de Pro no está cubierto.
    *   Si no llegó al tope, llama a `park_human(job, motivo, kind="quota")`, que guarda `parked_from`, `parked_reason` y `parked_at`. Ese estacionamiento es una espera, no un fallo del job.
    *   **Spawn en vuelo (predicado exacto):** `stage` está en `{intake, spec, build, review, approve}`, `parked_kind` no está establecido y `key` está en `job["spawns"]`. `merging` y `gate` no lanzan agentes y se rechazan.
    *   Calcula la hora de reinicio con `now()` antes de llamar a `park_human`, como `now()` más `safety.quota_reset_hours` (5 por defecto), la guarda en `job["quota_reset_at"]` y llama a `save_job`. Es una estimación: `claude -p` no entrega la hora real (no verificado) y el comando no recibe ninguna hora desde fuera. «Ya pasó» significa `quota_reset_at <= ahora`.
    *   **Spawns en paralelo.** La etapa `review` lanza un spawn por revisor a la vez, así que llegan varios `quota-hit` para el mismo job. Si el job ya está en `needs-human` con `parked_kind` `quota` o `blocked` y su `key` está en `job["spawns"]`, el comando solo devuelve el intento de esa `<clave>`: no re-estaciona ni suma golpes. Cualquier otro estado, o `--output` ausente, termina con `Refused` y salida 1.
    *   **`quota_hits` y `parked_kind` tras una intervención humana:** `cmd_feedback` limpia `parked_kind` y `quota_reset_at` y reinicia `quota_hits` a 0; `resume` manual reinicia `quota_hits` a 0. La reanudación automática no reinicia nada. Sin esa limpieza, un `feedback` sobre un job `blocked` dejaría `parked_kind` viejo y el predicado de spawn en vuelo rechazaría un golpe real.
    *   **No suma costo:** la línea de `costs.jsonl` de un golpe de cuota lleva `usd: 0.0`, para que no dispare el tope en USD antes de `quota_max_hits`.
*   **`resume <id>` acepta `parked_kind="quota"`.** Devuelve el job a `parked_from`. No comprueba topes de USD (esos no miden la cuota). Si la hora de reinicio estimada no pasó, avisa y reanuda igual, porque es decisión del humano. Con más de un kind aceptado, el mensaje de error conserva el prefijo «solo aplica a jobs estacionados por presupuesto» y agrega «o por cuota», para no cambiar el test existente.
*   **`tick-all` trata los jobs en `quota` así.** Hoy un job en `needs-human` sale de `running` (`factory/bin/job.py:272`) y libera su slot; `tick-all` no lo avanza y `waits_for_human()` lo cuenta como espera a una persona (`job.py:316-325`). Con `concurrency: 1` eso tiene cuatro puntos, y el diseño los resuelve en `tick-all` y no en `run.py`. «Job en quota» significa `stage == "needs-human" and parked_kind == "quota"`:
    *   **Slot libre, jobs nuevos:** un job de la cola arrancaría y chocaría con la misma cuota, uno tras otro. Mientras quede algún job en quota (aunque su hora ya haya pasado y aún no tenga slot), `tick-all` no crea jobs nuevos.
    *   **Reanudación automática:** al entrar, y dentro de `factory_lock(name="tick-all")` que `cmd_tick_all` ya toma, `tick-all` reanuda con `_resume_parked` los jobs en quota cuya hora ya pasó, antes de crear jobs nuevos. `dest` sale de `_require_park(job, ("quota",))` dentro del mismo `try/except Refused`. Un `quota_reset_at` ausente o ilegible (`safety.parse_at` devuelve `None`) cuenta como hora ya pasada. Un `NoSlot` es transitorio: el job queda estacionado hasta el siguiente tick. Cualquier otro `Refused` (falta `parked_from`, transición ausente, worktree borrado) escribe una línea en el `log` de `tick-all` y estaciona el job como `blocked`, para que `run.py` no espere sin fin. `resume` queda como anulación manual.
    *   **`done`:** `waits_for_human()` devuelve `False` para `parked_kind="quota"`, porque ese job espera al reloj y no a una persona. Así `done` es `false` y `run.py` no termina, con la espera de 5 segundos que ya tiene (`run.py:195`).
    *   **`run_max_idle_sec`:** `tick-all` agrega `quota_wait: true` a su JSON mientras exista un job en quota, aunque su hora ya haya pasado y aún no tenga slot, y `run.py` reinicia `last_progress` con ese valor. Sin eso `run.py` se rendiría a los 7200 s, menos de lo que dura una ventana de Pro.
*   **`NEXT_ACTION` (`job.py:1904`) gana la entrada `quota`:** «espera el reinicio de la ventana de Pro; `tick-all` lo reanuda solo, o ejecuta `job resume {id}` para forzarlo». `job why` muestra así la causa real y no «no produjo contrato válido». `job status --stuck` no lista estos jobs: solo muestra jobs activos sin `parked_reason` (`is_stuck`), y un job en cuota es una espera por reloj, no un atasco.
*   **`run.py` solo cambia en dos puntos:** `launch()` llama a `quota-hit` y `main()` reinicia `last_progress` cuando `tick-all` trae `quota_wait` (`run.py`, archivo 2 del plan detallado). Esperar la ventana no necesita más lógica: `tick-all` no devuelve `done` mientras haya un job en `quota` y `run.py` sigue en su bucle de 5 segundos. Con `--once`, `run.py` sale tras un tick y el job queda estacionado.
*   **Los patrones salen de una muestra real.** Nadie ha capturado el mensaje de `claude -p` al llegar al límite. En la Fase 1 del piloto se captura la salida real y se copian de ella los regex a `safety.quota_patterns`. Hasta entonces la detección no existe, y un job caído por cuota se identifica a mano con `stderr_tail`.

### 3. Dos pasadas por issue

*   `git tag piloto-base` fija la base. Cada pasada parte de ese tag en su propia rama desechable (`piloto/local-<n>` y `piloto/github-<n>`), de modo que la segunda no ve el código que arregló la primera.
*   **Pasada `local`:** `mode: local`; el trabajo sale de la entrada de `factory/backlog.md`; el resultado queda en la rama `factory/<id>` con `review.md`. El humano aprueba con `job approve` y la base avanza por fast-forward.
*   **Pasada `github`:** `mode: github`; el trabajo sale del issue de GitHub con la etiqueta `factory`; la fábrica abre el PR en el repo de ProyectoIS, contra la rama desechable, y el humano aprueba con `job approve`. `do_merge` ejecuta `gh pr merge --match-head-commit`. Ninguna pasada apunta a `main`.
*   Si el repo vive en `/mnt/c` (OneDrive), `update-ref` en WSL no está verificado. El piloto corre en un clon dentro del sistema de archivos de WSL para evitarlo.

### 4. Fases, protocolo y registro

**Prerrequisito:** el PR de cuota está mergeado (G7).

*   **Fase 0, preparación (el dueño).** Clonar ProyectoIS dentro del sistema de archivos de WSL (por ejemplo `~/piloto/ProyectoIS`), no en `/mnt/c`. Crear la rama `piloto/base` desde `main`, instalar la fábrica del sha del PR con `software-factory install --harness claude`, ajustar la config con los valores de la sección 1, crear `factory/backlog.md` y commitear todo en `piloto/base`. **Solo entonces** fijar `git tag piloto-base` (el tag no se mueve), para que cada rama de pasada incluya `factory/`, `config.json`, `checks.sh` y `backlog.md`. Correr `factory/bin/job doctor`, `doctor --check autonomy`, `job canary` y `FACTORY_BENCH=1 python bench/smoke_harness.py --harness claude`. Además: (a) `uv run pytest` sobre `piloto-base` pasa en menos de 2 minutos, y si no pasa no hay go: el dueño arregla la suite o cambia de repo; (b) se activa la protección de rama de GitHub sobre `main` de ProyectoIS (PR obligatorio, sin push directo); (c) se comprueba que la fábrica ve las dos fuentes: `job doctor` sin ERROR con `factory/backlog.md` presente y `gh issue list --label factory` listando un issue de prueba. Termina cuando todo está sin ERROR.
*   **Fase 1, calibración (el dueño).** Un issue trivial con `run --once` en modo `local`, por ejemplo un cambio de texto con un test. Se mide el consumo de ventana con `/usage` antes y después, y los spawns del job en `costs.jsonl`. Si la ventana de Pro se agota, el dueño copia el mensaje real de `stderr_tail` o del log del spawn, escribe uno o más regex en `safety.quota_patterns` de `factory/config.json` de la rama desechable y lo anota en la fila de calibración, que no cuenta en la regla de salida. Termina cuando el issue de calibración llegó a `merged` o a un estacionamiento explicado. **Si el límite no apareció, la Fase 1 termina igual** con `quota_patterns` vacía: un job caído por cuota se identifica a mano con `stderr_tail`, y el primer golpe real durante la Fase 2 se captura y se agrega entonces. La Fase 1 no cuenta en la regla de salida.
*   **Fase 2, los issues.** Cada pasada parte de `piloto-base`: antes de cada una, el dueño crea la rama `piloto/<modo>-<n>` desde el tag y la pone como `base_branch` en `factory/config.json`. Antes de cada pasada se comprueba que `base_branch` empieza por `piloto/`. Los jobs nacen de esa rama, el modo `local` la avanza por fast-forward y el PR del modo `github` apunta a ella. **Cada issue existe dos veces con texto idéntico:** una entrada en `factory/backlog.md` para la pasada `local` y un issue de GitHub con la etiqueta `factory` para la pasada `github`. Hace falta porque el modo `local` lee `backlog.md` y no issues, y porque el modo `github` excluye los issues que ya tienen un job. Los dos jobs tienen ids distintos al ser entradas distintas, y los comentarios y etiquetas de una pasada no llegan a la otra. Así la segunda pasada no ve ni el código ni el hilo de la primera, y no hay nada que reiniciar entre pasadas.
*   **Fase 3, cierre.** Se llenan `docs/piloto/cierre.md` (tabla por issue, checklist de salida y registro de la decisión; G8) y las filas de cada pasada.

*   **Orden de issues:** bug con test reproducible, feature chica, refactor, issue ambiguo (debe acabar en `needs-info`) y, opcionalmente, uno sobre `app/core/security.py`. Se crean y se fijan por escrito antes del primer job.
*   **Registro:** una fila por issue y por modo (campos de G5) en `docs/piloto/<issue>/local.md` y `docs/piloto/<issue>/github.md`, y la de la Fase 1 en `docs/piloto/calibracion.md`, copiadas de `job.json`, `costs.jsonl` y de `job summary`. No hay instrumentación nueva.
*   **Rúbrica:** el dueño puntúa A, B y C de cada pasada antes de leer el veredicto de los revisores LLM.
*   **Mutación manual:** tras el merge de cada pasada, el dueño revierte en una copia el cambio de código del fix o de la feature (no sus tests) y corre la suite. Si algún test falla, la mutación se detectó. Si ninguno falla, los tests no cubren el cambio. El resultado se anota en la fila y en la tabla de cierre como hallazgo sobre los tests. Es informativo: no entra en A, B, C ni en la regla de salida.
*   **Seguimiento (informativo):** a los 7–14 días de cada merge se anotan reverts y retoques. No forma parte de la regla de salida, así que el corte de 2 semanas no depende de él. Si revela un problema después del cierre, reabre la decisión de automatizar.
*   **Saneado:** todo se guarda en `docs/piloto/`, con el cuerpo de los issues y las rutas saneados antes de commitear.

### 5. Qué no cambia

La gate, el guard, el aprobador y los demás harnesses quedan como están. El piloto no agrega etapas ni transiciones; reutiliza `needs-human` con un `parked_kind` nuevo, y los cambios de comportamiento son los de la sección 2.

## Risks & Mitigations

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Los tests de ProyectoIS (TensorFlow, `.keras`, `.pkl`) tardan más de 2 minutos o no pasan en base limpia | La gate estaciona jobs y el piloto mide estacionamientos, no merges | Condición de la Fase 0: `uv run pytest` sobre `piloto-base` en menos de 2 minutos. Sin eso no hay go. |
| Un regex de cuota coincide con un texto que no es el límite | El job se reanuda sin fin y gasta ventana | Se evalúa solo si `exit != 0` o `is_error`; `quota_max_hits` (3) estaciona el job para un humano. |
| La ventana de Pro no alcanza para 8 o más pasadas en 2 semanas | El piloto cierra sin 3 issues terminados | Un issue por ventana; si la Fase 1 muestra que no caben, el dueño reduce el número de issues o prolonga el corte, y lo anota. |
| Límite semanal de Pro | `quota-hit` no lo distingue del de 5 horas | No cubierto: al tercer golpe el job pasa a un humano. |
| Un arreglo a la fábrica cambia el sha a mitad del piloto | Resultados de issues no comparables | El sha va en cada fila (G5, G6) y la tabla de cierre agrupa por sha. |
| El repo está en `/mnt/c` (OneDrive) y `update-ref` en WSL no está verificado | El modo `local` falla al avanzar la rama | El piloto corre en un clon dentro del sistema de archivos de WSL (Fase 0). |
| Un olvido de `base_branch` hace que `gh pr merge` aterrice en `main` | Cambios del piloto en el proyecto del dueño | Protección de rama en `main` y comprobación de `piloto/` antes de cada pasada (Fases 0 y 2). |
| `docs/piloto/` copia cuerpos de issues, rutas o `guard.log` | Datos del dueño en el repo de la fábrica | El dueño revisa cada archivo antes de commitear (regla de saneado del archivo 9). |
| `per_job_usd` de 2 USD es bajo para un repo con TensorFlow | Jobs estacionados por presupuesto, que distorsionan los resultados | Se sube con `job raise-budget` y se anota en la fila. |
| El dueño escribe los issues, estima, puntúa y aprueba | Sesgo del evaluador | Los umbrales son criterios de decisión, no estadística (Non-Goals); la rúbrica se puntúa antes de leer el veredicto de los revisores. |

## Alternatives Considered

### Alternative A: Construir primero el disparador autónomo (webhook, etiqueta automática o cron)

*   **Pros**: Cumple pronto el segundo objetivo del dueño (activar la fábrica desde una plataforma) y deja la fábrica lista para uso continuo.
*   **Cons**: Automatiza una fábrica que no ha procesado un solo issue real. Cada fallo desconocido (gate vacía, aprobador sin independencia, límite de Pro) se repetiría sin que nadie lo vea. Los pendientes de `docs/designs/factory-trustworthy.md` para el modo `autonomous` siguen abiertos.
*   **Reason for Rejection**: Rejected by author: la calidad del código mergeado va primero y no está medida; el disparador se diseña solo si el piloto cumple la regla de salida (G3).

### Alternative B: Ampliar el banco de tareas doradas en lugar de un piloto

*   **Pros**: Barato y repetible; no toca ningún repo real ni gasta ventana de Pro en un proyecto del dueño.
*   **Cons**: Las expectativas del banco se ajustaron hasta llegar a 5/5 (`docs/resultados-de-ejecucion/README.md`), así que mide una respuesta ya conocida. Corre sobre un repo de juguete (`golden_app`) y no revela cómo se comporta la fábrica con el código de otra persona o con tests lentos.
*   **Reason for Rejection**: Rejected by author: no sustituye la evidencia de un repo real, que es lo que falta.

### Alternative C: Probar los cinco harnesses (claude, opencode, codex, antigravity, pi)

*   **Pros**: Valida la promesa del README de que la fábrica funciona con varios agentes.
*   **Cons**: Solo claude aplica el hook guard en tiempo real; en los demás el alcance se verifica después, y cuatro de los cinco no guardan el costo medido. El dueño solo tiene Claude Code Pro, así que el resto no se puede ejecutar dentro de su presupuesto. Multiplica las corridas por cinco.
*   **Reason for Rejection**: Rejected by author: el dueño usa claude y Pro limita el gasto; los demás harnesses siguen marcados como experimentales.

### Alternative D: Manejar el límite de Pro con un procedimiento manual (sin código)

*   **Pros**: No cambia la fábrica. El piloto no depende de un PR previo ni de un patrón de mensaje no verificado.
*   **Cons**: La clasificación de cada estacionamiento por cuota depende de que el humano revise `stderr_tail` y `costs.jsonl` cada vez. Si el piloto pasara a una ejecución desatendida, un `run.py` en una ventana agotada quemaría los 2 reintentos de cada job.
*   **Reason for Rejection**: Rejected by author: cambiar la fábrica cuesta un PR, pero sin él cada golpe de cuota estaciona el job con un motivo impreciso y obliga al humano a revisar `stderr_tail`, lo que ensucia la métrica de dónde falla (sección 2 del Technical Plan).

### Alternative E: Script de control en `bench/` que detecta el límite sin tocar el estado

*   **Pros**: No toca `factory/bin/`, que `install` copia a todos los proyectos. Un patrón equivocado solo falla en avisar y no corrompe un job.
*   **Cons**: Detecta el límite después de que el spawn ya consumió un intento; tras 3 pérdidas el job queda estacionado igual. Mantiene dos mecanismos para saber por qué se estacionó un job: `parked_kind` y el script. Depende del mismo patrón de mensaje sin verificar.
*   **Reason for Rejection**: Rejected by author: detecta el límite después de gastar el intento y duplica el mecanismo de estacionamiento que ya existe para el presupuesto.

### Alternative F: Un flag nuevo para exigir humano en todo merge

*   **Pros**: Expresa la intención («en el piloto, todo lo aprueba un humano») sin depender de los tres valores de `risk`.
*   **Cons**: Agrega una clave y una rama a `human_required()` (`factory/bin/job.py:411-419`) para algo que ya se logra con `policy.human_approval.risks: ["low","medium","high"]`, y `risk` toma justo esos valores (`job.py:31`).
*   **Reason for Rejection**: Rejected by author: la configuración ya lo logra, y un flag nuevo agregaría una rama a `human_required()` sin ganancia.

### Alternative G: Capturar el mensaje real de límite antes de escribir el PR

*   **Pros**: El PR se escribe con una muestra real del mensaje, y los regex pueden ir dentro de él.
*   **Cons**: La muestra solo llega a existir si la ventana de Pro se agota. Para conseguirla hay que gastar la ventana a propósito con llamadas desechables, y si no llega a agotarse, el PR sale de todos modos sin patrones.
*   **Reason for Rejection**: Rejected by author: el PR no contiene ningún patrón y no depende de la muestra; pedirla antes retrasa el piloto sin garantizar que exista.

## Detailed Implementation Plan

Tres entregas con sha distinto:
1.  **PR de cuota** al repo de la fábrica, `leviitta/agentic_software_factory` (archivos 1–7). Se mergea primero (G7).
2.  **PR de documentación del piloto**, también al repo de la fábrica y aparte del anterior (archivos 8–10 y 13). Se mergea antes de la Fase 0. Los archivos 10 y 13 se llenan durante el piloto y se commitean en la rama desechable de la fábrica al cerrar.
3.  **Piloto en ProyectoIS**, rama desechable (archivos 11–12).

El comportamiento de cada cambio está descrito en la sección 2 del Technical Plan; los archivos 2 y 3 listan solo las ediciones. Los números de línea citados son de `main` de la fábrica en `5bf08d4` y pueden desplazarse; cada punto nombra la función o la sección que busca el implementador. En este documento, «job en quota» significa `stage == "needs-human" and parked_kind == "quota"`.

### Target Files to Create/Modify

#### PR de cuota (repo de la fábrica)

##### 1. `factory/bin/safety.py` (Modify)

*   **Type / Scope**: Python, valores por defecto del bloque `safety`.
*   **Proposed Changes**: Agregar a `DEFAULTS` tres claves: `quota_patterns` (lista de regex como texto, vacía), `quota_reset_hours` (número, 5) y `quota_max_hits` (número, 3). `get()` ya completa las claves ausentes de un bloque `safety` existente con `DEFAULTS`, así que una config instalada sin las claves nuevas sigue funcionando.

##### 2. `factory/bin/run.py` (Modify)

*   **Type / Scope**: Python, `launch()` y `main()`.
*   **Proposed Changes**:
    *   `launch()` no devuelve nada.
    *   **Detección**, solo si `safety.get(cfg)` no es `None`, el exit no es 0 (un `timeout` no cuenta) o `is_error` es verdadero, y para cada regex de `quota_patterns`: `re.search(patrón, out + "\n" + err, re.IGNORECASE)`. Con la lista vacía no se evalúa nada. Un regex inválido se ignora y su aviso se imprime una vez, con un conjunto a nivel de módulo; los patrones y el conjunto se evalúan fuera de `_WRITE`, que es un `threading.Lock` no reentrante.
    *   **Orden:** primero se escribe la línea de `costs.jsonl` bajo `_WRITE` (con `usd: 0.0`, `measured: false`, `estimated: false` si hubo coincidencia, y sin estimación en `spend.jsonl`); después, fuera de `_WRITE`, se llama a `sys.executable job.py quota-hit <job> --output <clave>` con `cwd=root`, igual que `tick_all`. La `<clave>` es la ruta de `sp["output"]` relativa al directorio del job. Si `quota-hit` sale con código distinto de cero, `launch()` imprime su error y no reintenta.
    *   `main()`: si el JSON de `tick-all` trae `quota_wait: true`, reinicia `last_progress` e imprime una vez que espera la ventana de Pro. No duerme más ni llama a `resume`.

##### 3. `factory/bin/job.py` (Modify)

*   **Type / Scope**: Python, máquina de estados y CLI.
*   **Proposed Changes**:
    *   **`cmd_quota_hit(args)` (nuevo).** Con `factory_lock`, aplica el predicado y el efecto de la sección 2 (spawn en vuelo, spawn paralelo, tope y estacionamiento). Calcula `quota_reset_at` con `now()` antes de llamar a `park_human`, en el mismo formato que `now()`, y llama a `save_job` tras fijar `quota_reset_at` y `quota_hits`, también en la rama paralela. Lee `safety` con `(safety.get(CFG) or safety.DEFAULTS)`, como `stuck_minutes()`. Cualquier otro estado, o `--output` ausente, termina con `Refused` y salida 1.
    *   **Motivo de `park_human`:** con `kind="quota"`, dice que se alcanzó el límite de Pro, la hora estimada de reinicio y que `tick-all` lo reanuda solo (o `job resume <id>`). Con `kind="blocked"`, dice que se alcanzó `quota_max_hits`, que puede ser un falso positivo del regex, y que se resuelve con `job feedback` o `job reject` (`NEXT_ACTION["blocked"]` ya existe). `park_human` publica el comentario y la etiqueta de GitHub como siempre.
    *   **`_require_budget_park` pasa a `_require_park(job, kinds)`,** con las dos comprobaciones de hoy (`parked_from` registrado y transición `needs-human -> parked_from` permitida). El mensaje de error empieza siempre con «solo aplica a jobs estacionados por presupuesto» y, si `kinds` incluye `quota`, agrega «o por cuota»; así el test existente de `raise-budget` y `resume` no cambia. Sitios de llamada: `cmd_raise_budget` pasa `("budget",)` y `cmd_resume` pasa `("budget","quota")`.
    *   **`_resume_after_budget` conserva su chequeo de `spend_report`** y delega en `_resume_parked(job, dest, note)` (nueva), que hace `alloc_slot`, limpia `parked_reason`, `parked_kind` y `quota_reset_at`, retira la etiqueta `needs_human` y devuelve la línea de `transition(job, dest, note)`. `cmd_resume` para `quota` omite el chequeo de gasto, imprime a stdout el aviso de hora sin pasar antes de reanudar y luego imprime la línea que devuelve `_resume_parked`.
    *   **`cmd_feedback`** también limpia `parked_kind` y `quota_reset_at`, y reinicia `quota_hits` a 0. `cmd_resume` (manual) reinicia `quota_hits` a 0.
    *   **`cmd_tick_all`:** el paso de reanudación, el bloqueo de jobs nuevos y `quota_wait`, según la sección 2.
    *   **`waits_for_human()`** devuelve `False` para un job en quota como primera comprobación de la función.
    *   **`NEXT_ACTION["quota"]`**, con `{id}`, según la sección 2.
    *   **Registro del comando.** Agregar `--output` a la tupla de opciones con valor (`job.py:2335`), `quota-hit` a la tupla de comandos que exigen posicional, a `COMMANDS` y a `USAGE`.

##### 4. `factory/config.json` (Modify)

*   **Type / Scope**: Configuración plantilla que `install` copia.
*   **Proposed Changes**: Agregar `"quota_patterns": []`, `"quota_reset_hours": 5` y `"quota_max_hits": 3` al bloque `safety`. Sin patrones, el comportamiento no cambia (criterio de merge, sección 2).

##### 5. `factory/tests/test_factory.py` (Modify)

*   **Type / Scope**: Tests e2e con agentes falsos (`FAKE`).
*   **Infraestructura nueva:**
    *   Un `unittest.TestCase` nuevo que instancia `Factory`, como `BudgetTests`, definido después de él. `RunLaunchTests` no sirve: su directorio no tiene repo de fábrica.
    *   `FAKE_AGENT` gana un `FAKE_MODE` de cuota que sale con código 1 e imprime en stderr el texto «usage limit reached». El patrón de los tests es `usage limit`.
    *   `make_config` elimina `safety`, deja `concurrency: 2` y deja el `runner` con la plantilla real de claude. Cada test pasa `cfg_over={"safety": {...}}`; los de cola pasan además `cfg_over={"concurrency": 1}`; los de `run.py --once` pasan `cfg_over["runner"]` con el agente falso y `{prompt_file}`.
    *   Para la hora pasada se usa `quota_reset_hours: 0` (`edit_job` vive en `StuckTests`, más abajo).
*   **Tests nuevos:**
    *   `quota-hit` estaciona con `parked_kind="quota"`, resta un intento y deja `rounds_used` igual.
    *   Dos spawns de revisor en la misma etapa `review`, con dos `quota-hit` consecutivos: el segundo solo devuelve su intento y el job queda en `quota` con un golpe contado.
    *   Dos golpes con `per_job_usd: 2` y un `resume` entre ambos no producen `parked_kind="budget"` ni «no produjo contrato válido».
    *   Golpe, reanudación automática y nuevo golpe hasta el tercero: el job pasa a `blocked` y `tick-all` no lo reanuda.
    *   `feedback` sobre un job `blocked` limpia `parked_kind`, `quota_reset_at` y `quota_hits`, y un golpe de cuota posterior es aceptado.
    *   `resume` manual reinicia `quota_hits`, devuelve el job a `parked_from` y `tick` lanza el agente otra vez.
    *   `quota-hit` rechaza un job en `merging`, un job sin `--output` y uno cuya `key` no está en `spawns`.
    *   `resume` rechaza un job que no está estacionado por presupuesto ni por cuota.
    *   `raise-budget` rechaza un job en quota, y el test existente `test_raise_and_resume_refuse_jobs_not_parked_by_budget` sigue pasando sin cambios.
    *   Con `quota_patterns` vacío, un agente falso que falla con el texto de límite se trata como hoy (reintento normal).
    *   Con el patrón y el agente falso, `run.py --once` deja el job estacionado; en la ejecución siguiente, con la hora pasada, `tick-all` lo reanuda.
    *   Con un job en quota y la hora sin pasar, `tick-all` no crea jobs nuevos (`concurrency: 1` y un job de la cola) y devuelve `done: false` y `quota_wait: true`. Con la hora pasada y slot, reanuda y lanza el agente; con la hora pasada y sin slot, el job queda estacionado, `quota_wait` sigue en `true` y `tick-all` no aborta.
    *   `quota_reset_at` ilegible cuenta como hora pasada. Un `Refused` distinto de `NoSlot` al reanudar estaciona el job como `blocked` y deja una línea en el `log`.
    *   Un regex inválido no rompe el spawn y su aviso sale una sola vez; un `timeout` no dispara `quota-hit`; sin bloque `safety` no hay detección.
    *   `job why` muestra `NEXT_ACTION["quota"]` para un job en quota.

##### 6. `README.md` (Modify)

*   **Type / Scope**: Documentación de usuario.
*   **Proposed Changes**: En la sección de topes de gasto (`parked_kind="budget"`) y en la de diagnóstico de atascos, describir `parked_kind="quota"`, las tres claves nuevas de `safety`, que un job en cuota nunca sube los topes en USD y que su golpe se registra con costo medido de 0 (`cmd_summary` lo muestra como `$0.000`). Con `--once`, el job queda estacionado y se reanuda en la siguiente ejecución. En el párrafo sobre `done`, agregar que un job en cuota no espera a una persona.

##### 7. `skills/software-factory/SKILL.md` (Modify)

*   **Type / Scope**: Skill que orquesta la fábrica.
*   **Proposed Changes**: En la línea de `/factory resume`, indicar que también reanuda un job estacionado por cuota (`parked_kind=quota`); en el bucle que dice «hasta `out.done`», mencionar que `quota_wait: true` significa que se espera la ventana de Pro y no se termina.

`docs/designs/factory-trustworthy.md` no se modifica: es el registro del plan anterior.

#### PR de documentación del piloto (repo de la fábrica, aparte del PR de cuota)

##### 8. `docs/designs/piloto-real.md` (Modify)

*   **Type / Scope**: Este documento.
*   **Proposed Changes**: Cambiar la línea `Status` de `Proposed` a `Approved` cuando el autor lo apruebe al terminar la revisión. `docs/designs/` no tiene `SITEMAP.md` ni `README.md`, así que no hay índice que actualizar.

##### 9. `docs/piloto/README.md` (Create)

*   **Type / Scope**: Protocolo operativo.
*   **Proposed Changes**: Runbook de una página (matar `run.py` y su grupo de procesos, `job reject`, revertir un merge, revisar `job locks` y `factory/jobs/.lock.info`), la rúbrica A/B/C y la regla de salida como copia literal de G3, la plantilla de la fila y la regla de saneado (cuerpo de issues, rutas y `guard.log`) antes de commitear.

##### 10. `docs/piloto/<issue>/local.md`, `docs/piloto/<issue>/github.md` y `docs/piloto/calibracion.md` (Create, durante el piloto)

*   **Type / Scope**: Un archivo por issue y por modo, más la fila de la Fase 1. Se commitean en la rama desechable de la fábrica al cerrar.
*   **Proposed Changes**: Los campos de G5 (incluido el resultado de la mutación manual) y el seguimiento a 7–14 días. No se copian `issue.md`, `logs/*.prompt.md` ni `guard.log` sin sanear.

##### 13. `docs/piloto/cierre.md` (Create, al cerrar el piloto)

*   **Type / Scope**: Entregables de la Fase 3 (G8).
*   **Proposed Changes**: Tabla por issue, checklist de la regla de salida y registro corto de la decisión «pasar a automatizar / no».

#### Piloto en ProyectoIS (repo `leviitta/ProyectoIS`, rama desechable)

##### 11. `factory/config.json` y `factory/checks.sh` (Modify), `factory/backlog.md` (Create) y los archivos que produce `install`

*   **Type / Scope**: Config del repo piloto.
*   **Proposed Changes**: Salida de `software-factory install --harness claude` (la lista exacta la da su salida `--json`, campo `changed`) más `init --write`, revisada a mano con los valores de la tabla de la sección 1. `checks.sh` ejecuta `uv run ruff` y `uv run pytest` sobre `app/` y `tests/`. `factory/backlog.md` lleva las entradas de la pasada `local`. Todo se commitea en `piloto/base` **antes** de fijar `git tag piloto-base`. En la Fase 1 se agregan los regex de `quota_patterns` desde una salida real. Nada de esto va a `main` de ProyectoIS.

##### 12. Issues en ProyectoIS (Create)

*   **Type / Scope**: Los issues de la Fase 2, con la etiqueta `factory`, más sus copias en `backlog.md`.
*   **Proposed Changes**: La mezcla y la regla de doble creación están en la sección 4 (Fase 2). Se fijan por escrito antes del primer job.

### Verification Plan

*   **Unit Tests**: `factory/bin/selftest` debe terminar en `OK` con los tests nuevos de cuota incluidos, y su resultado antes del PR se anota en la descripción del PR. `tests/test_installer.py` debe pasar sin cambios: `test_installer.py:464-476` solo comprueba `spawn_timeout_sec`, así que las claves nuevas no lo afectan.
*   **Static Analysis & Linting**: el CI del repo de la fábrica (`.github/workflows/`); los perfiles de otros harnesses se regeneran con `python3 scripts/gen_agents.py` si el diff toca `agents/`.
*   **Test Coverage Requirement**: cada rama nueva (`quota-hit` válido, paralelo, rechazado y en el tope; `feedback`; `resume` de `quota`; reanudación automática con y sin slot y con un `Refused`; patrón vacío; regex inválido; `--once`) tiene un test.
*   **E2E/Integration**:
    *   Con `safety.quota_patterns` vacío, el selftest completo da el mismo resultado que antes del PR.
    *   En ProyectoIS, los comandos de la Fase 0 sin ERROR: `factory/bin/job doctor`, `doctor --check autonomy`, `job canary` y `FACTORY_BENCH=1 python bench/smoke_harness.py --harness claude`.
    *   En la Fase 1, un issue trivial con `run --once`, midiendo `/usage` antes y después, y la captura del mensaje de límite si aparece.
    *   Lo que no se puede comprobar antes del piloto: que los regex de cuota detecten el mensaje real de `claude -p`.

--------------------------------------------------------------------------------

*Drafted with EGM*
