# Piloto real de la Agentic Software Factory

*   **Author:** leviitta
*   **Status:** Proposed
*   **Date:** 2026-12-03

--------------------------------------------------------------------------------

## Overview

La Agentic Software Factory lleva un issue por intake, spec, implementación, gate de checks, revisión, aprobación y merge. Scripts en Python (no el LLM) controlan el estado, los reintentos, los candados y las rutas protegidas. El plan anterior («factory-trustworthy», PR 1–9) ya está implementado. Un banco con claude real dio 5/5 en 4 tareas doradas, a 1,92 USD, sobre un repo de juguete.

Este diseño define un piloto: correr entre 3 y 5 issues reales en `leviitta/ProyectoIS`, en una rama desechable, solo con claude, de uno en uno. Cada issue pasa por el modo `local` primero y por el modo `github` después. Un humano aprueba cada merge. El piloto mide la calidad del código y la etapa en que la fábrica falla, y decide con una regla escrita de antemano si se diseña un disparador autónomo.

## The Problem

La fábrica nunca ha procesado un issue real ni ha tocado un repo que no sea de prueba. Lo único que se sabe viene de agentes falsos y de 4 tareas doradas, y esas tareas se ajustaron hasta llegar a 5/5. No hay evidencia de que el código que produce sea bueno en un proyecto real.

El dueño quiere, en este orden: más calidad del código mergeado, y después más autonomía (conectar la fábrica a una plataforma que la active). Automatizar antes de medir la calidad automatizaría fallos que aún no se conocen.

El piloto tiene cuatro problemas que resolver antes de dar resultados confiables:

1.  **El límite de Pro no se detecta.** Los topes de gasto de la fábrica están en USD (`factory/config.json:321-326`) y con Claude Code Pro nunca saltan. `launch()` solo guarda `exit`, `is_error` y `stderr_tail` (`factory/bin/run.py:126-129`) y nada interpreta «usage limit». Cada spawn cuenta un intento (`factory/bin/job.py:1226-1230`) y `max_agent_retries` es 2. Tres fallos por cuota estacionan el job como `needs-human` con el motivo falso «no produjo contrato válido».
2.  **«Supervisado» no significa aprobación humana en cada merge.** `human_required()` solo exige humano con riesgo `high` o superficies auth/payments (`factory/bin/job.py:411-419`). En un repo de bajo riesgo, el LLM aprobador fusiona solo.
3.  **«Calidad» no tiene métrica.** La gate no detecta tests vacíos como `assert True` y no hay verificación posterior al merge.
4.  **La configuración instalada es una plantilla.** Con `concurrency: 2`, `harness: "dual"`, modelos `opus`, seis integraciones activas y `checks.sh` con la marca `FACTORY-TEMPLATE-UNCONFIGURED`, la fábrica estacionaría todos los jobs o consumiría la ventana de Pro con rapidez.

**Solución propuesta.** Un protocolo escrito y una configuración dedicada al piloto, con el cambio mínimo de código solo si el manejo del límite de Pro lo exige. El protocolo fija antes de empezar la rúbrica de calidad, los criterios de parada y la regla de salida. Los resultados se guardan fuera de `factory/` y del banco anterior.

## Goals

*   **G1.** Correr entre 3 y 5 issues reales en `leviitta/ProyectoIS`, en una rama desechable, solo con claude, en secuencia (`concurrency: 1`), con aprobación humana en todo merge.
*   **G2.** Pasar cada issue por `local` primero y por `github` después, partiendo ambas pasadas de la misma base (`git tag piloto-base`) y de ramas distintas.
*   **G3.** Definir antes de empezar la rúbrica de calidad, los criterios de parada y la regla de salida.
    *   **Issue «limpio»:** cumple las tres condiciones siguientes.
        *   **A (líneas):** el humano retocó como máximo el 20 % de las líneas del diff de la fábrica, o como máximo 5 líneas en total.
        *   **B (comportamiento):** 0 retoques que cambien la lógica y como máximo 2 de estilo o nombres, puntuados antes de ver el veredicto de los LLM.
        *   **C (tiempo):** corregir tomó menos del 30 % del tiempo estimado de escribir el cambio a mano, estimación anotada antes de ver el resultado.
    *   **Para pasar a automatizar:** al menos 3 issues terminados, ningún issue grave (merge roto o archivo tocado fuera de lo pedido), y al menos dos tercios de los terminados «limpios». Cada issue cuenta una vez por modo, y ambas pasadas deben cumplir la regla.
*   **G4.** Fecha de corte de 2 semanas. Si para entonces no hay 3 issues terminados, el piloto se cierra con lo que haya. Se detiene antes ante un issue grave.
*   **G5.** Registrar por issue una fila con: id del issue y del job, hash del merge, tipo de issue, modo, etapa y motivo de parada, rondas y spawns, USD medido y estimado por separado, veredicto de la rúbrica, líneas retocadas, tiempo humano, revert sí o no, y sha de la fábrica.
*   **G6.** Permitir arreglar bugs de la fábrica durante el piloto, anotando el sha de la fábrica en la fila de cada issue. Los resultados de issues con shas distintos no se comparan sin aclararlo.
*   **G7.** Entregar el manejo del límite de Pro como un PR aparte a la fábrica, mergeado antes del primer issue del piloto.
*   **G8.** Cerrar con una tabla por issue y un registro corto de la decisión («pasar a automatizar / no») que alimente el siguiente diseño.

## Non-Goals

*   Probar codex, antigravity, pi u opencode con agentes reales.
*   Construir el disparador autónomo (webhook, cron o etiqueta automática) antes del piloto.
*   Escalera de confianza por superficie, merge en sombra automatizado y canario posterior al merge.
*   Partir `config.json` y fijar versiones de integraciones.
*   Instrumentación nueva en `factory/` o `software_factory/`: el piloto usa `costs.jsonl`, `spend.jsonl`, `guard.log`, `gate.json`, `decision.md`, `review.md`, `job summary`, `job why` y `job status --stuck`, más un registro manual.
*   Declarar porcentajes o conclusiones estadísticas: con 3–5 issues el resultado es cualitativo.
*   Mezclar el piloto con el banco de PR 9 ni guardar sus resultados en `docs/resultados-de-ejecucion/`.

## Open Questions

*   **¿Pasan los tests de ProyectoIS en base limpia en menos de 2 minutos?** Dependen de TensorFlow/Keras y de modelos `.keras` y `.pkl`. Nadie lo ha comprobado. Si no pasan, el piloto mediría estacionamientos de la gate y no merges.
*   **¿Qué emite `claude -p` al llegar al límite de Pro?** Nadie ha capturado el mensaje. De eso depende si el manejo del límite se resuelve con un procedimiento manual o con un cambio de código.
*   **¿Cuántos issues caben por ventana de 5 horas de Pro?** La estimación de los revisores (1–2 jobs por ventana con `sonnet`) es un supuesto. Con ambos modos por issue son 6–10 corridas en 2 semanas.
*   **¿Entra el seguimiento de 7–14 días en la regla de salida?** Si el criterio «limpio» (G3) depende de ese seguimiento, puede quedar sin datos al llegar el corte de 2 semanas (G4). Hay que decidir si el seguimiento es parte de la regla o solo informativo.
*   **¿Qué 3–5 issues se crean en ProyectoIS?** El repo no tiene issues. La mezcla se fija por escrito antes de empezar: un bug con test reproducible, una feature chica, un refactor, un issue ambiguo que debe acabar en `needs-info` y, opcionalmente, uno que toque `app/core/security.py`.

## Technical Plan (Architecture)

El piloto tiene tres partes: una configuración dedicada, un cambio de código acotado para el límite de Pro (decisión del autor: opción B) y un protocolo con su registro por issue. La máquina de estados, el guard y la gate no cambian.

```text
 issue (etiqueta `factory`, creado a mano en ProyectoIS)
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
          sí: `job.py quota-hit <job> <salida>`  ──▶ job.py:
                 · devuelve el intento (spawns[key] -= 1; no toca rounds_used)
                 · estaciona el job: parked_kind="quota", parked_from=<etapa>
                 · escribe la hora de reinicio estimada en needs-human.md
              run.py se pausa hasta esa hora y llama `job.py resume <job>`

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
| modelos de `spec-writer`, `approver` e implementadores | `sonnet` | Es el único comportamiento verificado por el banco y gasta menos ventana que `opus`. |
| `integrations.*` | todas `enabled: false`, incluido `headroom` | Reduce las causas posibles de un fallo. El piloto no mide las integraciones. |
| `safety.scrub_env` | `["GH_TOKEN","GITHUB_TOKEN","SSH_AUTH_SOCK"]` | `launch()` quita estas variables del entorno de los agentes (`factory/bin/run.py`), así que un test del repo no puede hacer push autenticado. El `gh` que corre `job.py` no pasa por `launch()` y las conserva. |
| `policy.autonomy` | `"supervised"` | El piloto no prueba el modo autónomo. |
| `policy.human_approval.risks` | `["low","medium","high"]` | `human_required()` compara `job.risk` con esta lista (`factory/bin/job.py:419`) y `risk` toma los valores `low`, `medium` y `high` (`job.py:31`). Con los tres, un humano aprueba todo merge. |
| `safety.budget.per_job_usd` | `2` | Los topes en USD no miden la cuota de Pro; sirven como alarma de un spawn desbocado. |
| `project`, `surfaces`, `protected_paths`, rutas de implementadores | las reales de ProyectoIS (`app/`, `tests/`, `app/core/security.py`) | Hoy son plantilla; con rutas ajenas `validate_tasks` rechaza casi todo. |
| `factory/checks.sh` | `uv run ruff`, `uv run pytest` sobre ProyectoIS | Con la marca `FACTORY-TEMPLATE-UNCONFIGURED` la fábrica estaciona todos los jobs. |

El cambio de código de la sección 2 (PR previo) no se activa hasta que `safety.quota_patterns` tenga al menos un patrón. Mientras esté vacío, la fábrica se comporta como hoy.

### 2. Manejo del límite de Pro (opción B), en un PR previo

**Este cambio se entrega como un PR aparte en `leviitta/agentic_software_factory`, que se mergea antes del primer issue del piloto.** Así el piloto corre sobre un sha de la fábrica ya fijado, y el cambio se revisa y se prueba sin mezclarse con el protocolo y los resultados.

*   **El PR trae:** el comando `quota-hit`, la aceptación de `parked_kind="quota"` en `resume`, la entrada `quota` en `NEXT_ACTION`, la detección en `launch()`, la pausa de `run.py`, la clave `safety.quota_patterns` (vacía por defecto) y sus tests (ver Detailed Implementation).
*   **El PR no trae** ningún regex de cuota: sin muestra real los patrones no existen. Se agregan a la config del repo piloto en la Fase 1, sin otro PR a la fábrica.
*   **Criterio para mergearlo:** `factory/bin/selftest` pasa, los tests nuevos pasan, y con `safety.quota_patterns` vacío el comportamiento es idéntico al actual.
*   **Orden:** PR de cuota mergeado, luego `install` de esa versión en la rama desechable de ProyectoIS, luego Fase 1 (calibración y captura del mensaje real), luego los issues. El sha de la fábrica del piloto es el de ese merge, más los arreglos que G6 permite durante el piloto.

Sigue el patrón que ya usa el tope de presupuesto: `budget_check` estaciona con `parked_kind="budget"` y `resume` devuelve el job a la etapa de la que salió (`job.py:1794-1822`).

*   **Detección, en `launch()` (`factory/bin/run.py`).** Tras `run_agent`, si el exit no es 0 o `is_error` es verdadero, y el texto de `out` o `err` coincide con algún regex de `safety.quota_patterns`, `launch()` llama a `job.py quota-hit`. `run.py` nunca escribe `job.json`: solo `factory/bin/job` lo hace, y el prompt de cada agente lo repite.
*   **Comando nuevo `quota-hit <id> [--reset-at <iso>]`, en `factory/bin/job.py`.**
    *   Resta uno a `job["spawns"][key]` (el intento no cuenta, y `rounds_used` no se toca).
    *   Llama a `park_human(job, motivo, kind="quota")`, que guarda `parked_from`, `parked_reason` y `parked_at`. Ese estacionamiento es una espera, no un fallo del job.
    *   Si `claude -p` no entrega la hora de reinicio, se usa `parked_at` más 5 horas como estimación.
*   **`resume <id>` acepta `parked_kind="quota"`.** Devuelve el job a `parked_from`. No comprueba topes de USD (esos no miden la cuota) y no hace nada si la hora de reinicio estimada no pasó.
*   **`NEXT_ACTION` (`job.py:1904`) gana la entrada `quota`:** «espera el reinicio de la ventana de Pro y ejecuta `job resume {id}`». `job why` y `job status --stuck` muestran así la causa real y no «no produjo contrato válido».
*   **`run.py` se pausa.** Un job estacionado cuenta como «espera a una persona», y `tick-all` devuelve `done: true` cuando todos los jobs no terminales esperan así (`factory/bin/job.py:1716`). Sin cambios, `run.py` terminaría en vez de esperar. Por eso la pausa la decide `run.py` a partir de los `quota-hit` de su propia corrida, no a partir de los jobs estacionados: tras `wait_all`, si hubo alguno, duerme hasta la hora de reinicio más tardía, llama a `job.py resume` para cada uno y vuelve al bucle sin evaluar `done`. El sueño no pasa por la rama que aplica `run_max_idle_sec` (solo corre cuando no hay spawns). Con `--once` no duerme: sale y el job queda estacionado, para reanudarlo a mano.
*   **Los patrones salen de una muestra real.** Nadie ha capturado el mensaje de `claude -p` al llegar al límite. En la Fase 1 del piloto se captura la salida real y se copian de ella los regex a `safety.quota_patterns`. Hasta entonces la detección no existe, y un job caído por cuota se identifica a mano con `stderr_tail`.

### 3. Dos pasadas por issue

*   `git tag piloto-base` fija la base. Cada pasada parte de ese tag en su propia rama desechable (`piloto/local-<n>` y `piloto/github-<n>`), de modo que la segunda no ve el código que arregló la primera.
*   **Pasada `local`:** `mode: local`; el resultado queda en la rama `factory/<id>` con `review.md`. El humano aprueba con `job approve` y la base avanza por fast-forward.
*   **Pasada `github`:** `mode: github`; la fábrica abre el PR en el repo de ProyectoIS, contra la rama desechable, y el humano aprueba con `job approve`. `do_merge` ejecuta `gh pr merge --match-head-commit`. Ninguna pasada apunta a `main`.
*   Si el repo vive en `/mnt/c` (OneDrive), `update-ref` en WSL no está verificado. El piloto corre en un clon dentro del sistema de archivos de WSL para evitarlo.

### 4. Protocolo y registro

*   **Orden de issues:** bug con test reproducible, feature chica, refactor, issue ambiguo (debe acabar en `needs-info`) y, opcionalmente, uno sobre `app/core/security.py`. Se crean y se fijan por escrito antes del primer job.
*   **Registro:** una fila por issue y por modo (campos de G5), copiada de `job.json`, `costs.jsonl` y de `job summary`. No hay instrumentación nueva.
*   **Rúbrica:** se puntúan A, B y C antes de ver el veredicto de los LLM. Se revierte el fix a mano y se comprueba que algún test falle (mutación manual).
*   **Seguimiento:** a los 7–14 días de cada merge se anotan reverts y retoques.
*   **Cierre:** tabla por issue y registro corto de la decisión. Todo se guarda en `docs/piloto/`, con el cuerpo de los issues y las rutas saneados antes de commitear.

### 5. Qué no cambia

La gate, el guard, el aprobador, la máquina de estados y los demás harnesses quedan como están. El piloto no agrega etapas ni estados; reutiliza `needs-human` con un `parked_kind` nuevo.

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
*   **Cons**: La clasificación de cada estacionamiento por cuota depende de que el humano revise `stderr_tail` y `costs.jsonl` cada vez. Un `run.py` desatendido durante una ventana agotada quema los 2 reintentos de varios jobs, y no sirve para el paso posterior a automatizar.
*   **Reason for Rejection**: Rejected by author: elegido en su lugar el cambio mínimo de código (sección 2 del Technical Plan).

### Alternative E: Script de control en `bench/` que detecta el límite sin tocar el estado

*   **Pros**: No toca `factory/bin/`, que `install` copia a todos los proyectos. Un patrón equivocado solo falla en avisar y no corrompe un job.
*   **Cons**: Detecta el límite después de que el spawn ya consumió un intento; tras 3 pérdidas el job queda estacionado igual. Mantiene dos mecanismos para saber por qué se estacionó un job: `parked_kind` y el script. Depende del mismo patrón de mensaje sin verificar.
*   **Reason for Rejection**: Rejected by author: elegido en su lugar el cambio en la fábrica, que devuelve el intento y reutiliza `parked_kind` y `resume`.

### Alternative F: Un flag nuevo para exigir humano en todo merge

*   **Pros**: Expresa la intención («en el piloto, todo lo aprueba un humano») sin depender de los tres valores de `risk`.
*   **Cons**: Agrega una clave y una rama a `human_required()` (`factory/bin/job.py:411-419`) para algo que ya se logra con `policy.human_approval.risks: ["low","medium","high"]`, y `risk` toma justo esos valores (`job.py:31`).
*   **Reason for Rejection**: Rejected by author: la configuración basta; no se cambia código para eso.

## Detailed Implementation Plan

Dos entregas con sha distinto: el **PR de cuota** a `leviitta/agentic_software_factory` (archivos 1–7) y el **piloto** (archivos 8–12). El PR de cuota se mergea primero (G7).

### Target Files to Create/Modify

#### PR de cuota (repo `agentic_software_factory`)

##### 1. `factory/bin/safety.py` (Modify)

*   **Type / Scope**: Python, valores por defecto del bloque `safety`.
*   **Proposed Changes**: Agregar a `DEFAULTS` dos claves: `quota_patterns` (lista de regex como texto, vacía) y `quota_reset_hours` (número, 5). Se completan por la misma regla de siempre: solo si el bloque `safety` existe. No agrega funciones. Motivo: `run.py` y `job.py` leen sus claves por `safety.get()`, y una clave ausente no debe romper configs ya instaladas.

##### 2. `factory/bin/run.py` (Modify)

*   **Type / Scope**: Python, bucle de ejecución y `launch()`.
*   **Proposed Changes**:
    *   `launch()` devuelve `None` como hoy, o una marca de cuota si, tras `run_agent`, el exit no es 0 o `is_error` es verdadero **y** algún regex de `safety.quota_patterns` coincide con `out` o `err`. Con la lista vacía no se evalúa nada. Un regex mal formado se ignora y se imprime un aviso una vez; no debe romper el spawn.
    *   En ese caso `launch()` llama a `job.py quota-hit <job> --output <key> --reset-at <iso>` como subproceso (igual que `tick_all`) y registra la línea en `costs.jsonl` con el campo nuevo `"quota": true`, para que el spawn no cuente como fallo en los resúmenes.
    *   Como `launch()` corre en hilos, las marcas se recogen en una lista protegida por `_WRITE`. `main()` la lee tras `wait_all`.
    *   `main()`: si hubo marcas y no es `--once` ni `--dry-run`, duerme hasta la hora de reinicio más tardía imprimiendo un latido cada `HEARTBEAT_SEC`, llama a `job.py resume <id>` por cada job marcado y hace `continue`, sin evaluar `done`. Con `--once` imprime el job y la hora estimada de reinicio y sale.
*   **Motivo:** solo `factory/bin/job` escribe `job.json`; `run.py` solo orquesta. La pausa vive aquí porque `tick-all` da `done: true` con un job estacionado (`job.py:1716`).

##### 3. `factory/bin/job.py` (Modify)

*   **Type / Scope**: Python, máquina de estados y CLI.
*   **Proposed Changes**:
    *   `cmd_quota_hit(args)` (nuevo): con `factory_lock`, carga el job, resta uno a `job["spawns"][key]` (sin bajar de 0; `key` es la ruta relativa del output, la misma que usa `make_spawn`), no toca `rounds_used`, y llama a `park_human(job, motivo, kind="quota")`. El motivo dice que se alcanzó el límite de Pro, la hora estimada de reinicio y que `job resume <id>` lo reanuda. Rechaza (`Refused`) un job que no esté en una etapa con spawn en vuelo o que ya esté estacionado.
    *   `cmd_resume`: acepta `parked_kind` `budget` o `quota`. Para `quota` devuelve el job a `parked_from` con `alloc_slot` y `transition`, como `_resume_after_budget`, pero sin consultar `spend_report`. Si la hora de reinicio estimada aún no pasó, imprime el aviso y reanuda igual (decisión del humano). `_require_budget_park` se generaliza o se duplica con el mensaje de error actualizado; se elige lo que menos líneas toque.
    *   `NEXT_ACTION["quota"]`: «espera el reinicio de la ventana de Pro y ejecuta `job resume {id}`».
    *   Tabla de comandos y validación de argumentos (`job.py:2342-2366`): registrar `quota-hit` con `<id>` posicional y las opciones `--output` y `--reset-at`.
    *   `job why` y `job status --stuck` ya leen `parked_kind` y `NEXT_ACTION`; verificar que muestran la entrada nueva sin otro cambio.
*   **Motivo:** el contador de intentos se incrementa en `make_spawn` antes de lanzar el agente (`job.py:1226-1230`); devolverlo debe hacerlo el mismo archivo que lo escribe.

##### 4. `factory/config.json` (Modify)

*   **Type / Scope**: Configuración plantilla que `install` copia.
*   **Proposed Changes**: Agregar `"quota_patterns": []` y `"quota_reset_hours": 5` al bloque `safety` (`config.json:316`). Sin patrones, el comportamiento no cambia.

##### 5. `factory/tests/test_factory.py` (Modify)

*   **Type / Scope**: Tests e2e con agentes falsos (`FAKE`).
*   **Proposed Changes**: Tests nuevos junto a los de presupuesto (`test_factory.py:746`):
    *   `quota-hit` estaciona el job con `parked_kind="quota"`, resta un intento y deja `rounds_used` igual.
    *   Tres golpes de cuota seguidos no llevan el job a «no produjo contrato válido».
    *   `resume` devuelve el job a `parked_from` y `tick` lanza el agente otra vez.
    *   `resume` y `quota-hit` rechazan jobs en otra etapa o con otro `parked_kind`.
    *   Con `quota_patterns` vacío, un agente falso que falla con el texto de límite se trata como hoy (reintento normal).
    *   Con un patrón y un agente falso que emite ese texto, `run.py --once` deja el job estacionado y sale con `quota: true` en `costs.jsonl`.
    *   Un regex mal formado no rompe el spawn.
*   **Motivo:** el selftest (`factory/bin/selftest`) corre este archivo y es el criterio de merge.

##### 6. `README.md` (Modify)

*   **Type / Scope**: Documentación de usuario.
*   **Proposed Changes**: En la sección de topes de gasto (`README.md:155-157`) y en la de diagnóstico (`README.md:199-201`), describir `parked_kind="quota"`, las dos claves nuevas de `safety`, que sin patrones no hace nada y que la pausa de `run.py` no aplica con `--once`.

##### 7. `skills/software-factory/SKILL.md` (Modify)

*   **Type / Scope**: Skill que orquesta la fábrica.
*   **Proposed Changes**: En la línea de `/factory resume` (`SKILL.md:45`), indicar que también reanuda un job estacionado por cuota (`parked_kind=quota`).

`docs/designs/factory-trustworthy.md` no se modifica: es el registro del plan anterior.

#### Piloto

##### 8. `docs/designs/piloto-real.md` (Create)

*   **Type / Scope**: Este diseño, ya aprobado.
*   **Proposed Changes**: Contenido de `design_draft.md` sin el estado `Draft`. Se registra en `docs/designs/SITEMAP.md` o `README.md` si existen.

##### 9. `docs/piloto/README.md` (Create)

*   **Type / Scope**: Protocolo operativo y registro.
*   **Proposed Changes**: Runbook de una página (matar `run.py` y su grupo de procesos, `job reject`, revertir un merge, revisar `job locks` y `factory/jobs/.lock.info`), la rúbrica A/B/C con sus umbrales, la regla de salida, la plantilla de la fila por issue y por modo, y la regla de saneado (cuerpo de issues, rutas y `guard.log`) antes de commitear.

##### 10. `docs/piloto/<issue>/` (Create, durante el piloto)

*   **Type / Scope**: Un directorio por issue y por modo.
*   **Proposed Changes**: Fila del registro, veredicto de la rúbrica, resultado de la mutación manual y seguimiento a 7–14 días. No se copian `issue.md`, `logs/*.prompt.md` ni `guard.log` sin sanear.

##### 11. En ProyectoIS, rama desechable: `factory/config.json`, `factory/checks.sh` y archivos de `install` (Create/Modify)

*   **Type / Scope**: Config del repo piloto.
*   **Proposed Changes**: Salida de `software-factory install --harness claude` más `init --write`, revisada a mano con los valores de la tabla de la sección 1. `checks.sh` ejecuta `uv run ruff` y `uv run pytest` sobre `app/` y `tests/`. En la Fase 1 se agregan los regex de `quota_patterns` desde una salida real. Nada de esto va a `main` de ProyectoIS.

##### 12. Issues en `leviitta/ProyectoIS` (Create)

*   **Type / Scope**: 3–5 issues con la etiqueta `factory`.
*   **Proposed Changes**: Un bug con test reproducible, una feature chica, un refactor, un issue ambiguo que debe acabar en `needs-info` y, opcionalmente, uno sobre `app/core/security.py`. Se fijan por escrito antes del primer job.

### Verification Plan

*   **Compilation/Build**: no aplica; Python sin compilación.
*   **Unit Tests**: `factory/bin/selftest` debe terminar en `OK` con los tests nuevos de cuota incluidos. `tests/test_installer.py` debe pasar sin cambios.
*   **Static Analysis & Linting**: el CI del repo; los perfiles de otros harnesses se regeneran con `python3 scripts/gen_agents.py` solo si cambia algún perfil (no se prevé).
*   **Test Coverage Requirement**: cada rama nueva (`quota-hit` válido, rechazado, `resume` de `quota`, patrón vacío, regex mal formado, `--once`) tiene un test.
*   **E2E/Integration**:
    *   Con `safety.quota_patterns` vacío, el selftest completo da el mismo resultado que antes del PR.
    *   En ProyectoIS: `factory/bin/job doctor` sin ERROR, `doctor --check autonomy` sin ERROR, `job canary` aprobado y `FACTORY_BENCH=1 python bench/smoke_harness.py --harness claude` verde antes del primer issue.
    *   En la Fase 1, un issue trivial con `run --once`, midiendo `/usage` antes y después, y la captura del mensaje de límite si aparece.
    *   Lo que no se puede comprobar antes del piloto: que los regex de cuota detecten el mensaje real de `claude -p`.

--------------------------------------------------------------------------------

*Drafted with EGM*
