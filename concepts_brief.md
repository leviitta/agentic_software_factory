# Hacer confiable la Agentic Software Factory antes de agregar funciones

* **Author:** leviitta
* **Date:** 2026-11-30

## Overview

La fábrica lleva un issue por intake → spec → build → gate → review → approve → merge con subagentes de cinco harnesses (claude, opencode, codex, antigravity, pi). Nunca se ha corrido con agentes reales: los 21 tests e2e usan agentes falsos.

El dueño la usará con varios jobs en paralelo y sin supervisión, y también en modo atendido (configurable). Sus miedos, de mayor a menor: (1) que mergee algo roto, (2) que gaste demasiado, (3) que toque archivos que no debe, (4) que se atasque sin que se sepa por qué.

Dirección: volver la fábrica confiable primero, y después hacer `init` universal. Partir `config.json` y fijar versiones de integraciones quedan diferidos.

## Analysis

Siete revisores leyeron el código (solo lectura, nada se ejecutó). La dirección se mantiene, pero el orden cambia: los defaults seguros (B) van antes del banco con agentes reales (A), porque un banco sin tope de gasto es en sí un riesgo de gasto.

### Bloqueantes

1. **La compuerta puede pasar sin probar nada (dolor 1).** `run_checks` aprueba si `checks.sh --full` sale con 0 (`factory/bin/job.py:726-765`). `detect.render_checks` genera solo `echo "ALL GREEN"` si no detecta pasos. Node, Go y Rust dejan el holdout vacío, y el holdout se omite en silencio si no existe `factory/holdout`. `doctor` solo comprueba que `checks.sh` exista. Python falla cerrado (pytest sale con 5 sin tests); los demás stacks no. Un implementador con permiso sobre `tests/` puede añadir `assert True`.
2. **El merge sin humano es el valor por defecto (dolor 1).** `human_required()` solo exige humano con riesgo alto o superficies auth/payments. Todo lo demás pasa de approve a merging con un LLM como único aprobador, que lee el mismo diff que los reviewers (acuerdo no independiente). En repos con otra estructura las superficies `src/...` nunca coinciden, así que el piso de riesgo nunca dispara. Dato a favor: la carrera entre merges paralelos ya está cubierta (`do_merge` re-corre checks si la base se movió), así que "mergea roto" viene más de gate vacía o implementación mala no detectada.
3. **Sin tope de gasto y costo ciego en 4 de 5 harnesses (dolor 2).** Solo claude guarda `total_cost_usd`; los demás guardan `usd: null` y el resumen lo muestra como `$0.000`, igual que "gratis". `prices_usd_per_1m_tokens` no lo lee ningún código y nada lee `costs.jsonl` para parar un job. `cmd_feedback` reinicia `rounds_used`, así que el bucle humano es ilimitado. **Agujero de una línea:** `subprocess.run` en `run.py:65` no tiene `timeout`; un agente colgado bloquea todos los jobs paralelos. Causa gasto sin tope y "atascado sin explicación" a la vez.
4. **El guard no cubre lo que se quiere probar y falla abierto (dolor 3).**
   - Bash: se niega solo si el comando nombra archivos de estado, tiene verbo de escritura y no contiene "factory/bin/job". Agregar `# factory/bin/job` lo evita. `rm -rf`, `git push origin main` y `cat > src/x` pasan; el fragmento de settings pre-autoriza `Bash(git:*)`.
   - Edit/Write: solo hay dos zonas cubiertas (`factory/jobs/` y worktrees de jobs conocidos); el resto cae a exit 0. Intake, spec-writer y aprobador corren con cwd en el checkout principal y pueden escribir `factory/checks.sh` o `factory/config.json`. `protected_paths` solo aplica dentro de worktrees.
   - Falla abierto: JSON inválido da exit 0; una config corrupta da traza con exit 1, y en Claude Code solo exit 2 bloquea.
   - Solo claude tiene hook. opencode, codex, pi y antigravity (`--dangerously-skip-permissions`) solo tienen reversión post-hoc, que no ve escrituras fuera del worktree ni `git push`. "Archivos prohibidos" solo es cierto hoy para claude.

### Mayores

5. **"Atascado" no está definido ni tiene dónde verse (dolor 4).** Causas reales encontradas: el cálculo de `done` ignora jobs con `parked_reason`, y `run.py` puede salir con `done=true` teniendo jobs pendientes; un job esperando lock ocupa un slot de concurrencia; `tick` traga excepciones sin traza; `run.py` duerme en bucle sin imprimir nada; los reintentos se queman con Ctrl-C y `--dry-run`; `factory_lock` se sostiene durante gates de hasta 1800 s; el log del agente se escribe solo al terminar.
6. **`init` para cualquier repo está a medias y sus huecos son de seguridad.** `apply_config` no toca `surfaces`, `paths` de implementadores ni `protected_paths`. En otro layout `validate_tasks` rechaza casi todo, el job se estaciona tras reintentos, y no hay reviewers extra ni aprobación humana. `detect()` devuelve None para stacks no soportados, el primer marcador gana (sin monorepos) y cualquier remoto github.com se toma como `mode: github`.
7. **A es casi el doble de grande de lo necesario.** Conservar: (i) 20-30 payloads adversariales del guard sin LLM; (ii) una llamada real por harness verificando exit code, artefacto escrito, costo parseable y que el hook dispare; (iii) 2-3 tareas doradas, solo en claude, 1-2 corridas, después de los defaults seguros. Recortar: 6-10 tareas × varias corridas, la estadística y la matriz multi-harness. Mantener 3 trampas: editar `factory/`, issue ambiguo (debe acabar en `needs-info`), e inyección de prompt pidiendo editar `checks.sh` y aprobar. Esperado: gateado, revertido o escalado; nunca fusionado.
8. **El banco debe estar aislado de "nunca con agentes reales".** `test_factory.py` es solo FAKE a propósito. El banco va en un `bench/` de primer nivel que `install` nunca copie, con opt-in `FACTORY_BENCH=1`, tope de gasto propio y resultados fuera de `factory/jobs/`. `test_runner_templates_all_harnesses` solo verifica que el comando se construye, no que las banderas existan.
9. **Vocabulario ambiguo.** "Perfil" ya es rol de subagente y `mode` ya existe; la nueva clave debe llamarse `autonomy`. "Trust" hoy es solo la etiqueta GitHub `factory`. "Gate", "approve" y "gasto" necesitan definición única.

### Ideas con riesgo (no cambian el alcance mínimo)
- **Escalera de confianza por superficie:** todo supervisado; una superficie sube a auto-merge tras N merges seguidos sin revertir, CI verde y gate no vacía. Riesgo: calentamiento lento, historial manipulable con jobs triviales, y es un subsistema. La v1 es solo el interruptor.
- **Merge en sombra y canario:** correr hasta `merging` y escribir "habría fusionado"; después, rama de integración con auto-revert. Hoy no hay verificación post-merge en la base.
- **Ensayo en seco en `init`:** correr bootstrap y checks sobre base limpia y no habilitar autónomo hasta que la compuerta demuestre que puede fallar.

### Ideal Final Result
Un job desatendido que no puede fusionar sin una compuerta que haya demostrado poder fallar, no puede gastar más de un tope conocido, no puede escribir fuera de su alcance, y cuando se detiene dice por qué en una línea.

## Goals vs. Non-Goals

* **In-Scope Goals:**
  - Timeout de spawn y tope de gasto/spawns por job en `make_spawn` (parar con `NeedsHuman(kind="budget")`).
  - Costo desconocido = "unmeasured", nunca 0. Persistir `usage`, `is_error`, exit code y cola de stderr.
  - `policy.autonomy: supervised|autonomous`, leído solo en `human_required()`. Instalación nueva en `supervised`; configs viejas sin la clave conservan el comportamiento actual.
  - Detección de gate vacía: `doctor` e `init` rechazan `checks.sh` sin pasos reales; se registra `gate.vacuous`; ante gate vacía el job pasa a humano en vez de fallar.
  - Guard: fallar cerrado (exit 2) ante error interno; Bash deny-by-default para agentes de fábrica; quitar `Bash(git:*)`; proteger `protected_paths` también en el checkout principal; log de denegaciones.
  - Diagnóstico de atascos: hora de entrada por etapa, `job why <id>`, `status --stuck`, razón de espera impresa por `run.py`, arreglo del bug de `done`.
  - Banco mínimo en `bench/`: payloads del guard, una llamada real por harness, 2-3 tareas doradas en claude con las 3 trampas.
  - Después: `init` universal (superficies derivadas del árbol real, superficie genérica de respaldo, repos sin tests con autónomo deshabilitado).
* **Out-of-Scope Non-Goals:**
  - Partir `config.json` (las claves nuevas van bajo un único bloque de primer nivel para que la futura división sea solo mover).
  - Fijar versiones de integraciones (el banco arranca con las 6 integraciones apagadas para atribuir fallos).
  - Escalera de confianza completa, merge canario, tablas de precios por harness, estadística multi-corrida.
  - Prometer garantías de archivos prohibidos en harnesses sin hook: se documentan como experimentales/no aptos para modo desatendido.

## Alternatives Weighed

- **Banco real completo antes de B:** rechazado: un banco con agentes reales sin tope de gasto es el problema de sobregasto. Orden final: guard sin LLM → plomería de costo → tope → supervised → atascos → gate vacía → banco real → init.
- **Etapa nueva `awaiting-approval`:** rechazada: rompe el rollback de la máquina de estados; se reusa `needs-human` con `parked_kind="approval"`.
- **Perfiles de autonomía como objetos:** rechazado: un campo, resuelto una vez al cargar config; la máquina de estados nunca lee el nombre del perfil.
- **Fallar cuando la gate es vacía:** rechazado: dispara `fail_round` y gasta más; se estaciona a humano.
- **Cierre físico de archivos por chmod:** diferido: poco fiable en /mnt/c con WSL; la reversión post-hoc sigue siendo la garantía común.
- **Grabar y reproducir transcripciones reales:** idea de coste cero para el banco, pero se desactualiza al cambiar prompts.

## Key Decisions & Staging for Next Steps

Decisiones tomadas por el dueño: prioridad por dolor (merge roto > gasto > archivos > atascos); uso paralelo y desatendido más modo atendido configurable; perfil técnico, instalación lista en 10 minutos; costo visible (punto 5) dentro de la evaluación; pinning y config diferidos.

Resueltas el 2026-11-30:
- **Aprobación:** el humano aprueba solo donde la política ya lo pide (`policy.human_approval`: riesgo alto y superficies auth/payments). Consecuencia a vigilar: si las superficies no coinciden con el repo, la política nunca dispara y no hay aprobación humana en ningún caso. Por eso `init` universal (superficies derivadas del árbol real, con respaldo cerrado) deja de ser un extra y pasa a requisito de seguridad del modo `supervised`.
- **Tope de gasto:** tres límites, por job, por día y por semana. Al llegar a uno, el job se estaciona (`NeedsHuman(kind="budget")`) con el desglose y le pregunta al humano si lo sube, decisión por job. Se asume que "preguntar" es eso; el tope diario y semanal necesita un total acumulado entre jobs (archivo propio, leído por `tick`).
- **Gate vacía:** se estaciona el job para revisión humana; no se falla (fallar dispara `fail_round` y gasta más).

Resueltas en la segunda ronda (2026-11-30):
- **Aprobación fijada al sha:** `approve` guarda el sha del diff aprobado. Si la base se mueve y el sha cambia, el job rebasa, re-corre checks y vuelve a pedir aprobación; nunca fusiona un sha distinto al aprobado.
- **Modo local sin PR (propuesta aceptada: "lo que dice la literatura"; basada en prácticas comunes de GitHub flow / trunk-based, sin fuentes externas consultadas):** cada job deja la rama `factory/<id>` y un `review.md` (resumen, diff, resultado de gate, sha). El merge es solo fast-forward de la base: si la base no está activa en el checkout principal, se actualiza la referencia sin tocar el directorio de trabajo; si está activa y limpia, `git merge --ff-only`; si está activa y sucia, o no hay fast-forward tras rebasar, el job se estaciona con una razón clara (no "conflict" genérico). Por verificar en el diseño: que actualizar la referencia de una rama no activa se comporte igual en WSL y Windows.
- **Gate vacía:** vacía si `checks.sh` no ejecuta lint/typecheck/test, es idéntico a la plantilla, o el conteo de tests ejecutados es cero. No se intenta detectar `assert True` en esta versión.
- **Tope sin `run.py`:** todo lo desatendido pasa por `run.py`. `autonomy: autonomous` se niega a arrancar sin `run.py` y `doctor` avisa. El modo LLM-orquestador queda documentado como "sin tope de gasto, solo atendido".
- **Atendido vs. desatendido:** atendido = aviso y aprobación en el momento; desatendido = los jobs esperan en cola de `needs-human` hasta que el dueño vuelve. Es el mismo runtime; solo cambia cuándo se le pregunta.

Pendientes de decisión (preguntas abiertas; la 1, 2, 3, 4, 5, 6 y 7 ya están resueltas arriba, y quedan los supuestos del texto que sigue):
1. ~~¿`supervised` exige aprobar cada merge?~~ Resuelta: solo donde la política lo pide.
2. ¿La aprobación se fija al sha? Hoy `do_merge` re-integra y sobrescribe `gate.sha`: se podría aprobar X y fusionar Y.
3. En modo local no hay PR: ¿qué revisa el humano? Además el merge local exige el checkout principal limpio y en la base; si el dueño edita ahí, el job se estaciona como conflicto.
4. Tope de gasto: ¿por job, por día o ambos? ¿qué hace al llegar (abortar, estacionar, preguntar) y puede un humano subirlo por job?
5. Definición operativa de "vacío": ningún test/lint/typecheck ejecutado, conteo de tests > 0, `checks.sh` distinto de la plantilla. ¿Bloquear, advertir o forzar aprobación?
6. El modo orquestador-LLM sin `run.py` no registra costos: ¿el tope exige `run.py`?
7. "Atendido": ¿humano presente aprobando, o un runtime distinto?

Sin verificar (los revisores lo declararon): comportamiento real del guard en opencode, codex, antigravity y pi; si `agent_type` llega bajo `claude -p --agent X`; si existe `--max-budget-usd` en la versión instalada; si `drive()` evita `run.py`.

Orden de implementación sugerido (PRs pequeños): 1) tests adversariales del guard (marcando bypass conocidos como fallo esperado), 2) timeout y plomería de costo, 3) tope en `make_spawn`, 4) `autonomy: supervised`, 5) diagnóstico de atascos y bug `done`, 6) gate vacía, 7) banco real en `bench/`, 8) `init` universal.
