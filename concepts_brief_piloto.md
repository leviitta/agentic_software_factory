# Piloto real de la Agentic Software Factory

* **Author:** leviitta
* **Date:** 2026-12-03

## Overview

La fábrica ya tiene el plan «factory-trustworthy» implementado (PR 1–9). El banco con claude real dio 5/5 en 4 tareas doradas (1,92 USD, repo de juguete `golden_app`). Pero nunca ha tocado un repo real ni procesado un issue real. Los otros harnesses (opencode, codex, antigravity, pi) no se han probado con agentes reales.

El dueño quiere, en este orden: más calidad del código mergeado; después más autonomía y poder conectarla a una plataforma para activarla. Usa Claude Code Pro (el límite son mensajes por ventana de 5 horas, no dólares). Los issues objetivo son bugs pequeños y features nuevas.

Hipótesis: lo que más mejora la fábrica ahora es un **piloto real acotado**, no más funciones. Se corren 3–5 issues en un repo propio de bajo riesgo, solo con claude, en secuencia y con aprobación humana en cada merge. Se mide la calidad del código y la etapa donde falla. Solo después se diseña el disparador autónomo.

Los 7 revisores coinciden en que la hipótesis se sostiene. Casi todo se resuelve con configuración y un protocolo escrito. Hay un único cambio de código candidato: manejar el límite de Pro.

## Analysis

### Bloqueantes (resolver antes del primer issue)

1. **El límite de Pro no se detecta.** Los topes de gasto están en USD (`per_job_usd` 5, `per_day_usd` 25, `per_week_usd` 100, `factory/config.json:321-326`) y con Pro nunca saltan. `launch()` guarda solo `exit`, `is_error` y `stderr_tail` (`factory/bin/run.py:126-129`) y nada interpreta «usage limit». `make_spawn` cuenta un intento en cada spawn (`factory/bin/job.py:1226-1230`) y `max_agent_retries` es 2, así que tres fallos por cuota estacionan el job como `needs-human` con el motivo falso «no produjo contrato válido». Además `run.py` se rinde a los 7200 s, menos que una ventana de 5 h. Ese ruido contamina la métrica «dónde falla».
   * Opción sin código: correr `run --once` a mano, un job a la vez, y excluir de la métrica los jobs caídos por cuota (revisar `stderr_tail` y `costs.jsonl`).
   * Opción con código: detectar el límite, estacionar sin consumir reintento ni ronda, y pausar `run.py` hasta el reinicio. Antes hay que capturar un mensaje real de límite de `claude -p` con Pro; nadie lo ha verificado.
2. **«Supervisado» no significa aprobación humana en cada merge.** `human_required()` solo exige humano con riesgo `high` o superficies auth/payments (`job.py:411-419`). En un repo propio de bajo riesgo el LLM aprobador fusiona solo (`job.py:1511-1517`, `do_merge` en `job.py:1635`). Reviewers y aprobador leen el mismo diff, así que su acuerdo no es independiente. Arreglo de configuración: `policy.human_approval.risks: ["low","medium","high"]` (hay que confirmar que `job.risk` toma esos valores).
3. **«Calidad» no tiene métrica, ni criterio de parada ni de salida.** La gate solo prueba lo que existe: no detecta tests vacíos como `assert True` y no hay verificación post-merge. El banco anterior ajustó expectativas hasta llegar a 5/5 (`docs/resultados-de-ejecucion/README.md:10`), así que el examen se calibró a la respuesta. Con 3–5 issues el resultado es cualitativo; no se enuncian porcentajes.
4. **La config instalada es plantilla, no la de este piloto.** `concurrency: 2` debe ser 1 (`config.json:8`); `harness: "dual"` debe ser `"claude"` (`config.json:5`); seis integraciones están activas, incluido `headroom` en el puerto 8787, y hay que apagarlas para atribuir fallos; los modelos son `opus` y agotan la ventana de Pro mucho más rápido que `sonnet`, el único comportamiento verificado; `project: "my-app"` y las rutas `src/...` son plantilla; `factory/checks.sh:39` conserva `FACTORY-TEMPLATE-UNCONFIGURED`, que estaciona todos los jobs; `scrub_env` está vacío y debe quitar `GH_TOKEN`, `GITHUB_TOKEN` y `SSH_AUTH_SOCK`.

### Mayores

5. **Repo e issues del piloto.** El repo necesita una suite que corra y pase en base limpia en menos de 2 minutos, `doctor` y `doctor --check autonomy` sin ERROR, el canario aprobado y una gate no vacía (si es vacía, el job se estaciona como `gate-vacuous` y el piloto mide el estacionamiento, no el merge). Si no es Python hay que reescribir `checks.sh` (hoy usa `uv run ruff`, `pyright` y `pytest`). La mezcla de issues se fija por escrito antes de empezar: un bug con test reproducible, una feature chica, un refactor, un issue ambiguo que debe acabar en `needs-info`, y opcionalmente uno que toque una superficie protegida. No escribir los issues a medida.
6. **Modo de merge y rollback.** En `mode: local` el resultado queda en la rama `factory/<id>` y el merge es fast-forward; es el más seguro. En `mode: github` el merge es inmediato. El repo está en `/mnt/c` bajo OneDrive y `update-ref` en WSL no se ha verificado. No existe un comando para revertir un merge. Hacen falta un `git tag piloto-base`, una rama o fork desechable y un runbook de una página (matar `run.py`, `job reject`, revertir un merge, revisar `job locks`).
7. **No construir instrumentación nueva.** Ya existen `costs.jsonl`, `spend.jsonl`, `guard.log`, `gate.json`, `decision.md`, `review.md`, `job summary`, `job why` y `job status --stuck`. Falta solo un registro manual por issue, posterior al merge: id de issue y de job, hash del merge, tipo, etapa y motivo de parada, rondas y spawns, USD medido y estimado por separado, veredicto de rúbrica, líneas retocadas a mano, tiempo humano, revert sí o no, y sha de la fábrica. `diff_id` permite medir cuánto cambió el humano sobre lo que propuso la fábrica, que es la mejor señal de calidad real.
8. **Presupuesto de Pro sin medir.** Un job son unos 4–8 spawns. Los 1,92 USD son equivalente API, no ventana de Pro. Estimación de los revisores, marcada como supuesto: 1–2 jobs por ventana con `sonnet`. Se mide con el primer issue (`/usage` antes y después) y se planifica un issue por ventana.
9. **Disparador autónomo sin definir.** `policy.autonomy: supervised|autonomous` ya existe; no agregar un tercer valor ni un flag «piloto». Escalera de menor riesgo: etiqueta `factory` puesta a mano (ya existe), luego `run.py` o cron, luego webhook. Entre el piloto y `autonomous`, probar «disparo automático con aprobación humana en todo». Los pendientes de `factory-trustworthy.md:891` son prerrequisito de `autonomous`, no del piloto. El paso a autónomo se decide con un checklist manual, no con código nuevo; si no, se reinventa la escalera de confianza, que está fuera de alcance.
10. **Dónde viven protocolo y resultados.** No mezclar con el banco ni con `docs/resultados-de-ejecucion/` (evidencia saneada del banco), ni agregar una sección a `factory-trustworthy.md` (917 líneas). Propuesta: `docs/designs/piloto-real.md` (protocolo) y `docs/piloto/<issue>/` (registro saneado). Nada de código del piloto en `factory/` ni en `software_factory/`. Sanear antes de commitear: `issue.md`, `logs/*.prompt.md` y `guard.log` copian el cuerpo del issue y las rutas.
11. **Costo medido vs estimado.** `unmeasured_usd_per_spawn` es 1,0 y suma a los topes (`config.json:325`). Con Pro `total_cost_usd` puede ser teórico: no sacar conclusiones de costo en USD.

### Limitaciones de la revisión

* Varios revisores no leyeron las líneas 367–860 de `docs/designs/factory-trustworthy.md` (plan por PR); pueden matizar el manejo de errores de spawn.
* Solo dos revisores leyeron código de `factory/`.
* Nadie verificó qué emite `claude -p` al llegar al límite de Pro; todo lo que depende de eso es supuesto.

### Discrepancias sin resolver

* **B1:** los lentes de diseño y catalizador proponen un `parked_kind` nuevo (`quota`); los de readiness y zoom-out aceptan primero un procedimiento manual.
* **B2:** la mayoría prefiere configuración pura; el de codebase deja abierto un flag `human_approval.always` si la config no alcanza.
* El lente catalizador propone fases con merge en sombra, que el brief anterior excluyó; structural y comprehension advierten del riesgo de reinventar la escalera de confianza.

## Goals vs. Non-Goals

* **In-Scope Goals:**
  * Correr 3–5 issues reales (bugs pequeños y features chicas) en un repo propio de bajo riesgo, solo con claude, en secuencia, con aprobación humana en cada merge.
  * Definir antes de empezar la rúbrica de calidad, los criterios de parada y de salida, y la política sobre arreglar la fábrica durante el piloto.
  * Medir calidad y etapa de falla con las herramientas que ya existen.
  * Decidir con datos si se diseña el disparador autónomo.
* **Out-of-Scope Non-Goals:**
  * Probar codex, antigravity, pi u opencode con agentes reales.
  * Escalera de confianza por superficie, merge en sombra automatizado, canario post-merge.
  * Partir `config.json` y fijar versiones de integraciones.
  * Construir el disparador autónomo (webhook, cron) antes del piloto.
  * Instrumentación nueva en `factory/`.

## Alternatives Weighed

* **Construir primero el disparador autónomo (webhook/etiqueta).** Rechazado en el análisis: automatizaría fallos aún desconocidos en una fábrica que no ha procesado un issue real.
* **Ampliar el banco con más tareas doradas.** Rechazado: el banco ya se calibró hasta 5/5 y mide un repo de juguete; no sustituye a un repo real.
* **Probar los 5 harnesses.** Rechazado por alcance: el dueño usa claude y Pro limita el gasto.
* **Detectar el límite de Pro con código desde el inicio.** Pendiente: se decide tras capturar un mensaje real de límite en la fase de calibración.

## Key Decisions & Staging for Next Steps

**Decisiones tomadas por el dueño (2026-12-03):**
1. **Repo piloto:** `leviitta/ProyectoIS` (privado, no fork). Python 3.x con `uv`, FastAPI (`app/`), 2 archivos de tests, `app/core/security.py` como superficie protegida natural. Se trabaja en una **rama desechable**, no en `main`, porque es el proyecto de magíster del dueño. Sin verificar: que los tests (TensorFlow/Keras) pasen en base limpia y tarden menos de 2 minutos. El repo no tiene issues; hay que crear 3–5 issues reales.
2. **Modos:** cada issue pasa por **ambos modos**, `local` y `github`. Esto duplica las corridas y el consumo de la ventana de Pro. Hay que planificar un issue por ventana y contar cada pasada por separado. Como el mismo issue corre dos veces, las dos pasadas deben partir de la misma base (`git tag piloto-base`) y de ramas distintas, o la segunda verá el código arreglado por la primera. Queda abierto cuál modo corre primero.
3. **Umbral de salida y fecha de corte:** 2 semanas. Si para entonces no hay 3 issues terminados, se cierra con lo que haya. El piloto se detiene antes si ocurre algo grave (merge roto, archivo tocado fuera de lo pedido). Se pasa a automatizar solo si ningún issue terminó mal y el código mergeado necesitó pocos retoques del dueño. «Pocos» queda por definir con números en `docs/designs/piloto-real.md`.
4. **Arreglar bugs de la fábrica durante el piloto:** sí, en el momento. Se anota el sha de la fábrica en la fila de cada issue, y los resultados de issues con shas distintos no se comparan sin aclararlo.

**Fases recomendadas:**
* **Fase 0 (sin código, un día):** redactar `docs/designs/piloto-real.md`; elegir el repo; `git tag piloto-base`; `software-factory init --write` y revisión a mano; config con `harness: "claude"`, `concurrency: 1`, modelos `sonnet`, integraciones apagadas, `scrub_env`, `autonomy: supervised`, `human_approval.risks: ["low","medium","high"]`, topes USD bajos como alarma; correr `doctor`, `doctor --check autonomy`, `job canary` y `FACTORY_BENCH=1 python bench/smoke_harness.py --harness claude`; runbook de abort y rollback.
* **Fase 1 (calibración, una ventana de Pro):** un issue trivial o una tarea dorada con `run --once`; medir consumo con `/usage` y spawns por job; capturar el mensaje real de límite.
* **Fase 2:** decidir el cambio de código sobre el límite de Pro (detectar en `launch()`, no contar como intento, pausar `run.py`) o quedarse con el procedimiento manual.
* **Fase 3 (piloto):** 3–5 issues en orden bug, feature, refactor, ambiguo. Tras cada uno: puntuar la rúbrica a ciegas, mutación manual (revertir el fix y ver si algún test falla), llenar la fila, revisar `job why` y `guard.log`. Parar ante un criterio de parada. Seguimiento a 7–14 días de reverts y retoques.
* **Fase 4 (cierre):** tabla por issue en `docs/piloto/`, checklist de salida y un ADR corto «pasar a autónomo / no». Solo si se cumple el umbral, el disparador autónomo se diseña como PR aparte.

**Ideas opcionales:** línea base con una tarea dorada en el repo piloto; mutation testing acotado al diff, post-merge y manual; ocultar la solución de un issue ya resuelto por el humano y comparar diffs; guardar los casos en que un reviewer dijo OK y el humano rechazó; medir el tiempo humano de revisión; fijar vocabulario único para «piloto», «supervisado», «atendido» y «autonomía».
