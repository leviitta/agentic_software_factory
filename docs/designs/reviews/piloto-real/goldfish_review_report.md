# Goldfish Annotated Review Report

Status: resolved (auto accept). Aplicados 23 PROPOSE FIX (17 Major y 6 Nit); 2 partes contestadas (M2 y M8); 0 ESCALATE; 11 Nit declinados; 0 pendientes.

**Target:** `docs/designs/piloto-real.md` (líneas 1–223, FeatureRange). Fuente: `critic_report.md`, Etapa 7, ronda 1.

Resumen: 17 Major (16 PROPOSE FIX, 1 PROPOSE FIX con parte contestada) y 17 Nit (6 PROPOSE FIX, 11 DECLINE). Ningún ESCALATE. Dos fixes cambian el significado de una regla y necesitan tu aprobación expresa: M3 (regla de salida) y M5 (cómo se alimenta cada pasada).

## Prioritized Findings & AI Suggestions

### [M1] [`egm-design`, `egm-structural`] - Severity: Major
*   **Affected Scope:** documento completo (riesgos en L59–61, L123, L126, L140, L164)
*   **Discrepancy Description:** No hay sección Risks & Mitigations; faltan seguridad, saneado de logs y viabilidad de la ventana de Pro.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Válido. Los riesgos están repartidos y algunos no figuran (saneado sin dueño, 6–10 corridas frente a 1–2 jobs por ventana).
*   ***Proposed Edit:***
    *   Location: entre `## Technical Plan` y `## Alternatives Considered`.
    *   Change: agregar `## Risks & Mitigations`, tabla (riesgo, impacto, mitigación): tests lentos de TensorFlow (go/no-go de Fase 0, ver M7); regex de cuota errónea (tope de `quota_hits`, ver M2); cambio de sha a mitad del piloto (anotar sha por fila, G6); OneDrive/WSL (clon en WSL); saneado de `docs/piloto/` (el dueño revisa cada archivo antes del commit); ventana de Pro insuficiente (si tras la Fase 1 no caben 6 pasadas en 2 semanas, el dueño reduce a 3 issues o prolonga el corte); tope `per_job_usd` de 2 USD que estaciona jobs de un repo con TensorFlow (se sube con `raise-budget` y se anota); evaluador único (los umbrales son criterios de decisión, no estadística); límite semanal de Pro, no cubierto.

### [M2] [`egm-design`] - Severity: Major
*   **Affected Scope:** L28, L132–157, L171
*   **Discrepancy Description:** El PR de cuota no tiene tope de reintentos (bucle posible), la detección busca también en `out`, y la muestra real puede no llegar a existir.
*   ***AI Suggestion:*** PROPOSE FIX (la parte «capturar la muestra antes de escribir el PR» queda contestada: la decisión de orden está en L140 y el PR no depende de la muestra).
*   ***Justification:*** El bucle es real: `quota-hit` devuelve el intento y `tick-all` reanuda solo, así que un falso positivo reintenta sin fin. La detección ya exige `exit != 0` o `is_error` (L144), lo que limita los falsos positivos, pero hay que decirlo en Riesgos.
*   ***Proposed Edit:***
    *   Location: sección 2 del Technical Plan y archivos 1, 3 y 5 del plan detallado.
    *   Change: agregar `job["quota_hits"]` (contador por job) y la clave `safety.quota_max_hits` (3 por defecto). Al tercer golpe, `quota-hit` estaciona el job con `parked_kind="blocked"` en lugar de `quota`, para que lo vea un humano. Agregar el test correspondiente. Documentar el límite semanal como caso no cubierto en Riesgos.

### [M3] [`egm-design`] - Severity: Major
*   **Affected Scope:** L39–40
*   **Discrepancy Description:** La regla de salida tiene sesgo de supervivencia: los issues no terminados no entran en el denominador.
*   ***AI Suggestion:*** PROPOSE FIX (**necesita tu aprobación: cambia la regla de salida**)
*   ***Justification:*** Válido. Con 5 issues y 2 fallos el piloto pasaría con 3 limpios, y esa tasa de fallo es lo que G5 dice medir.
*   ***Proposed Edit:***
    *   Location: G3, bullet «Para pasar a automatizar».
    *   Change: el denominador de «dos tercios» pasa a ser los issues **intentados** (todos los de la Fase 2, excepto el caso de control `needs-info`). Un issue intentado que no llegó a terminarse, o que el humano rechazó, cuenta como no limpio. Se mantiene «al menos 3 issues terminados».

### [M4] [`egm-design`] - Severity: Major
*   **Affected Scope:** L39, L62
*   **Discrepancy Description:** El issue ambiguo no tiene criterio de acierto o fallo.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Válido; se registra pero no tiene consecuencia.
*   ***Proposed Edit:***
    *   Location: G3, Definiciones.
    *   Change: «Acierto: el job termina en `needs-info` sin llegar a `build`. Fallo: el job llega a `build`; es un hallazgo de intake. Se vuelve issue grave solo si llega a `merged`». Como el humano aprueba todo merge, llegar a `merged` implica que además falló la aprobación.

### [M5] [`egm-design`] - Severity: Major
*   **Affected Scope:** L33, L161, L172
*   **Discrepancy Description:** Las dos pasadas comparten un issue de GitHub y se contaminan; no se explica cómo se distinguen los jobs.
*   ***AI Suggestion:*** PROPOSE FIX (**necesita tu aprobación: cambia cómo se alimenta cada pasada**)
*   ***Justification:*** Válido, y más profundo de lo que dice el revisor. `queue_candidates()` en modo `github` excluye los issues que ya tienen job (`existing_issue_jobs()`, `factory/bin/job.py`), así que un segundo job para el mismo issue no se crearía. El modo `local` no lee issues de GitHub: lee `factory/backlog.md` (README, «modo local»). El diseño dice que cada issue pasa por ambos modos, pero no explica de dónde sale el trabajo de cada pasada.
*   ***Proposed Edit:***
    *   Location: Technical Plan, sección 3, y Fase 2.
    *   Change: cada issue del piloto existe dos veces con texto idéntico: una entrada en `factory/backlog.md` para la pasada `local` y un issue de GitHub con la etiqueta `factory` para la pasada `github`. Los jobs distintos tienen ids distintos porque son entradas distintas. El texto de las dos copias se guarda en `docs/piloto/<issue>/`. En la Fase 0 se comprueba con `job doctor` que ambas entradas se leen. Los comentarios de intake y las etiquetas de una pasada no llegan a la otra. Actualizar el archivo 12 del plan para crear los issues de GitHub y las entradas de `backlog.md`.

### [M6] [`egm-design`] - Severity: Major
*   **Affected Scope:** L163, L172, L189
*   **Discrepancy Description:** «Ninguna pasada apunta a `main`» depende de que el dueño edite `base_branch` a mano.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Válido; un olvido haría que `gh pr merge` aterrice en el `main` real del proyecto de magíster.
*   ***Proposed Edit:***
    *   Location: Fase 0 y Fase 2.
    *   Change: en la Fase 0, activar la protección de rama de GitHub sobre `main` de ProyectoIS (PR obligatorio y sin push directo), y antes de cada pasada comprobar que `base_branch` empieza por `piloto/`. Sin código nuevo.

### [M7] [`egm-design`] - Severity: Major
*   **Affected Scope:** L59, L170, L39
*   **Discrepancy Description:** La línea base de tests de ProyectoIS no es compuerta de Fase 0.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Válido; la pregunta abierta que decide la viabilidad no tiene paso que la responda.
*   ***Proposed Edit:***
    *   Location: Fase 0.
    *   Change: agregar la condición «`uv run pytest` sobre `piloto-base` pasa en menos de 2 minutos». Si no pasa, no hay go; el dueño decide entre arreglar la suite o cambiar de repo.

### [M8] [`egm-design`, `egm-structural`, `egm-style`] - Severity: Major
*   **Affected Scope:** L186–222, L140
*   **Discrepancy Description:** «Rejected by author» sin enlace y razones débiles en D, E y F.
*   ***AI Suggestion:*** PROPOSE FIX (la parte de la atribución queda contestada: el skill de drafting prescribe `Rejected by author:` para decisiones del autor y solo exige enlace al atribuir a un maintainer).
*   ***Justification:*** Las razones de D, E y F repiten la elección. Y la de D contradice la operación del piloto: es secuencial (`concurrency: 1`) y atendido, así que «quema los 2 reintentos de varios jobs» no aplica.
*   ***Proposed Edit:***
    *   Location: Alternativas D, E y F.
    *   Change: D, razón: «cambiar la fábrica cuesta un PR; sin él, cada golpe de cuota estaciona el job con un motivo impreciso y el humano debe revisar `stderr_tail`, lo que ensucia la métrica de dónde falla». Quitar «no sirve para automatizar». E, razón: «detecta el límite después de gastar el intento y duplica el mecanismo de estacionamiento». F, razón: «la configuración ya lo logra y un flag nuevo agrega una rama a `human_required()` sin ganancia».

### [M9] [`egm-structural`, `egm-style`] - Severity: Major
*   **Affected Scope:** L66, L132, L194
*   **Discrepancy Description:** «Opción B» choca con la Alternative B.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Válido; «opción B» venía de una pregunta de la conversación, no del documento.
*   ***Proposed Edit:***
    *   Location: L66 y encabezado de la sección 2.
    *   Change: reemplazar «opción B» por «detección en `launch()` con `quota-hit`», y referir a las Alternativas D y E.

### [M10] [`egm-structural`, `egm-style`] - Severity: Major
*   **Affected Scope:** L140
*   **Discrepancy Description:** «Etapa 5» es historia de proceso sin definir, dentro de la sección de arquitectura.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Válido; un lector nuevo no sabe qué es la Etapa 5.
*   ***Proposed Edit:***
    *   Location: sección 2, viñeta «Decisión mantenida tras la revisión».
    *   Change: dejar solo la decisión y el riesgo aceptado, sin mencionar la etapa ni un revisor. Agregar la Alternative G, «Capturar el mensaje real de límite antes de escribir el PR», con su contra (la muestra puede no llegar a existir) y su razón de rechazo.

### [M11] [`egm-style`] - Severity: Major
*   **Affected Scope:** L66, L184
*   **Discrepancy Description:** Se afirma que la máquina de estados no cambia, pero se modifican `tick-all`, `resume`, `waits_for_human()` y `NEXT_ACTION`.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Válido; es una sobreafirmación.
*   ***Proposed Edit:***
    *   Location: L66 y sección 5.
    *   Change: «No se agregan etapas ni transiciones. Cambian `tick-all`, `resume` y `waits_for_human()` solo para `parked_kind="quota"`; la gate y el guard no cambian».

### [M12] [`egm-style`] - Severity: Major
*   **Affected Scope:** L150–154
*   **Discrepancy Description:** Se anuncian tres consecuencias y hay cuatro.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Válido.
*   ***Proposed Edit:***
    *   Location: sección 2, viñeta de `tick-all`.
    *   Change: «tres consecuencias» pasa a «cuatro consecuencias».

### [M13] [`egm-style`] - Severity: Major
*   **Affected Scope:** L136, L138, L151–153
*   **Discrepancy Description:** La lista «El PR trae» omite el bloqueo de jobs nuevos, la reanudación automática y el cambio de `waits_for_human()`.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Válido; el criterio de merge no cubre lo que se entrega.
*   ***Proposed Edit:***
    *   Location: sección 2, viñeta «El PR trae».
    *   Change: completar con esos tres cambios, el contador `quota_hits` de M2 y la clave `quota_max_hits`.

### [M14] [`egm-style`] - Severity: Major
*   **Affected Scope:** L28 frente a L66, L132, G7
*   **Discrepancy Description:** L28 deja el cambio de código como condicional y G7 ya lo fija.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Válido.
*   ***Proposed Edit:***
    *   Location: L28.
    *   Change: reemplazar «con el cambio mínimo de código solo si el manejo del límite de Pro lo exige» por «y un PR previo a la fábrica que maneja el límite de Pro (G7)».

### [M15] [`egm-style`] - Severity: Major
*   **Affected Scope:** L54 frente a L36–40
*   **Discrepancy Description:** El Non-Goal excluye porcentajes, pero la regla de salida usa 20 %, 30 % y dos tercios.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Válido.
*   ***Proposed Edit:***
    *   Location: Non-Goal «Declarar porcentajes o conclusiones estadísticas».
    *   Change: «Los umbrales de G3 son criterios de decisión para el dueño, no estadística: con 3–5 issues y un solo evaluador, el resultado se lee como cualitativo».

### [M16] [`egm-style`] - Severity: Major
*   **Affected Scope:** G5, L171, L176, L178
*   **Discrepancy Description:** La unidad de la fila de registro es inconsistente (por issue o por issue y modo) y faltan campos.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Válido.
*   ***Proposed Edit:***
    *   Location: G5 y Fase 1.
    *   Change: G5 pide «una fila por issue y por modo (una pasada)», agrega el resultado de la mutación manual a la lista de campos, y la Fase 1 usa una fila marcada «calibración» que no cuenta en la regla de salida.

### [M17] [`egm-style`] - Severity: Major
*   **Affected Scope:** L121 (y L61)
*   **Discrepancy Description:** «Gasta menos ventana que `opus`» no tiene respaldo en el documento.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Válido; el documento no mide consumo por modelo.
*   ***Proposed Edit:***
    *   Location: tabla de configuración, fila de modelos.
    *   Change: «Es el modelo con el que corrió el banco 5/5 (`docs/resultados-de-ejecucion/README.md`). Se asume que consume menos ventana que `opus`; la Fase 1 lo mide».

## Nits

| Id | Hallazgo | Categoría | Nota |
|---|---|---|---|
| N1 | Glosario después de usar los términos | PROPOSE FIX | Mover el glosario al inicio del Technical Plan, antes del diagrama. |
| N2 | G3 sobrecargado | DECLINE | Se mantiene; las definiciones quedaron en un bullet propio dentro de G3. |
| N3 | Sección 2 larga y plana | DECLINE | Se corrige parcialmente con M12 y M13. |
| N4 | Fases y protocolo sin encabezado | DECLINE | Las viñetas de «Cierre» y «Orden de issues» se aclaran en M5 y M16. |
| N5 | Referencias cruzadas imprecisas | PROPOSE FIX | «ver Detailed Implementation» pasa a «ver Detailed Implementation Plan», y «archivo 2 del plan» pasa a «`run.py`, archivo 2 del plan detallado». |
| N6 | «Solución propuesta» huérfana | PROPOSE FIX | Mover el párrafo al final de Overview. |
| N7 | Criterio A con «o» | DECLINE | El OR es intencional y está definido («basta una»). «En total» se precisa en M16: por pasada. |
| N8 | Evaluador único, n pequeño | DECLINE | Cubierto en Riesgos (M1) y en M15. |
| N9 | Shas mezclados (G6) | DECLINE | Cubierto en Riesgos (M1) y en la fila de registro. |
| N10 | `per_job_usd` de 2 USD sin justificar | DECLINE | Cubierto en Riesgos (M1). |
| N11 | `config.json` y el sha | DECLINE | Es detalle de la Fase 0; `factory/config.json` queda en la rama desechable y no forma parte del sha de la fábrica. |
| N12 | «Merge roto» frente a la gate | PROPOSE FIX | Precisar: la corrida posterior al merge detecta conflictos con la base y regresiones que la gate no vio. |
| N13 | Commit de las citas | DECLINE | `5bf08d4` es el commit de `main` del repo de la fábrica; el HEAD que cita el revisor es la rama de este diseño. |
| N14 | Jerga «prueba de la trampa» | PROPOSE FIX | Reemplazar por «caso de control». |
| N15 | Reglas repetidas | DECLINE | Las repeticiones son referencias cruzadas útiles; se revisan al cerrar el documento. |
| N16 | Redacción imprecisa | PROPOSE FIX | «motivo falso» pasa a «motivo impreciso», «resultados confiables» a «resultados comparables», «sueño de 5 segundos» a «espera de 5 segundos», y L17 se limita a lo que respalda la Alternative B. |
| N17 | Estilo de Alternativas | DECLINE | El formato `Reason for Rejection: Rejected by author:` sigue la plantilla del skill. |
