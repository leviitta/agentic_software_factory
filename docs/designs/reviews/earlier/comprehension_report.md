# Comprehension Report (ronda 3) — docs/designs/factory-trustworthy.md

Etapa 6 (Comprehension Test). Revisor: egm-comprehension, sin estándar de documento y sin contexto adicional. FeatureRange: líneas 1..650. DetailedRange: líneas 651..846.

## What this proposes

El documento propone endurecer la Agentic Software Factory para que una persona técnica lance varios jobs en paralelo y los deje sin vigilar. La garantía vale solo con el harness `claude` y `run.py` como orquestador. Tiene cuatro partes. Primero, un job no se fusiona si la compuerta (gate) no pudo fallar, y esa "gate vacía" se detecta con `fstep` y un canario. Segundo, hay topes de gasto por job, día y semana, con una estimación fija para los spawns sin costo medido. Tercero, el guard falla cerrado: hay lista de permitidos de Bash por rol, Write/Edit denegado por defecto y registro en `guard.log`. Cuarto, un job detenido explica la causa con `job why` y `status --stuck`.

El diseño añade además:
- `policy.autonomy`, con `supervised` y `autonomous`.
- Aprobación humana atada a un `diff_id` calculado con blob ids.
- Modo local con fast-forward y `review.md`.
- `init` universal, que deriva las superficies del árbol real.
- Un banco `bench/` con agentes reales, aislado y con tope de gasto.

Se entrega en 10 PR (0 a 9) revertibles. El PR 0 es una llamada real mínima que resuelve las preguntas abiertas sobre el guard y el costo.

## How the existing system works, per this document

Un job es un issue que avanza por las etapas intake → spec → build → gate → review → approve → merging → merged. También tiene las etapas de espera `needs-human` y `needs-info`. Su estado vive en `factory/jobs/<id>/job.json`, que solo escribe `job.py`. `job.py` no lanza agentes. `tick` y `make_spawn` solo arman los pedidos de spawn, y `run.py` los ejecuta en paralelo en hilos y escribe `costs.jsonl`.

Hoy la gate es el exit code de `checks.sh --full` más un holdout opcional. `cmd_approve` guarda `human_approval` sin identidad del diff. `do_merge` integra la base y sobrescribe `gate.sha`. El guard, que es un hook PreToolUse, solo protege `factory/jobs/` y los worktrees conocidos. Solo claude tiene hook y guarda costo; los otros cuatro harnesses solo tienen la reversión posterior `revert_paths`. `run.py` no tiene timeout. `done` ignora los jobs con `parked_reason`. `cmd_feedback` reinicia las rondas. `init` solo adapta el stack y deja las superficies con la plantilla `src/...`.

Pude parafrasear todas las secciones; no hay Blockers de paráfrasis.

## Hallazgos

**1. Major. Detailed Implementation Plan, tabla de PR (líneas 663 y 662 contra 734).**
- El PR 4 declara `Depende de: PR 1`, pero `regate` necesita la transición `needs-human` → `gate`. También necesita `park_human` con `parked_from` y la validación de `parked_kind` y `parked_from`.
- Todo eso se agrega en el PR 3, según la sección 2 y el ítem 6 del plan (`config.json`, línea 734).
- El PR 6 (`job why` con la fila `budget`, `stuck_minutes` de PR 3) declara solo PR 2.
- Un lector que siga el grafo y entregue el PR 4 sin el 3 no puede cumplir el criterio de "pruebas que deben pasar". La dependencia no está explícita.

**2. Major. "`dual`" y "harness" (líneas 11, 20, 313).**
- `dual` se usa como valor de harness y como precondición de `autonomous`, y no se define en ninguna parte.
- Solo se infiere que `run.py` lo trata como `claude`. Tampoco hay forma de saber dónde se configura el harness.
- "Harness" tampoco está en el Glosario, aunque es el eje de la garantía.

**3. Major. `gate_timeout_sec` (líneas 224, 290, 380).**
- Se usa como valor ya conocido (1800 s) en tres lugares. No aparece en el bloque de configuración ni se dice si es una clave existente o nueva.
- La regla `run_max_idle_sec > 2 × spawn_timeout_sec + gate_timeout_sec` depende de ella.
- No se sabe dónde se lee ni qué PR la introduce.

**4. Major. Términos propios de este proyecto sin definición en el documento.**
- **`run.py`:** el Overview lo usa antes de describirlo y no está en el Glosario.
- **`checks.sh`:** el Overview y el Glosario lo usan sin definirlo. La primera descripción es la de `fstep`, más adelante.
- **`slot`, `alloc_slot` y `waiting`:** aparecen en las líneas 61, 253 y 264. No se explica qué es un slot de concurrencia ni qué contiene `waiting`.
- **`init`, `doctor`, `mode: github|local`, `agent_type`:** se citan como comandos o campos conocidos. Falta decir quién escribe `mode`, dónde se fija y que `doctor` es un comando de diagnóstico.
- **`needs-info`:** es una etapa. No se dice quién la dispara ni cómo se sale (`reply`, línea 398).
- **`verification_cmd`, `max_risk`, `surface_risk_floor`, `STATE_RE`:** son nombres del código, sin definición inline.

**5. Major. Líneas 22 y 40, "Alcance y autoridad".**
- Menciona nueve piezas pero enumera solo cinco ("los tres topes de gasto, la aprobación fijada…, modo local, init universal y un banco"), y los "tres topes" no son tres piezas del Mapa.
- El texto condiciona "los PR 7 a 9" a los datos del PR 0 porque G7 y G9 no responden a los problemas. G8 (PR 8) sí responde al problema 1, así que no queda claro por qué el PR 8 está condicionado. Parece una inconsistencia.
- Tampoco se explica qué significa "condicionados a los datos del PR 0".

**6. Major. G1–G9 y "PR 0" (líneas 22 a 36).**
- El Alcance y el Mapa citan G7 y G9 y "PR 0 … PR 9" antes de que se definan las G (línea 67) y el PR 0 (línea 659).
- El lector no sabe qué es el "PR 0" hasta la línea 659, ni que "la sección N" del Mapa es la del Technical Plan.
- Las referencias a "los casos de la sección 4 del plan de pruebas" (G2, línea 70) y a "los casos de modo local del plan de pruebas" (G9, línea 77) no apuntan a ninguna sección con ese nombre. Los casos están en el ítem 9 del Detailed Implementation Plan.

**7. Nit. "Atascado" (línea 125 y sección 7).** El Glosario dice "etapa activa", término que no se define. Hay que decir si incluye `merging` y `gate` y si excluye `merged` y `rejected`.

**8. Nit. Cabecera (línea 4).** "Revisado dos veces con `egm-review`" no se explica. `egm-review` es una herramienta externa sin enlace.

**9. Nit. Línea 102.** "`drive()` evita `run.py`" y "`Factory.drive`" aparecen sin decir qué son. Se infiere que `drive` es un helper de `test_factory.py`.

**10. Nit. Nombres de archivo.**
- Se alternan `factory/bin/job`, `job.py`, `guard`, `guard.py` sin aclarar que son el mismo archivo (script vs módulo).
- En la línea 322 la lista de "Roles" usa `agents.implementers` y `agents.reviewers.*.agent` sin describir el esquema de `config.agents`.

**11. Nit. PR 1 y `scrub_env` (línea 699).** El PR 1 hace que `run.py` quite las variables de `safety.scrub_env`. Esa clave se agrega a `config.json` en el PR 2 (línea 734). Funciona por `DEFAULTS` en `safety.py`, pero la tabla no lo dice.

**12. Nit. CUJ 1 (línea 137).** "Etiquetados `factory`" presupone una etiqueta de GitHub que dispara el intake, y no se define.
