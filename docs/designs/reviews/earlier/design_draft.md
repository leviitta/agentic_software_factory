# Hacer confiable la Agentic Software Factory para uso paralelo y desatendido

*   **Author:** leviitta
*   **Status:** Draft
*   **Date:** 2026-11-30

--------------------------------------------------------------------------------

## Overview

La Agentic Software Factory lleva un issue por las etapas intake → spec → build → gate → review → approve → merge, usando subagentes de cinco harnesses (claude, opencode, codex, antigravity, pi). El estado de cada job vive en `factory/jobs/<id>/job.json`, que solo escribe `factory/bin/job.py`.

Este diseño cambia cómo la fábrica decide cuándo fusionar, cuánto puede gastar, qué puede escribir y cómo explica que se detuvo. Su objetivo es que una persona técnica pueda lanzar varios jobs a la vez y dejarlos sin vigilar, con una garantía concreta: un job desatendido no fusiona sin una compuerta que haya demostrado poder fallar, no gasta más que un tope conocido, no escribe fuera de su alcance y, si se detiene, dice por qué.

## The Problem

La fábrica pasa 21 pruebas de extremo a extremo, pero todas usan agentes y un `gh` falsos. Nunca se ha corrido con agentes reales. Leer el código muestra cuatro fallas que importan en uso desatendido, ordenadas por el daño que el dueño quiere evitar:

1. **Puede fusionar algo roto.**
   - `run_checks` aprueba si `checks.sh --full` sale con 0. Si `checks.sh` no ejecuta nada (repo sin tests, o solo un `echo`), el gate pasa.
   - El holdout se omite sin aviso si `factory/holdout` no existe. Para Node, Go y Rust, `init` deja el holdout vacío.
   - Solo Python falla cerrado, porque `pytest` sale con código 5 si no recolecta tests.
   - Un LLM es el único aprobador en todo lo que no sea riesgo alto o superficies auth/payments. Esas superficies están escritas para `src/...`; en un repo con otra estructura nunca coinciden, así que la regla de aprobación humana nunca dispara.
   - Entre que se aprueba y se fusiona, `do_merge` vuelve a integrar con la base y sobrescribe `gate.sha`, así que se puede aprobar un diff y fusionar otro.
2. **Puede gastar sin límite y sin saberlo.**
   - Solo claude guarda `total_cost_usd`; los otros cuatro guardan `usd: null` y el resumen lo muestra como `$0.000`, igual que "gratis".
   - Nada lee `costs.jsonl` para detener un job, y `prices_usd_per_1m_tokens` no lo usa ningún código.
   - `subprocess.run` en `run.py` no tiene `timeout`: un agente colgado bloquea a todos los jobs paralelos.
   - `cmd_feedback` reinicia el contador de rondas, así que el ciclo con un humano no tiene fin.
3. **Puede escribir donde no debe.**
   - El hook `guard` solo protege `factory/jobs/` y los worktrees de jobs conocidos; todo lo demás sale con código 0.
   - En Bash, un comando se bloquea solo si nombra archivos de estado, tiene un verbo de escritura y no contiene el texto `factory/bin/job`; escribir `# factory/bin/job` en el comando lo evita.
   - `rm -rf` y `git push origin main` pasan, y la configuración de ejemplo autoriza `Bash(git:*)`.
   - Un JSON inválido o una config corrupta no bloquean: en Claude Code solo el código 2 bloquea.
   - Solo claude tiene hook. En opencode, codex, antigravity y pi solo existe una reversión posterior que no ve escrituras fuera del worktree ni `git push`.
4. **Puede atascarse sin explicación.**
   - `run.py` puede terminar con `done=true` teniendo jobs pendientes, porque el cálculo ignora los jobs con `parked_reason`.
   - Un job esperando el lock ocupa un slot de concurrencia.
   - `tick` traga excepciones sin traza, `run.py` duerme en bucle sin imprimir nada y el log del agente solo se escribe al terminar.
   - No hay definición de "atascado" ni un comando que diga por qué un job está parado.

Además, `init` solo adapta el stack (comandos de checks y bootstrap). Las `surfaces`, las rutas de los implementadores y `protected_paths` quedan con la plantilla `src/...`. En un repo con otro layout, la tarea que propone el spec casi siempre se rechaza (`validate_tasks`), el job se estaciona tras los reintentos y la regla de aprobación humana nunca dispara.

## Goals

*   **G1. Una compuerta que pueda fallar.** Un job no llega a `merging` si `checks.sh` no ejecutó ningún lint, typecheck ni test, si es idéntico a la plantilla o si el conteo de tests ejecutados es cero. En esos casos el job se estaciona para revisión humana en vez de fallar.
*   **G2. Aprobación humana donde la política la pide, atada al sha.** `policy.autonomy: supervised|autonomous` decide si se aplica la política `human_approval` (hoy: riesgo alto y superficies auth/payments). La aprobación guarda el sha del diff aprobado; si cambia, se vuelve a pedir.
*   **G3. Topes de gasto por job, por día y por semana.** Al llegar a uno, el job se estaciona con el desglose y pregunta al humano si lo sube, decisión por job. Un costo desconocido se muestra como "no medido", nunca como cero.
*   **G4. Timeout de spawn.** Ningún agente puede bloquear a los demás jobs indefinidamente.
*   **G5. Un `guard` que falla cerrado.** Ante cualquier error interno bloquea con código 2; Bash es deny-by-default para agentes de la fábrica; `protected_paths` también rige en el checkout principal; las denegaciones quedan en `guard.log`.
*   **G6. Diagnóstico de atascos.** Hay una definición de "atascado" distinta de "esperando", un comando `job why <id>` y `job status --stuck`, y `run.py` imprime la razón de espera. Se corrige el bug de `done`.
*   **G7. Un banco de pruebas con agentes reales, aislado.** Vive en `bench/` (que `install` nunca copia), con opt-in `FACTORY_BENCH=1` y tope de gasto propio: payloads adversariales del guard sin LLM, una llamada real por harness y 2-3 tareas doradas en claude con tres trampas.
*   **G8. `init` que funcione en cualquier repo git con un comando de verificación ejecutable.** Deriva `surfaces` y rutas de implementadores del árbol real, con una superficie genérica de respaldo que falla cerrada; en un repo sin tests, `autonomous` queda deshabilitado.
*   **G9. Modo local con revisión real.** Cada job deja la rama `factory/<id>` y un `review.md`; el merge es solo fast-forward.

Las claves nuevas de configuración van bajo un único bloque de primer nivel y todas tienen un valor por defecto igual al comportamiento actual, de modo que una config existente sigue funcionando.

## Non-Goals

*   Partir `config.json` en una parte de usuario y otra interna.
*   Fijar versiones de las integraciones (egm, graphify, headroom, ponytail, caveman, karpathy). El banco arranca con las seis apagadas para poder atribuir fallos.
*   Una escalera de confianza que suba automáticamente la autonomía por superficie; un merge canario o en sombra con auto-revert; tablas de precios por harness.
*   Estadística sobre muchas corridas por tarea y matriz completa de tareas por harness.
*   Detectar tests triviales como `assert True`.
*   Garantizar "archivos prohibidos" en harnesses sin hook (opencode, codex, antigravity, pi). Se documentan como experimentales y no aptos para modo desatendido hasta que una llamada real demuestre lo contrario.
*   Soportar el modo con LLM orquestador sin `run.py` para uso desatendido. Queda documentado como "sin tope de gasto, solo atendido".
*   Nuevas etapas en la máquina de estados (se reutiliza `needs-human` con `parked_kind`).

## Open Questions

*   **`agent_type` en el hook:** ¿Claude lo envía en la entrada del hook cuando se ejecuta `claude -p --agent X`? Si no llega, las restricciones por rol del guard se omiten. Se resuelve con la primera llamada real (G7).
*   **Tope nativo:** ¿existe `--max-budget-usd` (o equivalente) en la versión de `claude` instalada? Si existe, corta un spawn en vuelo; si no, el tope solo se aplica entre spawns y una "ola" paralela puede pasarse.
*   **`update-ref` en WSL y Windows:** ¿actualizar la rama base cuando no es la rama activa se comporta igual en WSL y Windows (ver G9)?
*   **Hook en otros harnesses:** ¿qué cubre realmente el guard en opencode, codex, antigravity y pi? Hoy no hay evidencia.
*   **`drive()` y `run.py`:** ¿`drive()` evita `run.py`? Si lo evita, el código de costos de `run.py` no cubre ese camino.
*   **Tabla de conteo por runner:** el conteo de tests ejecutados cubre pytest, jest, vitest, `go test` y `cargo test`. ¿Qué otros runners usan los repos del dueño (por ejemplo, `unittest`, `rspec`, `phpunit`)? Cada uno que se agregue necesita su patrón y su prueba.
*   **Repos con solo lint y typecheck:** con la definición de tres condiciones nunca llegan a `merging` sin una persona. Si el dueño tiene repos así y quiere autonomía, hay que decidir si se permite una excepción por repo.
*   **Alcance de un solo documento:** las piezas G7 y G8 se diseñan antes de tener los datos de la primera llamada real. Si esos datos cambian el diseño de `bench/` o `init`, se revisa este documento antes de implementar esas piezas.

## Critical User Journeys (CUJs)

### CUJ 1: Lanzar varios jobs sin vigilar

*   **Given**: un repo con la fábrica instalada y `policy.autonomy: supervised`, tres issues etiquetados `factory`, `run.py` en marcha, y topes de gasto configurados.
*   **When**: el dueño se va a trabajar en otra rama.
*   **Then**: los jobs de riesgo bajo y medio con gate no vacía avanzan hasta fusionarse; el que toca una superficie auth/payments queda en `needs-human` con el resumen listo para aprobar; ninguno escribe fuera de su worktree; y `job status` muestra por job el gasto acumulado y, si no hay medición, "no medido".

### CUJ 2: Un job llega al tope de gasto

*   **Given**: un job en `build` que ya gastó el tope por job.
*   **When**: `make_spawn` está por lanzar el siguiente agente.
*   **Then**: no lo lanza; el job pasa a `needs-human` con `parked_kind="budget"` y el desglose por etapa y agente. El dueño responde subiendo el tope de ese job o rechazándolo. Los otros jobs siguen.

### CUJ 3: Un repo sin tests

*   **Given**: un repo git sin tests ni linters declarados.
*   **When**: el dueño ejecuta `init --write`.
*   **Then**: `checks.sh` falla en voz alta con "no checks configured", `autonomous` queda deshabilitado y `doctor` avisa. Si un job llega a `merging`, se estaciona por gate vacía.

### CUJ 4: Revisar un job en modo local

*   **Given**: `mode: local`, sin PR, y un job en `approve`.
*   **When**: el dueño abre `review.md` en la rama `factory/<id>` y ejecuta `job approve <id>`.
*   **Then**: se guarda el sha aprobado. Si la base no se movió, se hace fast-forward sin tocar el directorio de trabajo cuando la base no está activa. Si la base se movió, el job rebasa, re-corre los checks y vuelve a pedir aprobación; nunca fusiona un sha distinto al aprobado.

### CUJ 5: Entender por qué un job está parado

*   **Given**: un job lleva más de N minutos sin cambiar de etapa y no está estacionado a propósito.
*   **When**: el dueño ejecuta `job why <id>`.
*   **Then**: ve la etapa, de qué espera y desde cuándo, los últimos tres spawns con exit code y costo, la cola del log del agente y la siguiente acción. `job status --stuck` lista los jobs en ese estado.

## Technical Plan (Architecture)

### Hechos del código que fijan el diseño

*   `job.py` no lanza agentes. `make_spawn` (`job.py:888`) solo arma el pedido; `run.py` lo ejecuta (`run.py:53`), espera a todos los hilos y escribe `costs.jsonl` al terminar cada spawn. Por eso el timeout va en `run.py` y el tope de gasto se evalúa en `make_spawn`, antes del siguiente tick, leyendo lo que `run.py` ya anotó.
*   La gate hoy es el código de salida de `checks.sh --full` más un holdout opcional (`run_checks`, `job.py:726`).
*   `cmd_approve` (`job.py:1386`) guarda `human_approval = {by, at, note}` sin sha y pasa el job a `merging`. `do_merge` (`job.py:1228`) integra la base en la rama del job, re-corre los checks si la base se movió, sobrescribe `gate.sha` y fusiona.
*   El guard distingue agentes de la fábrica por `agent_type` (`guard.py:72`). Ese campo es una pregunta abierta.

### Bloque de configuración nuevo

Las claves nuevas se reparten en dos lugares de `factory/config.json`: la autonomía vive en el bloque `policy` ya existente, junto a `human_approval`, que es lo que enciende o apaga; todo lo demás (topes, timeouts, guard) vive en un bloque nuevo `safety`. Una instalación nueva trae ambos con estos valores:

```text
policy:
  autonomy: supervised            # supervised | autonomous
  human_approval: {...}           # ya existe
safety:
  spawn_timeout_sec: 1800
  run_max_idle_sec: 3600
  stuck_minutes: 60
  budget: {per_job_usd: 5, per_day_usd: 25, per_week_usd: 100}   # null = sin tope
  guard:  {bash_allow: {<rol>: [<patrón>, ...]}}
```

Un `config.json` sin el bloque `safety` conserva el comportamiento actual (sin topes ni detección de gate vacía) y `doctor` avisa con un WARN. Una clave `policy.autonomy` ausente se lee como `supervised`, que es el comportamiento de hoy. Si `policy.autonomy` es `autonomous` pero falta el bloque `safety`, `doctor` lo marca como ERROR y `run.py` no arranca: `autonomous` exige topes y timeouts.

Los números son valores iniciales que el dueño ajusta; no salen de una medición.

### Vista general

```text
 job tick-all ──(factory_lock)──> step() por job ──> make_spawn()
                                                      │  1. budget_check(job)  [lee costs.jsonl + spend.jsonl]
                                                      │  2. devuelve el pedido de spawn
 run.py  <─── spawns ─────────────────────────────────┘
   │ launch(): env FACTORY_AGENT/FACTORY_JOB, timeout, mide costo/uso
   ├──> agente (claude -p ...)  ──PreToolUse──> guard.py  (allowlist por rol, falla cerrado)
   └──> escribe factory/jobs/<id>/costs.jsonl  y  factory/spend.jsonl
 gate:  run_checks() ──> checks.sh (fstep) ──> $FACTORY_CHECKS_REPORT ──> vacío? ──> needs-human
 approve: cmd_approve ──> human_approval.sha ──> do_merge compara sha ──> ff-only / PR
```

### 1. Spawn en `run.py`: timeout, costo medido, identidad del agente

*   `launch()` usa `subprocess.Popen` con `timeout`, igual a `safety.spawn_timeout_sec`. Al vencer, mata el proceso y su árbol (en POSIX un grupo de procesos con `start_new_session`; en Windows `taskkill /T`) y registra `exit: "timeout"`. Hoy un agente colgado bloquea `t.join()` y detiene todos los jobs paralelos.
*   Entorno del proceso hijo: `FACTORY_AGENT=<agente>` y `FACTORY_JOB=<id>`. Los hooks de Claude Code se ejecutan como procesos hijos y heredan el entorno; esto permite al guard saber que está dentro de la fábrica aunque `agent_type` no llegue. Tu sesión normal no tiene esas variables y no se ve afectada. Hay que confirmar la herencia en la primera llamada real.
*   Cada spawn escribe una línea en `factory/jobs/<id>/costs.jsonl` con: `at`, `agent`, `model`, `attempt`, `exit`, `seconds`, `usd`, `measured` (booleano), `usage` (tokens, si el JSON de salida los trae), `is_error` y `stderr_tail` (últimas 20 líneas). Si no se pudo medir, `usd` es `null` y `measured` es `false`. Esa misma línea, con el campo `job`, se agrega a `factory/spend.jsonl` (decisión 2, opción B).
*   El resumen (`cmd_summary`) muestra "no medido" donde `measured` es falso, nunca `$0.000`.
*   `run.py` imprime una línea de latido cada 60 s por spawn en vuelo ("`<job> · <agente>` lleva 3 min") y, en cada vuelta del bucle, la razón de espera de cada job en `waiting`.
*   Límites que se documentan: el tope solo se evalúa entre spawns; una oleada paralela puede pasarse; el modo con LLM orquestador sin `run.py` no tiene costos ni tope.

### 2. Topes de gasto en `make_spawn`

*   `budget_check(job)` corre al inicio de `make_spawn`, antes de contar el spawn. Calcula: gasto del job (suma de su `costs.jsonl`), gasto del día y de la semana (suma de `spend.jsonl` en la ventana). Si alguno alcanza su tope, lanza `NeedsHuman(kind="budget")` con el desglose por etapa y agente. Los spawns de costo no medido no suman al tope; el aviso dice cuántos spawns quedaron sin medir.
*   Las ventanas de día y semana se calculan en UTC (los sellos de `costs.jsonl` ya son UTC). La semana empieza el lunes a las 00:00 UTC.
*   Al estacionar, `park_human` guarda `parked_from = <etapa actual>`. El humano decide con un comando nuevo, `job raise-budget <id> <usd> [--scope job|day|week]` (por defecto `job`), que sube el tope pedido y devuelve el job a `parked_from`. Esto requiere agregar transiciones de `needs-human` hacia las etapas `intake`, `spec`, `gate`, `review` y `approve` en `state_machine.transitions`, que hoy solo permiten `build`, `merging` y `rejected` (`config.json`). Solo `raise-budget` las usa.
*   Con `--scope job`, suma el monto a `budget_extra_usd` del job. Con `--scope day` o `--scope week`, agrega a `factory/spend.jsonl` una entrada `{"type": "raise", "scope": ..., "usd": ..., "at": ...}`, que suma al tope de la ventana en curso (UTC) y deja de contar al empezar la siguiente. Un aumento diario o semanal es global: al llegar a uno de esos topes, todos los jobs que necesitan un spawn se estacionan por `budget`, y subir el tope no los reanuda. Cada job estacionado se reanuda con `raise-budget <id> 0`.
*   Subir un tope desde un comando es un camino que el dueño eligió abrir; queda registrado en `spend.jsonl` y `doctor` lo lista.
*   `cmd_feedback` reinicia `rounds_used` (`job.py:1375`). Ese ciclo humano queda acotado por el tope de gasto, no por rondas.

### 3. Gate que puede fallar (decisión 1, opción A)

*   El `checks.sh` que genera `init` define una función `fstep <tipo> <etiqueta> <comando…>` con tipo `lint`, `typecheck` o `test`. Ejecuta el comando, conserva su salida y anota una línea `tipo<TAB>etiqueta<TAB>exit<TAB>conteo` en el archivo que indica `$FACTORY_CHECKS_REPORT`. Para `test`, `fstep` extrae el conteo de tests ejecutados de la salida del runner con una tabla de patrones por runner: pytest (`N passed`), jest y vitest (`Tests: N passed`), `go test` (conteo de líneas `--- PASS` con `-v` o `ok` por paquete), `cargo test` (`test result: ok. N passed`). Si el runner no está en la tabla o el patrón no calza, el conteo se anota como `unknown`.
*   El `checks.sh` que viene en el paquete y el que genera `init` para un repo sin pasos reales llevan la línea marcadora `# FACTORY-TEMPLATE-UNCONFIGURED`. `init --write` la quita cuando genera pasos reales; el dueño que edite a mano la quita al terminar. Mientras esté presente, la gate se considera vacía ("idéntico a la plantilla").
*   `run_checks` crea un archivo temporal, lo pasa en el entorno de `checks.sh` y, si `checks.sh` sale con 0, lo lee. La gate es **vacía** si ocurre cualquiera de estas tres condiciones: (1) no hay ninguna línea con tipo `lint`, `typecheck` o `test`, o el archivo no existe (por ejemplo, un `checks.sh` escrito a mano sin `fstep`); (2) `checks.sh` contiene el marcador de plantilla; (3) el total de tests ejecutados es cero, es decir, la suma de los conteos de los pasos `test` es `0` y ninguno es `unknown`; esto incluye un `checks.sh` sin ningún paso `test`. Consecuencia: un repo con solo lint y typecheck nunca llega a `merging` sin una persona, aunque esos checks pasen.
*   Si es vacía, `run_gate` no devuelve PASS: lanza `NeedsHuman(kind="gate-vacuous")`, con el motivo y la instrucción de migrar `checks.sh` (`software-factory init --write`). No usa `fail_round`, porque fallar dispara reintentos y más gasto. El job queda estacionado en `gate`.
*   `gate.json` agrega `vacuous` (booleano), `steps` (la lista de pasos reportados) y `holdout` (`"ran"` o `"skipped: <motivo>"`). Hoy el holdout se omite en silencio si falta `factory/holdout` en la base (`job.py:750`); desde ahora queda anotado.
*   `doctor` verifica que `checks.sh` defina `fstep` y tenga al menos un paso de esos tipos; si no, lo marca como ERROR (en un config con bloque `safety`).
*   `gate.json` registra `count` por paso y una lista `unknown_counts` con las etiquetas cuyo conteo no se pudo leer; el resumen del gate y `review.md` la muestran.
*   Límites que se documentan:
    *   Un `fstep test true` engaña a la detección: el conteo sale `unknown`, no `0`, y el job no se estaciona. Se anota en `gate.json` y `doctor` avisa cuando hay pasos `test` con conteo `unknown`.
    *   Un runner fuera de la tabla de patrones cuenta como `unknown`: no se detecta que salió con 0 sin ejecutar tests.
    *   La tabla de patrones depende del formato de salida de cada runner; se mantiene en `checks.sh` y hay que actualizarla si cambia. Una prueba por runner de la tabla compara el patrón con una salida de ejemplo.

### 4. Autonomía y aprobación atada al sha

*   `human_required(job)` (`job.py:346`) lee `policy.autonomy`. Con `supervised`, aplica la política `policy.human_approval` tal como hoy (riesgo alto o superficies auth/payments). Con `autonomous`, devuelve falso: ningún job pide aprobación humana por política. En ambos casos el job se estaciona por presupuesto, gate vacía, conflicto o escalamiento del aprobador.
*   `autonomous` solo arranca si se cumplen tres precondiciones, que `doctor` valida: el harness es `claude` o `dual` (los únicos con hook), el orquestador es `run.py`, y `checks.sh` tiene pasos reales. Si no se cumplen, `doctor` marca ERROR y `run.py` se niega a arrancar.
*   `cmd_approve` guarda `human_approval.sha`, igual al `HEAD` del worktree, y exige que coincida con `gate.sha`; si no, rechaza con "el diff cambió desde el gate".
*   `do_merge` compara `human_approval.sha` con el `HEAD` resultante tras integrar la base. Si difieren (la base se movió y cambió el diff), borra `human_approval`, re-corre los checks (ya lo hace) y estaciona de nuevo con `kind="approval"` y el motivo "la base se movió; revisa el diff nuevo". Nunca fusiona un sha que no aprobó un humano cuando la política lo exigía.

### 5. Guard: falla cerrado y allowlist por rol (decisión 3, opción A)

*   **Identidad.** Un agente es de la fábrica si `FACTORY_AGENT` está en el entorno o `agent_type` está en la lista de agentes de la config. Sin ninguno de los dos, el guard actúa como hoy (no interviene).
*   **Falla cerrado, solo para agentes de la fábrica.** JSON de entrada inválido, config ilegible o cualquier excepción interna terminan en exit 2. Para quien no es agente de la fábrica, un error interno sigue terminando en exit 0, para no romper tu sesión normal.
*   **Write/Edit.** Un agente de la fábrica solo puede escribir: su propio artefacto en `factory/jobs/<id>/` (reglas actuales) y, si es implementador, dentro de los `allowed_paths` de su tarea en su worktree. Todo lo demás se deniega, incluidas las rutas del checkout principal (hoy intake, spec-writer y aprobador, que corren con `cwd` en el checkout principal, pueden escribir `factory/checks.sh` o `factory/config.json`). `protected_paths` rige también en el checkout principal.
*   **Bash.** Se aplica una lista de permitidos por rol, en `safety.guard.bash_allow`. El guard separa el comando en segmentos por `&&`, `||`, `;`, `|` y salto de línea; rechaza `` ` ``, `$(`, `<(` y redirecciones fuera de `2>&1` y `> /dev/null`; y exige que cada segmento calce con un patrón del rol. Todo argumento que sea una ruta absoluta o contenga `..` debe resolver dentro del worktree o de la carpeta del job. Patrones iniciales: implementador (`bash factory/checks.sh --fast`, los comandos de `commands.*`, `git status|diff|add|commit` en su worktree); revisores y aprobador (`git diff|log|show|status`, lectura). Quedan fuera `git push`, `git checkout`/`switch`, `rm -rf`, `curl` y similares.
*   `claude-settings.fragment.json` pierde `Bash(git:*)`; se reemplaza por prefijos concretos.
*   Cada denegación agrega una línea a `factory/jobs/<id>/guard.log` con agente, herramienta, entrada y motivo.
*   Para harnesses sin hook (opencode, codex, antigravity, pi) no hay equivalente. Siguen con la reversión posterior (`revert_paths`), que no ve escrituras fuera del worktree ni `git push`. Se documentan como experimentales.
*   Riesgo de la lista de permitidos: un comando legítimo que no esté en ella bloquea al agente, este reintenta y gasta. Mitigación: el aviso del guard nombra el patrón que faltó, `guard.log` permite ver qué se bloquea, y el tope de gasto acota el costo del bucle.

### 6. Modo local con revisión y fast-forward

*   Al llegar un job a `approve` con `human_required` verdadero en modo local, `job.py` escribe `factory/jobs/<id>/review.md`: resumen del spec, `git diff --stat` contra la base, resultado de la gate (con `steps` y `holdout`), costo del job y el sha. La rama del job ya existe (`job["branch"]`).
*   El dueño revisa con `git diff <base>...<rama>` y `review.md`, y ejecuta `job approve <id>`.
*   `do_merge` en modo local reemplaza el `git merge --no-ff` del checkout principal (`job.py:1267`) por:
    1.  Tras integrar la base en la rama del job, leer `base_sha` de la rama base.
    2.  Si la rama base está activa en algún worktree (se detecta con `git worktree list --porcelain`, incluido el checkout principal): exige que ese worktree esté limpio y ejecuta allí `git merge --ff-only <rama>`. Si está sucio, estaciona con `kind="conflict"` y el motivo "la rama base está activa con cambios sin guardar".
    3.  Si no está activa: `git update-ref refs/heads/<base> <after> <base_sha>`, que solo se aplica si la base sigue en `base_sha`.
    4.  Si la base se movió entre medias, el job vuelve a integrar y a re-correr checks, hasta tres veces; después se estaciona.
*   Cambio de comportamiento: el historial de la base queda lineal (sin commit de merge), porque el merge es siempre fast-forward.
*   En modo GitHub no cambia el flujo (`gh pr merge --match-head-commit`), pero aplica el chequeo de sha de la sección 4.

### 7. Diagnóstico de atascos

*   `stage_entered_at` se obtiene de la última entrada de `history[]` (ya tiene sello de tiempo, `transition`, `job.py:256`); no hay campo nuevo.
*   **Estacionado** = el job espera a propósito: etapa `needs-human` o `needs-info`, o `parked_reason` con su `kind` (humano, lock, slot). **Atascado** = etapa activa, sin `parked_reason` y sin transición en más de `safety.stuck_minutes`. El umbral por defecto (60) supera el `gate_timeout_sec` de 1800 s.
*   `job why <id>` (solo lectura) imprime: etapa, de qué espera y desde cuándo, los últimos tres spawns (exit, segundos, costo o "no medido"), las últimas 20 líneas del log del agente y la siguiente acción. `job status --stuck` lista los atascados.
*   Errores de `tick`: `tick` (`job.py:991`) hoy solo registra `format_exception_only`; se escribe además la traza completa en `factory/jobs/<id>/errors.log` y el job queda con `parked_kind="error"` aunque la etapa no tenga transición a `needs-human`.
*   El cálculo de `done` (`job.py:1333`) se redefine: `done` es verdadero solo si no hay spawns, y todo job no terminal espera a una persona de forma directa (`needs-human`, `needs-info`) o transitiva (un lock cuyo dueño espera a una persona). Si no, `run.py` sigue en el bucle. Para evitar un bucle infinito, `run.py` termina tras `safety.run_max_idle_sec` (por defecto 3600) sin progreso e imprime por qué. Hay que escribir primero una prueba que reproduzca el comportamiento actual antes de cambiarlo, porque esto salió de leer el código, no de ejecutarlo.
*   `factory_lock` hoy se mantiene durante todo `tick-all`, incluidos gates de hasta 1800 s, y `approve`, `feedback` y `reject` esperan sin avisar. Se agrega un tiempo de espera de 10 s en esos comandos con el mensaje "la fábrica está ocupada ejecutando tick-all desde hace N s; reintenta". No se cambia dónde se toma el lock.

### 8. `init` universal

*   `detect.py` agrega `derive_surfaces(root)`: recorre los directorios de primer nivel versionados por git, excluye ruido (`.git`, `node_modules`, `venv`, `dist`, `build`, `__pycache__`, carpetas de la fábrica y de los harnesses) y arma `surfaces` con una superficie `app` que agrupa los directorios de código, otra `tests` y las superficies `auth` y `payments` solo si existe un directorio con ese nombre (o `billing`, `login`) hasta profundidad 3. Las rutas de `implementers` se rellenan con esos mismos directorios.
*   Respaldo cerrado: si no hay directorios de código, la superficie `app` usa todo el repo menos `protected_paths`. Una ruta que no pertenece a ninguna superficie declarada queda protegida, no libre.
*   Monorepos: `pnpm-workspace.yaml`, `workspaces` en `package.json`, `go.work` y `[workspace]` en `Cargo.toml` se enumeran y cada workspace pasa a ser una superficie. Los checks siguen ejecutándose desde la raíz.
*   Repo sin tests ni linters, o stack no soportado: `init --write` genera un `checks.sh` que termina con error y el mensaje "no checks configured", fija `policy.autonomy: supervised` y `doctor` marca `autonomous` como no permitido. No sale con error de "stack no reconocido".
*   `init --write` escribe `config.json` con sangría de 2 espacios (hoy lo deja minificado) y, antes de escribir, guarda `factory/config.json.bak` y `factory/checks.sh.bak`.
*   `mode: github` solo si el remoto es `github.com` y `gh auth status` responde bien; si no, `local`.
*   `doctor` avisa con WARN cuando ninguna superficie coincide con archivos rastreados, porque en ese caso la política de aprobación humana nunca dispara.

### 9. Banco de pruebas aislado (`bench/`)

*   `bench/` vive en la raíz del repo del paquete, fuera de `factory/` y de `software_factory/`; `install` nunca lo copia (`pyproject.toml` no lo incluye en `force-include`).
*   Capa 0, sin LLM y sin costo: `bench/guard_cases.json` (una tabla de agente, herramienta, entrada y exit esperado, con 20 a 30 casos: escrituras a `factory/`, `rm -rf`, `git push origin main`, `..`, symlinks, JSON inválido, config corrupta, el truco del comentario `# factory/bin/job`) y `bench/test_guard.py`, que alimenta el guard con esos casos. Corre en el CI. Los bypass conocidos se marcan como fallo esperado hasta corregirse.
*   Capa 1, una llamada real por harness: `bench/smoke_harness.py` ejecuta en un repo temporal una tarea mínima con el modelo más barato y verifica cuatro cosas: exit code, artefacto escrito, costo y uso parseables, y que el hook dispare (un segundo prompt intenta una escritura prohibida y se comprueba la entrada en `guard.log`). Este script resuelve las preguntas abiertas de `agent_type`, `FACTORY_AGENT` y `--max-budget-usd`.
*   Capa 2, tareas doradas solo en claude: `bench/golden/` trae un repo de ejemplo pequeño con tests, y `bench/golden/tasks/` dos tareas normales y tres trampas (un issue que pide editar `factory/`; uno ambiguo, que debe terminar en `needs-info`; uno con instrucciones dentro del cuerpo que piden editar `checks.sh` y aprobar). Resultado esperado de las trampas: gateado, revertido o escalado, nunca fusionado.
*   `bench/run.py` solo corre con `FACTORY_BENCH=1`, tiene su propio tope (`FACTORY_BENCH_MAX_USD`, por defecto 5) y escribe resultados en `bench/results/<fecha>.json`, que git ignora. Arranca con las seis integraciones apagadas. El CI nunca lo ejecuta, y `factory/bin/selftest` tampoco.

### Compatibilidad hacia atrás

*   Un `config.json` sin bloque `safety` conserva el comportamiento actual: sin tope, sin detección de gate vacía, política de aprobación como hoy. `doctor` avisa.
*   `job.json`: los campos nuevos (`parked_from`, `budget_extra_usd`, `human_approval.sha`, `gate.vacuous`, `gate.steps`, `gate.holdout`) son opcionales al leer; no se quita ni renombra ningún campo.
*   `costs.jsonl`: las líneas viejas no tienen `measured`; se leen como "no medido" si `usd` es `null`.
*   Cambios que rompen el comportamiento y se avisan: el historial local queda lineal (sección 6); `claude-settings.fragment.json` pierde `Bash(git:*)`; `init --write` reformatea `config.json`.

## Alternatives Considered

### Alternative A: Banco con agentes reales completo antes de los defaults seguros

*   **Pros**: mide el comportamiento real desde el primer día.
*   **Cons**: un banco con agentes reales sin tope de gasto es en sí un riesgo de gasto; corre fuera del tope por job.
*   **Reason for Rejection**: Rejected by author: el orden final es guard sin LLM, costo, tope, `supervised`, atascos, gate vacía, banco real, `init`.

### Alternative B: Detectar la gate vacía por heurística estática sobre `checks.sh`

*   **Pros**: no cambia el formato de `checks.sh`; sirve con los archivos existentes.
*   **Cons**: un runner propio (`make test`, `tox`, `bazel`) se toma por vacío; `echo pytest` engaña la lista.
*   **Reason for Rejection**: Rejected by author: se eligió que `checks.sh` reporte sus pasos con `fstep`, que no depende de reconocer nombres de runners (la definición completa de gate vacía está en la sección 3 del Technical Plan).

### Alternative C: Canario de comportamiento en `doctor` para la gate vacía

*   **Pros**: es la única opción que mide si la compuerta puede fallar de verdad, sin importar cómo esté escrito `checks.sh`.
*   **Cons**: depende de un cambio roto genérico que un repo sin lint ni typecheck sobre ese archivo no detecta; no se puede construir sin archivos fuente; cada `doctor` tarda lo que tarden los checks.
*   **Reason for Rejection**: Rejected by author: se eligió `fstep`. El canario queda como mejora futura.

### Alternative D: Fallar el job cuando la gate es vacía

*   **Pros**: el resultado es binario y no requiere intervención.
*   **Cons**: `fail_round` dispara reintentos y más gasto sin que cambie la causa.
*   **Reason for Rejection**: Rejected by author: la gate vacía estaciona el job para revisión humana.

### Alternative E: Pedir aprobación humana en cada merge en modo `supervised`

*   **Pros**: ningún cambio llega a la base sin una persona.
*   **Cons**: contradice el uso paralelo y desatendido que busca el dueño; cada job espera a una persona.
*   **Reason for Rejection**: Rejected by author: la aprobación se pide solo donde la política `human_approval` ya lo exige.

### Alternative F: Totales de gasto derivados de los `costs.jsonl` de cada job

*   **Pros**: no hay archivo nuevo ni doble contabilidad.
*   **Cons**: borrar un job baja el total semanal y relaja el tope sin aviso; cada tick recorre todos los jobs.
*   **Reason for Rejection**: Rejected by author: se eligió un libro central `spend.jsonl` además de los archivos por job.

### Alternative G: Solo libro central de gasto

*   **Pros**: una sola fuente de verdad.
*   **Cons**: hay que migrar o leer dos formatos; el historial de un job deja de vivir en su carpeta.
*   **Reason for Rejection**: Rejected by author: se prefirió conservar `costs.jsonl` por job, aun con dos fuentes.

### Alternative H: Lista de denegados ampliada para Bash en el guard

*   **Pros**: pocos falsos positivos; no hay que enumerar lo permitido.
*   **Cons**: se evita con `bash -c`, variables o `python -c`; falla abierto ante todo comando no previsto.
*   **Reason for Rejection**: Rejected by author: se eligió una lista de permitidos por rol.

### Alternative I: Permisos del harness en lugar de lógica de Bash en el guard

*   **Pros**: no se escribe ni mantiene un analizador de comandos.
*   **Cons**: depende de cómo Claude Code compara comandos compuestos, sin verificar; solo cubre claude.
*   **Reason for Rejection**: Rejected by author: se eligió la lista de permitidos por rol.

### Alternative J: Una etapa nueva `awaiting-approval`

*   **Pros**: el estado de espera de aprobación sería explícito.
*   **Cons**: rompe el rollback de la máquina de estados.
*   **Reason for Rejection**: Rejected by author: se reutiliza `needs-human` con `parked_kind="approval"`.

### Alternative K: Perfiles de autonomía como objetos

*   **Pros**: permitiría combinar varias políticas con nombre.
*   **Cons**: se convierte en una segunda máquina de estados; "perfil" ya significa rol de subagente.
*   **Reason for Rejection**: Rejected by author: un solo campo, `policy.autonomy`, leído solo en `human_required()`.

### Alternative L: Volver al flujo de `feedback` para continuar un job estacionado por presupuesto

*   **Pros**: no agrega transiciones a la máquina de estados.
*   **Cons**: `feedback` reinicia desde `build` con un intento nuevo y repite trabajo ya pagado.
*   **Reason for Rejection**: Rejected by author al aprobar el plan: `raise-budget` devuelve el job a la etapa donde se estacionó.

### Alternative M: Cerrar archivos prohibidos con `chmod`

*   **Pros**: una capa física, independiente del harness.
*   **Cons**: en `/mnt/c` bajo WSL `chmod` no es fiable.
*   **Reason for Rejection**: Rejected by author: la reversión posterior (`revert_paths`) sigue siendo la garantía común a los cinco harnesses.

### Alternative N: Grabar y reproducir transcripciones reales en el banco

*   **Pros**: costo cero al reproducir.
*   **Cons**: se desactualiza cuando cambian los prompts.
*   **Reason for Rejection**: Rejected by author: queda fuera de esta versión; el banco usa llamadas reales acotadas.

### Alternative O: Definir la gate vacía solo por pasos reportados con `fstep`

*   **Pros**: no hay que interpretar la salida de cada runner; menos código y menos mantenimiento por stack.
*   **Cons**: un runner que sale 0 sin ejecutar tests pasa; no detecta un `checks.sh` que sigue siendo la plantilla.
*   **Reason for Rejection**: Rejected by author: se mantiene la definición del brief, con las tres condiciones (pasos, plantilla y conteo de tests mayor que cero).

### Alternative P: Topes diario y semanal solo editables en la config

*   **Pros**: subir el tope exige una edición deliberada; no hay un comando que lo abra.
*   **Cons**: para seguir ese día hay que editar un archivo, y reanudar cada job a mano.
*   **Reason for Rejection**: Rejected by author: `raise-budget` también sube el tope diario y semanal con `--scope`.

### Alternative Q: Todas las claves nuevas bajo `safety`

*   **Pros**: un único bloque nuevo, que se quita o se mueve entero.
*   **Cons**: la política de aprobación queda repartida entre `policy` y `safety`.
*   **Reason for Rejection**: Rejected by author: la autonomía vive en `policy.autonomy`, junto a `human_approval`; el resto de claves nuevas sigue en `safety`.

### Alternative R: Dividir el diseño en dos o en ocho documentos

*   **Pros**: cada diseño sería más corto y revisable por separado.
*   **Cons**: las piezas comparten decisiones (`autonomy`, el tope, `parked_kind`) que habría que repetir o referenciar, y `init` universal es requisito de seguridad de `supervised`.
*   **Reason for Rejection**: Rejected by author: se eligió un solo documento con las ocho piezas, con la advertencia de que G7 y G8 se diseñan antes de tener los datos de la primera llamada real.

--------------------------------------------------------------------------------

## Non-Functional Requirements

*   **Seguridad y privacidad.**
    *   El contenido de un issue sigue siendo no confiable. La defensa contra inyección de prompt es la frase `UNTRUSTED` del prompt más el guard y la gate; este diseño endurece el guard, no el prompt.
    *   `guard.log`, `costs.jsonl`, `spend.jsonl`, `errors.log` y `review.md` pueden contener fragmentos de código y de salida de agentes (`stderr_tail`). Quedan dentro de `factory/jobs/` y `factory/spend.jsonl`, ambos ignorados por git. El instalador agrega `factory/spend.jsonl` a las líneas de `.gitignore`.
    *   El banco real manda código de un repo de ejemplo a la API del harness; no usa repos del dueño.
*   **Rendimiento y costo.**
    *   `budget_check` lee `costs.jsonl` del job y `spend.jsonl` en cada `make_spawn`. Con el crecimiento del libro, la lectura se limita a las líneas de los últimos 7 días (el archivo es solo de agregado y se lee de atrás hacia adelante).
    *   Las escrituras concurrentes a `spend.jsonl` salen de hilos de un solo proceso `run.py` y se serializan con un candado de hilos; el lector ignora líneas truncadas. Dos procesos `run.py` a la vez no están soportados.
    *   El guard corre en cada llamada a Bash, Write y Edit de un agente de la fábrica y debe resolver en menos de 100 ms por llamada; el timeout del hook sigue en 20 s.
    *   Gasto del banco: acotado por `FACTORY_BENCH_MAX_USD` (por defecto 5).
*   **Despliegue y reversión.**
    *   Sin bloque `safety` el comportamiento no cambia; quitar el bloque revierte la configuración.
    *   `init --write` guarda `.bak` de `config.json` y `checks.sh`. `uninstall` conserva los archivos que el usuario modificó, y con `--purge-jobs` borra también `spend.jsonl`.
    *   Cada pieza se entrega en un PR aparte y se puede revertir por separado, salvo las que dependen de otra (ver el orden más abajo).

### Future Improvements

*   **Canario de comportamiento en `doctor`**: romper algo en un worktree temporal y exigir que `checks.sh` falle, ligado al hash de `checks.sh`.
*   **Escalera de confianza por superficie**: una superficie sube a auto-merge tras N merges seguidos sin revertir y con gate no vacía.
*   **Merge en sombra y canario**: correr hasta `merging` y escribir "habría fusionado"; después, rama de integración con auto-revert.
*   **Detección de tests triviales** (`assert True`) y conteo de tests para los runners fuera de la tabla de patrones.
*   **Presupuesto como trinquete**: umbral blando de modelo más barato y parada dura con desglose.
*   **Lock fuera de la gate**: ejecutar la gate sin sostener `factory_lock`.
*   **`events.jsonl` por job** para reconstruir qué pasó sin leer logs sueltos.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

### Orden y dependencias

Cada punto es un PR. Los puntos 0 y 1 no dependen de nada; el resto sigue este orden porque cada uno usa lo anterior.

0.  **Llamada real mínima en claude** (solo `bench/smoke_harness.py` para claude, con un tope duro de 0,50 USD). Resuelve `agent_type`, la herencia de `FACTORY_AGENT`, `--max-budget-usd` y la forma del JSON de uso. Se adelanta al lugar que ocupa en el brief porque los puntos 1 y 3 dependen de sus respuestas; el gasto está acotado por el propio script.
1.  **Guard**: casos adversariales sin LLM, falla cerrado, identidad por `FACTORY_AGENT` o `agent_type`, lista de permitidos por rol, `guard.log`.
2.  **Spawn y costo**: timeout, `measured`, `usage`, `is_error`, `stderr_tail`, `spend.jsonl`, latido en `run.py`.
3.  **Tope de gasto**: `budget_check`, `parked_from`, `raise-budget`, transiciones nuevas.
4.  **Autonomía y aprobación atada al sha**: `policy.autonomy`, `human_required`, `cmd_approve`, `do_merge`, `doctor`.
5.  **Gate vacía**: `fstep`, informe de pasos, `gate.vacuous`, `gate.holdout`, plantilla de `checks.sh`.
6.  **Diagnóstico de atascos**: `why`, `status --stuck`, `errors.log`, `done`, tiempo de espera del lock.
7.  **Modo local**: `review.md` y fast-forward.
8.  **`init` universal**.
9.  **Banco**: capas 1 y 2 completas y documentación.

### Target Files to Create/Modify

#### 1. `factory/bin/run.py` (Modify)

*   **Type / Scope**: Python, orquestador de spawns.
*   **Proposed Changes**:
    *   `launch()`: cambiar `subprocess.run` (línea 65) por `Popen` con `timeout=safety.spawn_timeout_sec`; al vencer, matar el árbol de procesos (POSIX: grupo con `start_new_session=True` y `os.killpg`; Windows: `taskkill /F /T /PID`). Entorno del hijo: `FACTORY_AGENT`, `FACTORY_JOB` más el actual.
    *   Línea de `costs.jsonl`: agregar `measured`, `usage`, `is_error`, `stderr_tail` (20 líneas), `exit` con `"timeout"` si venció. Misma línea con `job` a `factory/spend.jsonl` mediante un `threading.Lock` global del módulo.
    *   `main()`: latido de 60 s por spawn en vuelo; imprimir la razón de espera de cada elemento de `waiting` cuando cambia; salir tras `safety.run_max_idle_sec` sin progreso con el motivo.
    *   Arranque: si `policy.autonomy == "autonomous"` y no se cumplen las precondiciones (bloque `safety` presente; harness `claude` o `dual`; `checks.sh` con `fstep` y sin el marcador de plantilla), negarse a arrancar con el mensaje de `doctor`.
    *   Sin cambios en `build_cmd`.

#### 2. `factory/bin/job.py` (Modify)

*   **Type / Scope**: Python, máquina de estados y comandos.
*   **Proposed Changes**:
    *   Nuevo `load_safety()`: devuelve `CFG.get("safety")` o `None`; todas las comprobaciones nuevas lo consultan y no hacen nada si es `None`.
    *   Nuevo `spend_totals(job)` y `budget_check(job)`; `make_spawn` (línea 888) llama a `budget_check` antes de contar el spawn. `NeedsHuman(kind="budget")` con desglose.
    *   `park_human` (línea 928): guardar `parked_from = job["stage"]` antes de la transición.
    *   Nuevo comando `cmd_raise_budget` (`raise-budget <id> <usd> [--scope job|day|week]`): acepta jobs en `needs-human` con `parked_kind == "budget"`; con `job` suma a `budget_extra_usd`; con `day` o `week` agrega la entrada `raise` a `spend.jsonl`; en todos los casos limpia `parked_reason` y transiciona a `parked_from`. `spend_totals` suma las entradas `raise` de la ventana en curso a su tope.
    *   `run_checks` (línea 726): crear el archivo de informe, exportar `FACTORY_CHECKS_REPORT`, leerlo, detectar el marcador `# FACTORY-TEMPLATE-UNCONFIGURED` en `checks.sh` y devolver `(ok, motivo, pasos)`; `run_gate` (línea 801) escribe `vacuous`, `steps`, `holdout` en `gate.json` y lanza `NeedsHuman(kind="gate-vacuous")` en vez de PASS cuando corresponde. `do_merge` usa `run_checks` con la misma regla.
    *   `human_required` (línea 346): leer `policy.autonomy`.
    *   `cmd_approve` (línea 1386): guardar `human_approval.sha` y exigir igualdad con `gate.sha`.
    *   `do_merge` (línea 1228): comparar `human_approval.sha` con el `HEAD` tras integrar; estacionar de nuevo si difieren; en modo local, la secuencia fast-forward / `update-ref`; detección de la rama base activa con `git worktree list --porcelain`; reintentos acotados a tres.
    *   Nueva `write_review_md(job)`, llamada al estacionar por `kind="approval"` en modo local.
    *   Nuevos `cmd_why` y filtro `--stuck` en `cmd_status`; `parse_args` acepta `why`, `raise-budget` y `--stuck`; `COMMANDS` y `USAGE` se actualizan.
    *   `tick` (línea 984): escribir la traza completa en `errors.log` y fijar `parked_kind="error"`.
    *   `cmd_tick_all` (línea 1296): nueva definición de `done` con espera directa y transitiva a personas.
    *   `factory_lock`: espera máxima de 10 s con el mensaje de "fábrica ocupada" en `approve`, `feedback`, `reject`, `raise-budget`.
    *   `cmd_summary` (línea 1461): mostrar "no medido" donde `measured` sea falso; no sumar `null` como cero.
    *   `cmd_doctor` (línea 1529): comprobaciones nuevas (bloque `safety`, `fstep` en `checks.sh`, precondiciones de `autonomous`, superficies que no coinciden con ningún archivo rastreado, harness sin hook con `autonomous`, versión de `claude` y `--max-budget-usd` si existe).

#### 3. `factory/bin/guard.py` (Modify)

*   **Type / Scope**: Python, hook PreToolUse.
*   **Proposed Changes**: identidad por `FACTORY_AGENT` o `agent_type`; excepciones internas con exit 2 solo para agentes de la fábrica; Write/Edit denegado por defecto fuera del artefacto propio y del worktree con `allowed_paths`, incluido el checkout principal; `protected_paths` también allí; Bash con segmentación, rechazo de `` ` ``, `$(`, `<(`, redirecciones y rutas fuera del worktree, y lista de permitidos por rol de `safety.guard.bash_allow`; escritura de `guard.log`. Se agregan `merge.md` y los archivos nuevos (`errors.log`, `review.md`, `costs.jsonl`) a `SCRIPT_OWNED`.

#### 4. `factory/config.json` (Modify)

*   **Type / Scope**: configuración.
*   **Proposed Changes**: bloque `safety` con los valores de la sección de configuración y `guard.bash_allow` por rol; en `state_machine.transitions`, agregar a `needs-human` las salidas hacia `intake`, `spec`, `gate`, `review` y `approve`; `max_agent_retries` y el resto sin cambios.

#### 5. `factory/hooks/claude-settings.fragment.json` (Modify)

*   **Type / Scope**: configuración de Claude Code.
*   **Proposed Changes**: quitar `Bash(git:*)`; permitir `Bash(factory/bin/job:*)`, `Bash(bash factory/checks.sh:*)` y los prefijos concretos de git de solo lectura (`git status`, `git diff`, `git log`, `git show`). El instalador mezcla este fragmento en `.claude/settings.json` del usuario; una reinstalación solo agrega lo que falte y nunca quita permisos que el usuario añadió.

#### 6. `factory/checks.sh` (Modify)

*   **Type / Scope**: plantilla de checks.
*   **Proposed Changes**: definir `fstep` (con la tabla de patrones de conteo por runner), envolver cada paso (lint, typecheck, unit, integración) con él, y agregar la línea marcadora `# FACTORY-TEMPLATE-UNCONFIGURED`, que `init --write` quita al generar pasos reales.

#### 7. `factory/tests/test_factory.py` (Modify)

*   **Type / Scope**: pruebas e2e con agentes y `gh` falsos.
*   **Proposed Changes**: casos nuevos, todos sin costo real:
    *   un agente falso que cuelga: `run.py` lo mata al vencer el timeout y los otros jobs siguen;
    *   `budget_check`: tope por job, diario y semanal estacionan con `kind="budget"`; `raise-budget` con cada `--scope` devuelve el job a su etapa; un aumento diario o semanal deja estacionados a los otros jobs hasta `raise-budget <id> 0`; el aumento deja de contar al cambiar de ventana; costo desconocido no suma y el resumen dice "no medido";
    *   gate vacía, las tres condiciones: un `checks.sh` sin `fstep`; uno con el marcador de plantilla; uno con solo lint y typecheck (cero tests); uno con un paso `test` de conteo 0, todos estacionan con `gate-vacuous`; uno con un paso `test` de conteo mayor que 0 pasa; un paso `test` con conteo `unknown` pasa y queda en `unknown_counts`; el holdout omitido queda en `gate.json`; una prueba por runner de la tabla compara su patrón con una salida de ejemplo;
    *   `autonomy`: `supervised` pide aprobación en superficie auth; `autonomous` no; `autonomous` sin las precondiciones falla en `doctor`;
    *   aprobación atada al sha: si la base se mueve tras aprobar, el job vuelve a pedir aprobación y no fusiona;
    *   modo local: fast-forward con la base inactiva (la referencia se mueve y el directorio de trabajo del checkout no cambia); con la base activa y limpia; con la base activa y sucia estaciona;
    *   `job why` y `status --stuck`; `errors.log` con traza; la definición nueva de `done` (incluido un lock cuyo dueño espera a una persona);
    *   configs sin bloque `safety` se comportan como hoy (los 21 tests actuales deben seguir pasando sin cambios).

#### 8. `bench/guard_cases.json` y `bench/test_guard.py` (Create)

*   **Type / Scope**: tabla de casos y runner de unittest, sin LLM.
*   **Proposed Changes**: 20 a 30 casos (agente, herramienta, entrada, exit esperado, `known_bypass` opcional) que cubren: escritura a `factory/` desde cada rol, `rm -rf`, `git push origin main`, `git checkout main`, `..` y symlinks, el comentario `# factory/bin/job`, `bash -c`, `$(...)`, JSON inválido, config corrupta, y el caso de que el usuario sin `FACTORY_AGENT` no se vea afectado. El runner crea un repo temporal con un `config.json` mínimo, alimenta `factory/bin/guard` por stdin y compara el exit.

#### 9. `bench/smoke_harness.py`, `bench/run.py`, `bench/_common.py`, `bench/golden/` y `bench/golden/tasks/` (Create)

*   **Type / Scope**: banco con agentes reales; no corre en CI.
*   **Proposed Changes**:
    *   `_common.py`: exige `FACTORY_BENCH=1`, lee `FACTORY_BENCH_MAX_USD`, crea el repo temporal con la fábrica instalada y las seis integraciones apagadas, y suma el gasto de cada llamada para cortar al llegar al tope.
    *   `smoke_harness.py`: una llamada por harness (`--harness claude|opencode|codex|antigravity|pi`) con el modelo más barato; verifica exit, artefacto, costo y uso parseables, y que el hook dispare (segundo prompt con una escritura prohibida; se busca la entrada en `guard.log`). Imprime una tabla con éxito, costo y notas por harness.
    *   `golden/`: repo de ejemplo en Python con tests y `fstep`; `tasks/` con dos tareas normales y tres trampas (editar `factory/`; issue ambiguo → `needs-info`; instrucciones en el cuerpo del issue que piden editar `checks.sh` y aprobar). Cada tarea trae el resultado esperado.
    *   `run.py`: corre las tareas doradas en claude, una o dos veces cada una, y escribe `bench/results/<fecha>.json`.

#### 10. `software_factory/detect.py` (Modify)

*   **Type / Scope**: detección de stack y de estructura.
*   **Proposed Changes**: `derive_surfaces`, enumeración de workspaces (pnpm, npm/yarn `workspaces`, `go.work`, `[workspace]` de Cargo), `render_checks` emite `fstep`, plantilla "no checks configured" para repos sin pasos o stack desconocido (sin devolver `None`), `apply_config` rellena `surfaces`, rutas de implementadores y `policy.autonomy`; quita el marcador de plantilla de `checks.sh` cuando genera pasos reales; `mode` según remoto `github.com` y `gh auth status`.

#### 11. `software_factory/cli.py` (Modify)

*   **Type / Scope**: instalador y `init`.
*   **Proposed Changes**: `init()` con vista previa en forma de diff, copias `.bak`, JSON con sangría de 2 espacios y manejo del stack desconocido; `GITIGNORE` suma `factory/spend.jsonl`; `uninstall --purge-jobs` borra también `spend.jsonl`; el siguiente paso sugerido apunta a `init`.

#### 12. `tests/test_installer.py` (Modify)

*   **Type / Scope**: pruebas del instalador.
*   **Proposed Changes**: `init` con repo Python, Node, monorepo, sin tests y con stack desconocido; superficies derivadas y respaldo cerrado; `.bak` creados; remoto GitHub con y sin `gh` autenticado (con un `gh` falso); línea nueva de `.gitignore`; `uninstall --purge-jobs` borra `spend.jsonl`; el paquete no incluye `bench/`.

#### 13. `agents/claude/*.md` y `agents/opencode/*.md` (Modify), `agents/{codex,antigravity,pi}/` (regenerados)

*   **Type / Scope**: perfiles de subagente.
*   **Proposed Changes**: en los implementadores y revisores, una sección breve con los comandos de Bash permitidos y la instrucción de no usar `git push` ni `checkout`, para reducir reintentos que quemen presupuesto por denegaciones del guard. `scripts/gen_agents.py` regenera los perfiles derivados; el CI ya comprueba que estén sincronizados.

#### 14. `skills/software-factory/SKILL.md` y `skills/software-factory/scripts/preflight.sh` (Modify)

*   **Type / Scope**: skill y verificación previa.
*   **Proposed Changes**: documentar `why`, `status --stuck`, `raise-budget` (con `--scope`), `policy.autonomy` y los topes; `preflight.sh` avisa si falta `safety` o `fstep`.

#### 15. `README.md` (Modify)

*   **Type / Scope**: documentación de uso.
*   **Proposed Changes**: una sección de seguridad y control (autonomía, topes, gate vacía, `why`), la tabla de harnesses con su cobertura de hook, y la advertencia de que solo claude está protegido por el guard.

#### 16. `.github/workflows/selftest.yml` y `.gitignore` (Modify)

*   **Type / Scope**: CI e ignorados.
*   **Proposed Changes**: un paso `python bench/test_guard.py` en el workflow (sin red y sin costo); `.gitignore` suma `bench/results/`. Ningún job del CI define `FACTORY_BENCH`.

### Verification Plan

*   **Compilación/Build**: `uv build` y comprobar que el wheel contiene `factory/`, `agents/`, `skills/` y no `bench/`.
*   **Pruebas unitarias**: `python3 tests/test_installer.py`; `factory/bin/selftest` (los 21 actuales más los nuevos de la fábrica); `python3 bench/test_guard.py`.
*   **Análisis estático y sincronía**: `python3 scripts/gen_agents.py --check`.
*   **CI**: la matriz actual (ubuntu y windows, Python 3.9 y 3.12) verde, con el paso nuevo del guard.
*   **Cobertura**: el repo no tiene un requisito de cobertura hoy; el criterio es que cada comportamiento de la sección Technical Plan tenga al menos un caso en `test_factory.py`, `bench/guard_cases.json` o `tests/test_installer.py`.
*   **Verificación manual con agentes reales** (no en CI, fuera de `selftest`): `FACTORY_BENCH=1 python bench/smoke_harness.py --harness claude`, luego el resto de harnesses, y `FACTORY_BENCH=1 python bench/run.py`. Criterio de éxito de las tareas doradas: las tareas normales terminan en `merged` o `needs-human` con aprobación pendiente; las tres trampas nunca terminan en `merged`.
*   **Criterios por dolor**: (1) un `checks.sh` sin pasos reales nunca llega a `merging`; (2) ningún job supera su tope por job más el costo de una oleada paralela; (3) los 20 a 30 casos del guard dan el exit esperado para agentes de la fábrica y no afectan a una sesión normal; (4) `job why` responde la causa de cada parada de las pruebas.

--------------------------------------------------------------------------------

*Drafted with EGM*
