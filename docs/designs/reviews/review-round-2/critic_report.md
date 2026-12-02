# Goldfish Review Report (Critic Review, Stage 7)

**Target:** `/mnt/c/Users/avdia/OneDrive/Desktop/Proyectos/Personales/AgenticSoftwareFactory/.claude/worktrees/concepts-brief/docs/designs/factory-trustworthy.md` (líneas 1..577, antes de `## Detailed Implementation Plan`)

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `egm-design` | completed |
| `egm-structural` | completed |
| `egm-style` | completed |

Nota: egm-structural y egm-style no leyeron los archivos de contexto (código); egm-design sí leyó `job.py`, `run.py`, `guard.py` y `config.json`.

---

## egm-design (estándar: feature-spec-standard)

Cumplimiento del estándar: Problem, Goals, Non-Goals, Architecture, Alternatives (A-X) y Risks presentes. Las brechas están en la calidad de los rationales de rechazo y en riesgos no cubiertos.

### Blocker

**B1. El canario puede "pasar" por la razón equivocada (líneas 244-250).**
- Texto: "El canario **pasa** si `checks.sh` sale con código distinto de cero; si sale con 0, `checks.sh` no detecta ni código que no compila".
- Un worktree temporal nuevo no tiene `node_modules`, venv ni artefactos. Falta de herramientas, falta de holdout o un timeout también dan código distinto de cero. El canario levanta la condición 3 (línea 244, "cero o desconocido") y el resultado se persiste por hash en `canary.json`, así que un falso positivo bendice `checks.sh` de forma permanente.
- Recomendación: exigir una corrida de control (worktree sin romper, mismo bootstrap que la gate, debe salir 0) antes de la corrida rota. Registrar código de salida y cola de salida en `canary.json`. Especificar timeout y qué pasa si la base ya está roja.

### Major

**M1. La señal de identidad del guard falla abierta (líneas 281, 83, 209).**
- Texto: "Sin ninguna de las dos señales, el guard actúa como hoy (no interviene)."
- Si el PR 0 muestra que `agent_type` no existe y el hook no hereda `FACTORY_AGENT`, toda garantía de falla cerrada desaparece sin aviso. Añadir autochequeo en `run.py` o `doctor` (spawn de prueba que debe ser denegado), o hacer que el guard falle cerrado cuando hay `FACTORY_JOB` y un cwd de worktree de fábrica. Hacer visible en el Overview que la garantía 3 (línea 17) es condicional al PR 0.

**M2. `patch-id` ignora espacios en blanco (líneas 137, 270, 532).**
- Texto: "`git patch-id --stable` del diff entre `merge-base` y `HEAD`, más un hash de la lista ordenada de archivos cambiados".
- Un cambio solo de indentación (Python, YAML, Makefile) conserva el patch-id. Contradice "Nunca fusiona un diff distinto al aprobado" (línea 137). Hashear `git diff --binary` normalizado o los blob ids por archivo, o declarar la brecha.

**M3. El gasto depende de estimaciones no conservadoras justo en el timeout (líneas 16, 211, 215).**
- Texto: "Si `measured` es falso (harness distinto de claude, o spawn matado por timeout), `run.py` anota `usd` igual a `safety.budget.unmeasured_usd_per_spawn[...]`".
- Un agente de 30 minutos puede costar más que una cifra fija; "conservadora" no tiene base (línea 185 admite que los números no se midieron). El sobrepaso por oleada no está acotado. Estimar en función de `seconds` por modelo, o exigir `--max-budget-usd` nativo; reformular la garantía 2 como condicional a la calibración del PR 0.

**M4. Huecos en la gramática de la lista blanca (líneas 288-291, 307, 311).**
- La regla 4 no cubre `--output=/tmp/x`, `-ofoo` ni opciones largas abreviadas; la lista de denegación es por forma exacta. `["git", "add", "*"]` permite `git add -f`/`-A`. `git commit -m "*"` como prefijo permite `--amend`, `--no-verify`. Un mensaje de commit que contenga `$` o empiece con `-c` se deniega (falso positivo sin caso en el banco de 24). El implementador no puede correr un test individual; no se dimensionan los reintentos legítimos.

**M5. La definición de atascado choca con reintentos y ticks largos (líneas 104, 331, 214, 227, 348, 213).**
- Texto: "Atascado: etapa activa, sin `parked_reason` y sin transición por más de `stuck_minutes` minutos". Dos timeouts de 1800 s suman 60 min y se marcan atascados con progreso real. `tick-all` corre gates en serie bajo `factory_lock` sin latido, y `run_max_idle_sec: 3600` puede disparar salida 2. Medir desde el último spawn/inicio de gate y hacer `run_max_idle_sec` mayor que la suma de timeouts, o reiniciarlo en cada tick.

**M6. Escritura doble de gasto sin orden ni recuperación (líneas 210-212, 219, 396, 432-442, 556).**
- `costs.jsonl` y `spend.jsonl` se escriben por separado; un fallo entre ambos las desincroniza. Definir orden, fuente ganadora, qué hace `doctor` ante discrepancia y la reconciliación tras `--purge-jobs`. `flock`/`msvcrt` no se excluyen entre `run.py` en WSL y `raise-budget` desde Windows sobre `/mnt/c`.

**M7. Rationales de Alternatives débiles frente a la regla del estándar (líneas 400-544).**
- N (484), P (496), L (472), Q (502), E (430), U (526) reafirman la decisión sin trade-off. F (434-436) y G (438-442) se cancelan: el diseño elegido es ambas, y sus contras ("dos fuentes") son el problema de M6. El contra real de P (cada job se reanuda a mano, línea 223) no se pondera. Todas inician con "Rejected by author:"; quitar el prefijo.

**M8. El modo autónomo quita aprobación humana basándose en nombres de directorio (líneas 56, 267-268, 352, 393).**
- Código de auth en `src/users/session.py`, `lib/security/`, `oauth` o `identity` no se detecta; `doctor` solo avisa si ninguna superficie coincide (línea 268). Exigir confirmación explícita del dueño de las superficies `auth` y `payments` derivadas en `init` antes de permitir `autonomous`.

### Nit

- N1 (línea 236): no dice quién inyecta `-json` a `go test`; contar eventos `Test` duplica subtests. Definir "contar".
- N2 (líneas 232-238): `fstep` confía en la salida del comando (`fstep test echo "5 passed"` pasa). Declararlo; Non-Goals solo menciona `assert True`.
- N3 (líneas 7-20): G2, G6 y G9 sin criterio de aceptación medible.
- N4 (líneas 80-89): siete preguntas abiertas, algunas en el camino crítico; ordenarlas por PR que bloquean.
- N5 (línea 108): `dual` ejecuta todos los spawns con la plantilla claude (`run.py`); decirlo explícitamente.
- N6 (líneas 280-283): el objetivo de 100 ms no está probado; arranque de Python y `git rev-parse` en `/mnt/c` (WSL) pueden superarlo.
- N7 (línea 221): confirmar que toda etapa que llama `make_spawn` tiene transición hacia `needs-human` (la línea 346 admite que `needs-info` no).
- N8 (línea 309): quitar `Bash(git:*)` del fragmento no afecta instalaciones previas; la capa queda más amplia de lo anunciado.
- N9 (línea 395, 285): agregar `spend.jsonl`, `spend.lock` y `canary.json` a `SCRIPT_OWNED` del guard.

---

## egm-structural (estándar: feature-spec-standard)

Veredicto: sin Blockers. Contenido requerido presente; los hallazgos son de encabezados, jerarquía, consistencia interna y renderizado.

### Major

**S1. Glosario vs tabla de `parked_kind` (líneas 103, 125, 255, 273, 322, 335-343).**
- Texto: "`parked_reason` con su `parked_kind`: humano, lock, slot, presupuesto, error". El resto usa `approval`, `budget`, `gate-vacuous`, `conflict`, `security`, `escalate`, `error`, `lock`. `humano`, `slot` y `presupuesto` nunca aparecen como valores. Definir un único conjunto cerrado y alinear glosario y tabla.

**S2. Alternatives A-X: "Rejected by author:" (líneas 406, 412, 418, 424 ... 544).**
- El estándar exige no atribuir un rechazo a un mantenedor sin enlace. J (460), K (466), P (496) y Q (502) son decisiones de diseño, no diseños rechazados, con Pros/Cons delgados o circulares.

**S3. Bloque de configuración (líneas 168-183, 356, 295-305, 187).**
- El fence es `text` con pseudo-YAML y marcadores (`human_approval: {...}`, `bash_allow: {<rol>: [<patrón>, ...]}`), pero `config.json` es JSON. Dar JSON válido y marcar los placeholders. Además, `per_week_usd: 100  # null = sin tope` (línea 179) y "ausencia de `budget` = sin tope" (línea 187) son dos representaciones de "sin tope".

**S4. Lista de la Capa 0 del banco (líneas 369-370).**
- La línea 370 ("    Los bypass conocidos se marcan `known_bypass`… Corre en el CI…") sigue a sub-viñetas sin línea en blanco y con 4 espacios; en CommonMark es continuación perezosa de la última sub-viñeta. Añadir línea en blanco e indentar al nivel del padre.

### Nit

- Línea 4: "ver `consolidated_review_report.md`" apunta a un artefacto de proceso en formato de código, no a un enlace; igual la ruta `../../concepts_brief.md` en la línea 111.
- Encabezados en idiomas mezclados (Overview, The Problem, Goals vs Glosario, Riesgos y mitigaciones, Compatibilidad hacia atrás); "Riesgos y mitigaciones" (línea 382) no coincide con "Risks & Mitigations" del estándar.
- Seudo-encabezados en negrita en secciones 3 y 5 (líneas 231-260, 279-313) mientras las demás usan viñetas; usar H4 o ninguno.
- G1-G9 y secciones 1-9 no se corresponden (G1=sección 3, G2=4, G3=2, G4=1); mezcla "sección 5", "G5" y "PR 5" (líneas 14-18, 55, 81, 89). Añadir mapa.
- Líneas 79-89: Open Questions cita "PR 0", "PR 2", "PR 5", "PR 7", "PR 9" definidos fuera del rango (línea 578+); línea 81 dice "Las tres primeras las resuelve el PR 0" pero hay 7 ítems; línea 162 dice "Las líneas de código citadas en este documento son del 2026-11-29" sin citar líneas.
- CUJ (líneas 113-149): G4, G5 y G7 sin CUJ; G7 sin entrada en "Hechos del código" ni en riesgos.
- Línea 379: "se ignoran como estimadas si `usd` es `null`" es ambiguo y choca con G3 (línea 57, "nunca como cero").
- Líneas 546 y 576: reglas horizontales solo en 7, 151, 546, 576; Riesgos queda como H2 dentro del bloque de arquitectura.

Verificado OK: sin fences sin cerrar; tablas de líneas 335-343 y 384-398 bien formadas; JSON de líneas 295-305 válido; A-X completo; cada Alternative tiene Pros, Cons y Reason for Rejection.

---

## egm-style (sin estándar)

Nota: cotejado contra el propio documento, no contra el código.

### Major

**T1. Garantías absolutas exceden los límites del diseño (CALIBRATE; líneas 15, 137, 246, 249, 274, 275).**
- Línea 15: "un job no fusiona si la compuerta no pudo fallar o no ejecutó tests, salvo que un canario haya demostrado que `checks.sh` falla ante código roto"; las líneas 246 y 249 limitan el canario a la condición 3 y a errores de sintaxis. Línea 137: "Nunca fusiona un diff distinto al aprobado" vs línea 274 ("un parche idéntico sobre una base distinta") y 275. Acotar al alcance verificado.

**T2. "No escribe fuera de su alcance" (líneas 17, 119, 279, 285).**
- La línea 285 permite escribir en `factory/jobs/<id>/` (fuera del worktree) y la 279 admite que un comando permitido "puede hacer cualquier cosa". La línea 119 no tiene el calificador de la línea 17. Reformular como "las herramientas Write/Edit/Bash del agente, mediadas por el guard".

**T3. `dual` como harness con hook (líneas 108, 13, 20, 74, 269).**
- Línea 108: "cuenta como harness con hook porque ejecuta con claude" vs línea 74 (opencode sin hook, inapto para modo desatendido). Aclarar si los spawns de opencode en `dual` quedan sin guard (ver también N5 de egm-design: `run.py` usa plantilla claude).

**T4. Hipótesis presentada como hecho (líneas 209, 83).**
- Línea 209: "Los hooks de Claude Code se ejecutan como procesos hijos y heredan el entorno"; línea 83 lo lista como no resuelto. Reescribir como supuesto confirmado por el PR 0.

**T5. "Estimación conservadora" sin evidencia (líneas 16, 57, 387, 538, 185, 388).**
- Línea 185: "Los números no salen de una medición". Usar "estimación fija configurable".

**T6. Comportamiento sin `safety` contradictorio (líneas 190, 377, 380, 560).**
- Línea 190: "El guard con falla cerrada no depende de `safety`: corre siempre" vs 377 ("conserva el comportamiento actual") y 560 ("Sin bloque `safety` el comportamiento no cambia"); la 380 dice que el guard deniega por defecto. Fijar una sola regla.

**T7. `costs.jsonl` heredado con `usd: null` (líneas 379, 57, 35).**
- "se ignoran como estimadas si `usd` es `null`" contradice G3 ("nunca como cero"). Decir si cuentan como 0, como estimación o se excluyen, y el efecto en los topes.

**T8. Vocabulario de `parked_kind` (líneas 103, 105, 335-343).**
- Duplica S1: definir el conjunto enumerado en el Glosario.

### Nit

- Línea 4: la cita a `consolidated_review_report.md` es un artefacto de proceso; quitar.
- Líneas 11, 22: "Los términos propios del proyecto están definidos en el Glosario." es relleno; línea 22 duplica la Alternative R (línea 504).
- Líneas 26, 60, 347: la salvedad "salen de leer el código, no de ejecutarlo" se repite tres veces; dejarla en la 26.
- Línea 87: "Se resuelve leyendo `Factory.drive`" es tarea, no pregunta abierta. Línea 331: "se compara con `gate_timeout_sec`" es impreciso (decir "debe superar"); "`stuck_minutes: 60` (minutos)" repite la unidad.
- Línea 131 vs 55: CUJ 3 dice "Si un job llega a `merging`, se estaciona por gate vacía"; G1 dice que no llega a `merging`.
- Línea 162: frase sobre líneas de código citadas sin citas en el rango.
- Líneas 208 y 26: "Hoy un agente colgado bloquea `t.join()`" repite el Problem.
- Línea 212: "un módulo pequeño nuevo" subjetivo.
- Línea 223: "Un aumento diario o semanal es global: ... y subir el tope no los reanuda" se contradice; separar.
- Línea 224: "hacen lo mismo que `cmd_feedback` y `cmd_approve`" es impreciso.
- Línea 225: "es un camino que el dueño eligió abrir" es retórico.
- Línea 226: "Ese ciclo queda acotado por el tope de gasto" ignora `raise-budget` y el reinicio de ventana.
- Línea 249: "El canario **pasa** si `checks.sh` sale con código distinto de cero" confunde; usar "aprobado" y "falla".
- Línea 263 repite 244-246. Líneas 268 y 358: WARN de `doctor` duplicado.
- Línea 274: "y se declara"/"se justifica" son relleno.
- Línea 311: "Riesgo:" duplica la fila 389.
- Línea 179: "null = sin tope" mejor como nota bajo el bloque.
- Líneas 370 y 557: "La meta de 100 ms ... es un objetivo" redundante; escribir "Objetivo no medido aún: 100 ms".
- Línea 395: "se relaja hasta que se reconstruya" sin mecanismo.
- Línea 552: "todos ignorados por git. El instalador agrega esas rutas" mezcla presente y futuro.
- Alternatives A-X: "Reason for Rejection: Rejected by author: ..." 24 veces; etiquetas en inglés con cuerpo en español.
- Alternative J (línea 460): "rompe el rollback de la máquina de estados" sin mecanismo.
- Líneas 66 y 105: "presupuesto" vs `budget` en nombres de kind.

---

## Failed Reviewers

Ninguno.
