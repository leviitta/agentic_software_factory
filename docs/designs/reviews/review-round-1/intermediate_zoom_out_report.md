# Goldfish Review Report

**Target:** `docs/designs/factory-trustworthy.md` (documento completo)

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `egm-zoom-out` | completed |

Limitación del revisor: no leyó los archivos de baseline (`job.py`, `run.py`, `guard.py`, `config.json`, fragmento de settings, `detect.py`, `cli.py`, `concepts_brief.md`) ni verificó con código las referencias de línea. El documento no trae historial, así que se juzgó el texto actual contra "The Problem" (L15-42) y los informes de las Etapas 5, 6 y 7.

## Veredicto

El Blocker de la Etapa 5 sigue en pie. G8 y G9 siguen como objetivos (L53-54), con sus secciones 6 y 8 (L205-215, L226-234), los puntos 7 y 8 del orden (L404-405) y las entradas 10-12 de archivos (L487-500). No se recortó nada. La Alternativa R (L355-359) defiende el alcance con "se eligió un solo documento con las ocho piezas".

Las Etapas 6 y 7 no hicieron crecer el texto. No hay evidencia de adiciones posteriores. El riesgo es hacia adelante: varias de sus recomendaciones, aplicadas tal cual, agrandarían el diseño (hallazgo 5).

## Prioritized Findings (Blockers -> Major -> Nits)

### G9 y la mayor parte de G8 siguen fuera de los cuatro problemas - Severity: Blocker
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** L53-54, L205-215, L226-234, L404-405
* **Discrepancy Description**: G9 ("Modo local con revisión real. Cada job deja la rama `factory/<id>` y un `review.md`; el merge es solo fast-forward.") no corresponde a ninguno de los cuatro problemas (L19-40). El problema cercano, "se puede aprobar un diff y fusionar otro" (L24), lo resuelve la atadura al sha de G2 (L191-192), no el fast-forward. La sección 6 añade `git worktree list --porcelain`, `update-ref` con compare-and-swap y hasta tres reintentos, y un cambio incompatible declarado: "el historial de la base queda lineal" (L214, L249). L73 admite que el comportamiento en WSL y Windows se desconoce. De G8 solo se ancla `derive_surfaces` (L23, L42): el respaldo cerrado (L229) y el WARN de `doctor` (L234). Quedan fuera la enumeración de monorepos (L230), el reformateo del JSON a 2 espacios y los `.bak` (L232), la detección de `mode: github` por `gh auth status` (L233) y el caso "repo sin tests" como producto (CUJ 3).
* **Rationale & Recommendation**: Las piezas 0-6 del orden (L397-403) ya entregan la garantía de L13 sin G8 ni G9. Mover G9 y el resto de G8 a documentos propios. Conservar aquí solo `derive_surfaces` mínimo con respaldo cerrado y WARN de `doctor`.

### `autonomous` contradice el Problema 1 - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** L23, L47, L189-190, L417
* **Discrepancy Description**: L23 se queja de que "Un LLM es el único aprobador en todo lo que no sea riesgo alto o superficies auth/payments". `policy.autonomy: autonomous` (L189) hace que `human_required` devuelva falso para todo job, incluido auth/payments, y convierte la queja en modo opt-in. No tiene CUJ (CUJ 1 usa `supervised`, L84) ni dolor que lo pida. Deriva no señalada por la Etapa 5.
* **Rationale & Recommendation**: Función especulativa añadida a un diseño de endurecimiento. Quitarla de v1 y dejar la atadura al sha, que es el arreglo de raíz (L24). Elimina las precondiciones de L190 y la lógica de arranque de L417.

### G7 capa 2 (bench) sobredimensionada - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** L52, L236-242, L478-485
* **Discrepancy Description**: G7 es el medio de verificación, no resuelve ninguno de los cuatro dolores. Las capas 0 y 1 (L239-240) responden las preguntas abiertas de L71-76. La capa 2 (repo dorado, cinco tareas, `bench/run.py`, resultados fechados; L241-242, L484-485) depende de datos que aún no existen (L78).
* **Rationale & Recommendation**: Dejar capas 0 y 1 y diferir la capa 2. La Etapa 5 ya lo recomendaba y no se aplicó.

### La maquinaria de presupuesto excede el Problema 2 - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** L25-29, L48, L164-171, L283-287, L427
* **Discrepancy Description**: G3 pide tope por job, día y semana. Entregarlo trae `spend.jsonl` como segundo libro, ventanas UTC, `--scope`, `parked_from`, cinco transiciones nuevas desde `needs-human` (L168) y reanudación manual con `raise-budget <id> 0` (L169). Los spawns no medidos no suman al tope (L166), así que el tope es nulo en cuatro de cinco harnesses, frente a la promesa de L13 ("no gasta más que un tope conocido").
* **Rationale & Recommendation**: Tope por job y por día sobre `costs.jsonl`, sin semana, sin `--scope`, sin libro central (Alternativa F, rechazada en L283-287 por un contra que no justifica el costo). No adoptar las reservas de peor caso del catalizador de la Etapa 7.

### Recomendaciones de las Etapas 6 y 7 que agrandarían el diseño - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** L199, L253-359, L379-387
* **Discrepancy Description**: El texto aún no las incorpora. Si se aplican, el alcance crece sin que cambien los cuatro problemas: sandbox del SO (Etapa 5 catalizador 3, Etapa 7 B1; reabre las alternativas H, I y M); reservas de peor caso (catalizador 1); `patch-id` con cola de merges y lease de gate (catalizadores 5 y 6; "Lock fuera de la gate" ya está en L386); endurecer el guard con `shlex` y listas de opciones por verbo (M1), un parser mayor que el actual (L199).
* **Rationale & Recommendation**: Tratarlas como fuera de alcance o Future Improvements (L379-387). Aceptables sin crecer: la sección de Riesgos consolidada (M9), si solo reubica material existente (L162, L183-185, L203); reescribir las Alternativas con razones técnicas (B1). Las 18 alternativas (L253-359) ya pesan más que el Problema (L15-42); L, M, N, P y Q podrían acortarse. Para Bash, v1 debería denegarlo a spec/review y permitir un conjunto fijo al implementador.

### El Problema 4 se atiende con cinco mecanismos y uno no toca el síntoma citado - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** L36-40, L217-224
* **Discrepancy Description**: La sección 7 añade `stuck_minutes`, `status --stuck`, `errors.log` con `parked_kind="error"`, `run_max_idle_sec`, análisis transitivo de lock y timeout de 10 s (L219-224). L223 admite que el bug de `done` "salió de leer el código, no de ejecutarlo". El síntoma de L38 (un job esperando el lock ocupa un slot) no tiene arreglo propio: L224 dice que "No se cambia dónde se toma el lock".
* **Rationale & Recommendation**: Aplicar la recomendación de la Etapa 5 (item 7): arreglar `done` y dejar solo `job why`.

### El alcance medido por entregables es una reescritura del producto - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** L377, L393-405, L408-520
* **Discrepancy Description**: 10 PRs (puntos 0-9) y 16 grupos de archivos, con README, SKILL, perfiles regenerados y CI (L502-520). Solo `job.py` acumula diez cambios (L420-438). Los grupos 13-16 son accesorios de G7 y G8. L377 dice que cada pieza "se puede revertir por separado, salvo las que dependen de otra", pero el punto 0 necesita el guard del punto 1 (hallazgo 1 de la Etapa 6), lo que debilita el argumento de la Alternativa R.
* **Rationale & Recommendation**: Al recortar G7-capa 2, G8 y G9 estos grupos desaparecen o se reducen. Reconciliar L377 con las dependencias reales.

### El documento reconoce la deriva y la mantiene - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** L78, L359
* **Discrepancy Description**: L78 dice que G7 y G8 "se diseñan antes de tener los datos de la primera llamada real" y que "se revisa este documento antes de implementar esas piezas".
* **Rationale & Recommendation**: Convertir L78 en la decisión: mover G7-capa 2 y G8 a un segundo documento.

### Las garantías del Overview rebasan lo que el alcance entrega - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** L13, L65, L86, L162, L202
* **Discrepancy Description**: "no escribe fuera de su alcance" y "ninguno escribe fuera de su worktree" (L86) contradicen L65 y L202, que declaran experimentales los cuatro harnesses sin hook. Lo señalaron las Etapas 6 y 7.
* **Rationale & Recommendation**: Acotar el texto. No añade alcance.

## Mínimo coherente con los cuatro problemas

- Punto 0 (llamada real mínima en claude).
- Guard fail-closed con denegación por defecto en Write/Edit.
- Timeout y costo medido.
- Tope por job y por día.
- Atadura al sha.
- Gate vacía con `unknown` como vacuo.
- `done` corregido más `job why`.
- `derive_surfaces` mínimo con respaldo cerrado.
- Todo lo demás (G9, el resto de G8, `autonomous`, `--scope`, bench capa 2) a documentos o Future Improvements.
