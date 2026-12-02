# Comprehension Report — docs/designs/factory-trustworthy.md

Etapa 6 (Comprehension Test). Revisor: egm-comprehension, sin estándar de documento y sin contexto adicional. FeatureRange: líneas 1..390. DetailedRange: líneas 391..fin.

## Paráfrasis: FeatureRange (líneas 1..390)

**What this proposes**

El documento propone endurecer la Agentic Software Factory para que una persona técnica lance varios jobs en paralelo y los deje sin vigilar. Cada job es un issue que avanza por intake → spec → build → gate → review → approve → merge. El diseño garantiza cuatro cosas. Un job no fusiona si la compuerta (gate) no ejecutó checks reales: es "vacía" si no hay pasos lint/typecheck/test reportados, si `checks.sh` sigue siendo la plantilla, o si los tests ejecutados suman cero. En ese caso el job se estaciona en `needs-human`. El gasto tiene topes por job, por día y por semana, y un costo no medido se muestra como "no medido". Un `guard` que falla cerrado, con allowlist de Bash por rol, limita dónde puede escribir un agente. Y si el job se detiene, `job why` y `status --stuck` explican por qué. Además propone `policy.autonomy: supervised|autonomous` que apaga o enciende la aprobación humana, y la ata al sha aprobado. También propone fast-forward y `review.md` en modo local, un `init` que derive superficies del repo real, y un banco `bench/` con agentes reales, aislado y con opt-in.

**How the existing system works, per this document**

El estado de cada job vive en `factory/jobs/<id>/job.json`, que solo escribe `factory/bin/job.py`. `job.py` no lanza agentes: `make_spawn` arma el pedido y `run.py` lo ejecuta en hilos, sin timeout, y anota `costs.jsonl`. Solo claude guarda costo; los otros cuatro harnesses guardan `usd: null`, que el resumen muestra como `$0.000`. La gate pasa si `checks.sh --full` sale con 0, con un holdout opcional que se omite en silencio. El LLM aprueba salvo riesgo alto o superficies auth/payments, y esas superficies están escritas para `src/...`. `cmd_approve` guarda `{by, at, note}` sin sha, y `do_merge` sobrescribe `gate.sha` al integrar la base. El hook `guard` solo protege `factory/jobs/` y los worktrees conocidos, y solo existe para claude. `run.py` puede terminar con `done=true` con jobs pendientes.

## Paráfrasis: DetailedRange (líneas 391..fin)

**What this proposes**

Se entrega en diez PRs ordenados (0 a 9). Primero va una llamada real mínima en claude con tope de 0,50 USD. Luego vienen guard, spawn y costo, tope de gasto, autonomía y sha, gate vacía, diagnóstico, modo local, `init` y banco completo. El plan lista 16 grupos de archivos con cambios concretos: `run.py`, `job.py` (con funciones y comandos nuevos), `guard.py`, `config.json`, el fragmento de settings de Claude, `checks.sh` con `fstep`, las pruebas, `bench/`, `detect.py`, `cli.py`, perfiles de agentes, skill, README y CI. La verificación combina build del wheel (sin `bench/`), `selftest`, `test_guard.py`, `gen_agents.py --check`, la matriz de CI y una corrida manual con agentes reales. El criterio de éxito son cuatro "criterios por dolor".

**How the existing system works, per this document**

`run.py` usa `subprocess.run` (línea 65) y arranca sin chequear precondiciones. `job.py` tiene `make_spawn` (888), `park_human` (928), `run_checks` (726), `run_gate` (801), `human_required` (346), `cmd_approve` (1386), `do_merge` (1228), `tick` (984), `cmd_tick_all` (1296), `cmd_summary` (1461) y `cmd_doctor` (1529). `factory_lock` se mantiene durante todo `tick-all`. `init` y `detect.py` solo adaptan el stack. `claude-settings.fragment.json` autoriza `Bash(git:*)`. El CI ejecuta `selftest` (21 pruebas) en una matriz ubuntu/windows con Python 3.9 y 3.12. Existe `scripts/gen_agents.py`, que regenera perfiles para codex, antigravity y pi.

## Hallazgos

1. **Severidad: Major**
   **Ámbito:** líneas 396 y 397; Technical Plan §9 (línea 240).
   **Descripción:** el orden dice que los puntos 0 y 1 no dependen de nada, pero el punto 1 (guard) depende de las respuestas del punto 0 (`agent_type`, herencia de `FACTORY_AGENT`). El propio punto 0 dice que "los puntos 1 y 3 dependen de sus respuestas". Un lector nuevo no puede reconciliar ambas frases. Además, el punto 0 pide un `smoke_harness.py` que verifica que el hook dispare, y para eso hace falta el guard y `guard.log` del punto 1.

2. **Severidad: Major**
   **Ámbito:** Alternativa A (línea 257) frente al orden final.
   **Descripción:** la razón de rechazo cita un "orden final" (guard sin LLM, costo, tope, `supervised`, atascos, gate vacía, banco real, `init`). Ese orden difiere del Detailed Plan: allí el punto 0 es una llamada real, y el banco completo es el último, después de `init`. No se explica cuál prevalece. Tampoco se define "brief" (líneas 397 y 263: "la definición del brief", "el lugar que ocupa en el brief"). El lector no tiene ese documento.

3. **Severidad: Major**
   **Ámbito:** Technical Plan §3, condición (3) (línea 177), frente a G1 (línea 46) y Alternativa O.
   **Descripción:** la condición 3 es difícil de seguir. "Suma de conteos de pasos `test` es 0 y ninguno es `unknown`" implica que un solo paso `unknown` hace que la gate no sea vacía, aunque haya otros pasos con 0. G1 dice "el conteo de tests ejecutados es cero". Además `fstep test true` engaña a la detección (línea 183), con lo que la "compuerta que puede fallar" se evade trivialmente. Falta decir explícitamente si un repo que usa un runner fuera de la tabla (`unknown`) queda efectivamente sin protección, y que esto contradice el objetivo de G1 para stacks como rspec o unittest.

4. **Severidad: Major**
   **Ámbito:** G2 y §4 (líneas 47 y 189).
   **Descripción:** G2 dice que `autonomy` "decide si se aplica `human_approval`". La sección 4 dice que con `autonomous` ningún job pide aprobación humana por política. La paráfrasis es consistente. Pero el nombre `autonomous` y la sección 5 ("el guard actúa como hoy" para no-agentes) no aclaran qué ocurre cuando el LLM aprobador es el único control en `autonomous`. Tampoco queda explícito qué protege contra un merge malo en `autonomous` más allá de la gate. Es un riesgo aceptado y no se declara como tal.

5. **Severidad: Major**
   **Ámbito:** §2, líneas 168 y 169.
   **Descripción:** `raise-budget` con `--scope day|week` "no reanuda" a los jobs, y cada uno se reanuda con `raise-budget <id> 0`. Pero §2 dice que `raise-budget` "devuelve el job a `parked_from`" y que `<usd>` sube el tope. Con 0 y `--scope job`, no queda claro que se pueda reanudar si el tope diario sigue alcanzado (se volvería a estacionar al instante). No se aclara el orden de operaciones. Además, "`kind`" y "`parked_kind`" se usan como si fueran el mismo campo (`NeedsHuman(kind=...)` frente a `parked_kind="budget"`), sin definirlo.

6. **Severidad: Major**
   **Ámbito:** Technical Plan §7, línea 223.
   **Descripción:** la definición de `done` es difícil de seguir ("todo job no terminal espera a una persona de forma directa o transitiva (un lock cuyo dueño espera a una persona)"). "Lock" y "slot" como razones de espera (`parked_reason` con `kind` humano, lock, slot, línea 220) no están definidos en el documento. Se asume que el lector conoce el mecanismo de lock por job frente a `factory_lock` (que sí aparece en la línea 224, con otro sentido). Son dos "locks" distintos sin distinción explícita.

7. **Severidad: Major**
   **Ámbito:** referencias a la numeración de decisiones: "decisión 2, opción B" (159), "decisión 1, opción A" (173), "decisión 3, opción A" (194).
   **Descripción:** remiten a un documento de decisiones externo que no está enlazado ni resumido. El lector no puede resolver qué decisiones son. Las Alternativas A..R ayudan, pero no están etiquetadas con "decisión N, opción X".

8. **Severidad: Major**
   **Ámbito:** términos propios no definidos.
   **Descripción:**
   - `park_human`, `NeedsHuman`, `fail_round`, `rounds_used` y `parked_kind` (líneas 29, 166 y 178) se usan sin definición. `parked_kind` aparece en los Non-Goals (línea 67) antes de explicarse.
   - `holdout` aparece en el Problem y se define solo implícitamente ("holdout opcional", `factory/holdout`). No se dice qué es: ¿un conjunto de tests ocultos?
   - `surfaces`, `implementers`, `protected_paths`, `allowed_paths` y `validate_tasks` carecen de definición. Se infieren por contexto, pero `allowed_paths` "de su tarea" no se explica.
   - `revert_paths` ("reversión posterior") se menciona sin definir cuándo ocurre.
   - Las "seis integraciones" (egm, graphify, headroom, ponytail, caveman, karpathy) solo se nombran. No se dice qué son ni por qué se apagan.
   - El modo `dual` (línea 190) no se define. "Los únicos con hook" supone que `dual` incluye claude.
   - `drive()` (línea 75) aparece sin contexto.
   - `needs-info` aparece en la línea 220 sin explicar la máquina de estados completa.
   - `gate.sha`, `mode: local|github` y "oleada" (wave) carecen de definición explícita. "Oleada" se infiere.

9. **Severidad: Major**
   **Ámbito:** CUJ 1 (línea 86) y CUJ 4 (línea 104).
   **Descripción:** CUJ 1 usa `supervised` y dice que los jobs de riesgo bajo y medio avanzan hasta fusionarse con `run.py` en marcha. Pero en CUJ 4 el dueño aprueba con `job approve` cuando `human_required` es verdadero. CUJ 1 no aclara cómo queda decidida la aprobación del LLM en jobs de riesgo bajo o medio, ni dónde se establece "riesgo". Tampoco se define cómo se calcula el nivel de riesgo.

10. **Severidad: Major**
    **Ámbito:** Detailed Plan, ítem 1 de `run.py` (línea 414) frente a §1 (línea 157).
    **Descripción:** §1 dice `Popen` con `timeout`, pero `Popen` no recibe un argumento `timeout`. El timeout se aplica en `communicate` o `wait`. No es un término de este proyecto, pero la descripción puede inducir a error al implementador. Es un descuido de precisión.

11. **Severidad: Nit**
    **Ámbito:** G8 (línea 52) y §9.
    **Descripción:** G7 dice "2-3 tareas doradas ... con tres trampas", mientras §9 y el plan dicen "dos tareas normales y tres trampas" (cinco en total). Las cifras no coinciden.

12. **Severidad: Nit**
    **Ámbito:** Open Questions (líneas 71 a 78) frente al Detailed Plan.
    **Descripción:** se afirma que "Hay que confirmar la herencia en la primera llamada real". El plan pone esa llamada en el punto 0. Sin embargo, "Tabla de conteo por runner" y "Repos con solo lint y typecheck" no tienen un responsable ni un plazo. Quedan abiertas pese a que la sección 3 ya fija una decisión (la consecuencia de la línea 177).

13. **Severidad: Nit**
    **Ámbito:** G9 (línea 54) y Open Questions (línea 73).
    **Descripción:** G9 y la pregunta sobre `update-ref` en WSL y Windows se remiten una a otra sin explicar por qué importa. Los lectores sin contexto de WSL no entienden el riesgo.

14. **Severidad: Nit**
    **Ámbito:** "Tu sesión normal" (línea 158 y 197).
    **Descripción:** el documento cambia al "tú" dirigido a un lector no identificado. Debería referirse al dueño o al usuario.

15. **Severidad: Nit**
    **Ámbito:** G3 y G6 (línea 51) frente al plan.
    **Descripción:** G6 habla de "atascado distinto de esperando" (línea 51). §7 define "estacionado" y "atascado", y usa "esperando" y `waiting` en otros lugares (línea 161) sin definirlo. Hay tres términos para un concepto con dos o tres estados.

16. **Severidad: Nit**
    **Ámbito:** referencias de línea (`job.py:888`, `run.py:65`, etc.).
    **Descripción:** son números de línea de código que no están en el documento y que cambiarán con los PRs anteriores del orden. Son frágiles, aunque útiles hoy.

## Conclusión de la prueba

Ningún apartado quedó imposible de parafrasear: no hay Blockers. El documento es en general autocontenido en su lógica de diseño. Los gaps principales son el orden contradictorio de los puntos 0 y 1, las referencias a un "brief" y a "decisiones" externas, y un conjunto de términos internos sin definir (holdout, `parked_kind` frente a `kind`, `dual`, las seis integraciones, `drive()`, lock frente a slot).
