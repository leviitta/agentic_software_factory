# Informe Etapa 8: Zoom Out intermedio

**Objetivo:** `/mnt/c/Users/avdia/OneDrive/Desktop/Proyectos/Personales/AgenticSoftwareFactory/.claude/worktrees/concepts-brief/docs/designs/factory-trustworthy.md` (874 líneas, completo, tal como está ahora)

## Estado de revisores

| Revisor | Estado |
| --- | --- |
| `egm-zoom-out` | completed |

Limitaciones del revisor: leyó `zoom_out_report.md` y `goldfish_review_report.md`. No leyó `comprehension_report.md` ni `critic_report.md` (los hallazgos de la Etapa 7 se tomaron de `goldfish_review_report.md`). No re-verificó afirmaciones sobre el código base (`job.py`, `run.py`, `guard.py`, etc.). De `concepts_brief.md` solo buscó por palabras clave.

**Veredicto:** aprobado con cambios. El Blocker de la Etapa 5 sigue en pie y las ediciones posteriores agregaron alcance que los cuatro problemas no necesitan.

## Hallazgos

### 1. G7 y G9 siguen sin responder a ninguno de los cuatro problemas - Blocker
**Líneas:** 22, 34, 36, 75, 77, 413-428, 622-626, 693, 695.

Cita (L22): "Las piezas G7 (banco) y G9 (modo local) no responden a ninguno de los cuatro problemas de 'The Problem'; se incluyen por el brief".

La edición de la Etapa 7 (ítems 10 y 14) reescribió la justificación pero no quitó el alcance. Admitir la falta no la corrige:
- La Alternativa R (L565-566) se apoya en claves compartidas (`policy.autonomy`, `safety`, `parked_kind`, `parked_from`) y en que `init` es requisito de `supervised`. Eso vale para G8, no para G7 ni G9.
- G9 usa `merge_retries`, `review.md` y `update-ref`, y solo toca `diff_id` en un caso. G7 vive en `bench/` y no comparte nada con `safety`.
- El "condicionado al PR 0" no tiene mecanismo. El diseño completo de G7 y G9 ya está escrito (§6 L366-378, §9 L413-428, tablas de PR L693 y L695, pruebas L803 y L815-817, cuatro riesgos). Una condición sobre algo ya especificado es una promesa de rediseño, no una reducción de alcance.
- Agravante: `concepts_brief.md` (L90) deja el modo local como pregunta abierta, no como decisión. Citar el brief no resuelve el Blocker.

**Recomendación:** dejar en este documento solo el PR 0 y `bench/test_guard.py` (capa 0). Mover G9 y las capas 1 y 2 de G7 a documentos propios. Si el dueño mantiene el documento único, marcarlos "fuera del alcance de aceptación de este diseño" y sacarlos de la tabla de PR con contenido completo.

### 2. Wrapper `factory/bin/guard` con regla fail-closed por `FACTORY_AGENT` - Major
**Línea:** 333 (ítem 4 de la Etapa 7).

Cita: "decide solo con la variable de entorno `FACTORY_AGENT` ... si `guard.py` no arranca ... o termina con un código distinto de 0 y de 2, el wrapper sale con 2".

Sirve al problema 3, pero duplica la identidad del agente que `guard.py` ya calcula. Introduce un caso (config ilegible = "agente de la fábrica con rol desconocido") sin prueba en el plan. Depende de la herencia de `FACTORY_AGENT` (pregunta abierta, L97): si el PR 0 dice que el hook no hereda el entorno, el wrapper no protege nada. Es la parte más defendible de los agregados.

### 3. Gramática de Bash ampliada (opciones de git por verbo, rutas de Windows, `punctuation_chars`) - Major
**Líneas:** 338-341 (ítems 5 y 6).

Detalle excesivo dentro de una sección que declara "no es un sandbox" (L325). Tres capas de reglas de ruta (`realpath`, `os.path.isabs`, regex de unidad de Windows) existen para que `reviewer`, `intake`, `spec-writer` y `approver` ejecuten `git diff|log|show`, algo que podría llegar ya calculado en el prompt. La Etapa 5 (hallazgo 7) recomendaba lo contrario.

**Recomendación:** Bash solo para el implementador con el único argv `["bash","factory/checks.sh","--fast"]`. Elimina el comodín `"*"`, la lista de opciones de git, la regla de rutas y la tabla por verbo.

### 4. `done` con ciclos de locks - Major
**Líneas:** 125, 263, 400.

La regla de `done` incluye `parked_kind="lock"`, resolución de dueño, conjunto de visitados y ciclo tratado como atasco. El problema 4 pide corregir el bug de `done`, no resolver ciclos de locks. Hay que acotarlo a la regla simple que recomendó la Etapa 5 (hallazgo 8).

Relacionado: las transiciones nuevas de `needs-human` a cinco etapas (L263) son costo oculto de mantener tres topes. Con un tope por job (Etapa 5, hallazgo 3) bastaría reanudar a `build`. Se acerca al Non-Goal de L91.

Justificados y sin reproche: `Atascado` con `stuck_minutes` (L126, L382), `diff_id` (L316), `parked_kind` (al menos `budget`, `gate-vacuous`, `approval`, `lock` son necesarios; el resto sigue la convención del código).

### 5. Canario sin reducir (deuda de la Etapa 5) - Major
**Líneas:** 15-17, 69, 290-297, alternativas C y O.

Es el mecanismo más caro del documento (worktree temporal, dos corridas, `FACTORY_CANARY`, `canary.json`, estado `base_red`) y solo cubre la condición 3 (conteo cero o desconocido). La Etapa 5 (hallazgo 4) pidió tratar `unknown` como gate vacía y que el dueño lo declare. No se atendió.

Relacionado (L17, L196): la garantía 3 queda condicional a un PR 0 que aún no corre, y el diseño del guard (PR 1) y los PR 2-6 se escriben antes de ese dato (Etapa 5, hallazgo 9).

### 6. Orden de candados (`factory_lock` antes de `spend.lock`) - Nit
**Líneas:** 254, 401 (ítem 7).

Correcta, pero solo existe porque existe `spend.lock`, y este por el libro `spend.jsonl`, que la Etapa 5 (hallazgo 2) recomendó diferir. Cada ítem posterior (orden de candados, doctor que compara archivos, riesgo de divergencia L450, `--purge-jobs`, `window_start`, `read_spend` inverso) añade peso a un mecanismo que el problema 2 no necesita para su criterio central.

### 7. Cuatro alternativas nuevas (AB a AE) sin agrupar - Nit
**Líneas:** 622-644.

AB justifica G9, AC justifica G8, AD justifica G6. Son 31 alternativas (A a AE) sin tabla ni agrupación; la Etapa 5 (Nit 11) pidió agruparlas y se añadieron cuatro más.

### 8. Tope de USD 0,50 del PR 0 - Nit
**Líneas:** 464, 710.

L710 admite que el tope no impide que una sola llamada lo exceda. El PR 0 es la única pieza de `bench/` que sirve a los problemas (responde las preguntas abiertas de G5).

### 9. Referencia "G7 y G8" en la Alternativa R - Nit
**Líneas:** 22 vs 566.

L566 dice "G7 y G8 se diseñen antes de tener los datos del PR 0", pero L22 condiciona los PR 7 y 9 (G7 y G9). La edición del ítem 14 no se propagó a la Alternativa R. Debe decir "G7 y G9".

## Ediciones dentro del alcance (no revertir)
- Orden de pasos de `do_merge` local (L371-376): corrige un error real, pero solo si G9 permanece. Es arrastre: un Blocker de la Etapa 7 hizo madurar una pieza que la Etapa 5 pedía sacar.
- Reglas de `FACTORY_AGENT` vs `agent_type` (L329): sirve al problema 3.
- "Un `human_approval` anterior a esta versión se acepta" (L320): compatibilidad barata y correcta.
- Aclaraciones de lenguaje (ítems 15-23, 25-31, 33): no tocan alcance.

## Respuestas directas
- **¿Sigue en pie el Blocker de la Etapa 5?** Sí. L22 y L566 documentaron la excepción pero no la eliminaron.
- **¿Algún edit aplicado añadió alcance innecesario?** Sí: la gramática de Bash (ítems 5 y 6), la regla de orden de candados (ítem 7), la maduración de `do_merge` local (ítem 1) y, en menor grado, el wrapper (ítem 4) y las cuatro alternativas nuevas.
- **Efecto neto:** las etapas 6 y 7 ganaron consistencia y precisión, pero también alcance. Se pulió G9 y la gramática de Bash en lugar de reducir el diseño a lo que los cuatro problemas necesitan.

## Resumen por severidad

| Severidad | Cantidad | Temas |
| --- | --- | --- |
| Blocker | 1 | G7 y G9 sin problema que respondan (1) |
| Major | 4 | wrapper fail-closed (2); gramática de Bash (3); `done` con ciclos de locks (4); canario sin reducir (5) |
| Nit | 4 | orden de candados (6); alternativas AB-AE (7); tope PR 0 (8); "G7 y G8" en L566 (9) |
