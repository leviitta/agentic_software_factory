# Goldfish Review Report

**Target:** `docs/designs/fabrica-uso-real-riesgo-bajo.md` (archivo completo)

Etapa 8 (Intermediate Zoom Out), ronda 2 (final). Modo REVIEW. Contexto: `intermediate_zoom_out_report_round1.md` con la resolución del autor. Verificado contra `factory/bin/job.py` del checkout.

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `egm-zoom-out` | completed |

## Veredicto

0 Blocker, 1 Major, 3 Nit.

Los tres Major de la ronda 1 quedan cerrados en lo sustantivo: el 1 con mecanismo real (`resume` acepta `diff_size`), el 3 como decisión declarada (Alternativa K), y el 2 con conclusión defendible pero con una justificación falsa en el texto. No hay contradicciones nuevas entre Goals, Technical Plan, Detailed Implementation Plan y Verification: `resume` aparece de forma consistente en Goals (l. 91), CUJ 4, Cambio 1, Target File 1 y prueba 4(b). El Cambio 2 y la Alternativa K son coherentes entre sí.

## Cierre de los Major de la ronda 1

| Major | Estado | Nota |
| --- | --- | --- |
| 1. Salida «subir el tope» sin comando | Cerrado (no solo reformulado) | Ahora se agrega código: `cmd_resume` acepta `diff_size`. Es superficie nueva que la ronda 1 desaconsejaba, pero es decisión del autor, está en Target File 1 y tiene prueba (4b). Verificado: `park_human` guarda `parked_from` (`job.py:1268`), así que volver a la etapa de revisión reejecuta `diff_text`. |
| 2. `diff_size` duplica kinds / hueco en `cmd_approve` | Contestado; conclusión sólida, premisa falsa | Ver hallazgo 1. |
| 3. Estacionar antes de revisar | Cerrado como compromiso declarado | Alternativa K y Cambio 2 lo dicen sin el «no se pierde» engañoso. Se pidió exactamente esto. |

## Prioritized Findings (Blockers -> Major -> Nits)

### La justificación del rechazo solo a `diff_size` cita un hecho falso sobre `job.py:1514` - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Cambio 1 «Salida de `diff_size`» (l. 200); resolución del autor a Major 2
* **Discrepancy Description**: El texto dice que «el estacionamiento por política usa el valor por defecto `"blocked"` (`job.py:1514`)». En el código, `job.py:1514-1515` lanza `NeedsHuman(..., "approval")` de forma explícita; el único otro `"approval"` es `job.py:1630` (diff cambió al integrar la base). `"blocked"` es el default de `NeedsHuman` (`job.py:49`) y de `park_human` (`job.py:1265`), pero no de ese camino. Por tanto el argumento «una regla `parked_kind == "approval"` rompe el estacionamiento por política» es falso. Lo que sí sostiene la contestación: `escalate` (`job.py:1510`) pasa por `cmd_approve` hoy (`job.py:1772-1792` no mira el kind), y varios caminos con kind por defecto `blocked` (p. ej. `max_rounds` agotado, `job.py:1292`, o reintentos de merge, `job.py:1587`) también pueden llegar con `GATE: PASS` e `integrity_ok`. Se verificó que `NEXT_ACTION["escalate"]` (`job.py:1910`) solo anuncia `feedback` o `reject`, así que aprobar un `escalate` es capacidad no anunciada, no flujo documentado: la contestación es razonable pero queda como riesgo aceptado, no como necesidad probada.
* **Rationale & Recommendation**: Mantener el rechazo solo para `diff_size` (decisión de bajo riesgo, un cambio acotado). Corregir el texto: quitar la afirmación sobre `"blocked"` en `job.py:1514` y justificar con lo comprobable: «`escalate` y los parques `blocked` por `max_rounds` o reintentos de merge se aprueban hoy; una regla general cambiaría su comportamiento y queda fuera de alcance». Si no se corrige, un implementador que lea `job.py:1514` descubre que la premisa es falsa y reabre la discusión.

### El helper `merge_base(job)` pierde el parámetro `ref` que `diff_id` ya usa - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Cambio 1 «Base única»; Target File 1 (`diff_id` y `diff_text` «llaman al mismo helper `merge_base(job)`»)
* **Discrepancy Description**: `diff_id(job, ref=None)` (`job.py:473-477`) acepta una base explícita y `do_merge` la usa en `job.py:1628` con `resolve_base_ref()` tras integrar la base. El helper descrito solo usa `job["base_ref"] or base_ref()`.
* **Rationale & Recommendation**: Una frase: el helper conserva el parámetro `ref` opcional como hoy. Si no, la comparación de `job.py:1628` cambia de base en silencio.

### `resume` extendido reutiliza un guard pensado para presupuesto - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Cambio 1 «Salida de `diff_size`»; Target File 1 (`cmd_resume ~1845`)
* **Discrepancy Description**: `cmd_resume` hoy llama a `_require_budget_park` (`job.py:1795`, kind `budget` fijo, mensaje específico) y a `spend_report`/`_resume_after_budget` (`job.py:1808`), que comprueban topes de gasto, no de diff. `raise-budget` comparte `_require_budget_park`. El diseño no dice si `diff_size` se resuelve con una rama nueva o generalizando el guard.
* **Rationale & Recommendation**: Indicar «rama propia en `cmd_resume`, sin tocar `raise-budget`», para que la generalización no abra `raise-budget` a jobs `diff_size`. Detalle de implementación; basta una línea.

### Orden de las Alternativas: K precede a J - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Alternativas I, K, J (l. 306-322)
* **Discrepancy Description**: Tras añadir K, el orden en el documento es I, K, J. Si K se agregó para no renumerar, queda un salto de orden evidente.
* **Rationale & Recommendation**: Reordenar K tras J. Cosmético.

## Revisiones de scope creep y contradicciones

* Sin scope creep nuevo relevante. `resume` para `diff_size` es el único código adicional y está declarado en Goals, Technical Plan, Target File 1 y pruebas.
* La Alternativa K no contradice el Cambio 2: ambos dicen que el ciclo completo se conserva a propósito. «Es el mismo problema que el Cambio 1 corrige para `diff_size`» es una analogía algo forzada (en `diff_size` no hay ninguna revisión; en K sí habría), pero no es un defecto.
* CUJ 8 usa 3,42 USD, igual que el Cambio 5. Cifra reconciliada.
* Los Nit declinados en la ronda 1 (dos topes, nonce repetido, CUJ 7/8, Non-Goals, filas de Risks) siguen presentes. Se aceptan los argumentos del autor (sin impacto de alcance); no se vuelven a reportar.

## Verificado y correcto

* `cmd_approve` no revisa `parked_kind` (`job.py:1772-1783`): el hueco de `diff_size` es real y el rechazo dirigido lo cierra.
* `NeedsHuman.kind` es cadena libre (`job.py:46-52`), como afirma el diseño.
* `cmd_resume` hoy solo acepta `budget`; el diseño lo describe correctamente como cambio.


## Resolución (ronda 2, aplicada por el autor delegando)

*   Nuevo Major (premisa falsa del contest de Major 2): verificado en `job.py:1514-1515`; el estacionamiento por política usa `"approval"`, no `"blocked"`. Corregido: la justificación se reescribió en torno a `escalate` (`job.py:1510`) y `blocked` (`job.py:1292`).
*   Nits aplicados: `merge_base(job, ref=None)` conserva el parámetro de `diff_id`; `resume` tiene rama propia para `diff_size`; la Alternativa K va después de J.
*   Límite de la revisión: el subagente de la ronda 2 declaró que hizo una sola pasada sin lanzar el revisor `egm:egm-zoom-out` registrado.
