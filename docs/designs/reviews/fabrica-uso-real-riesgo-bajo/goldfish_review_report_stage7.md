# Goldfish Annotated Review Report

**Target:** `docs/designs/fabrica-uso-real-riesgo-bajo.md` (`1..270`, FeatureRange)
**Fuente de hallazgos:** `critic_report.md` (Etapa 7). Los ids son los del informe de origen.
**Status:** resolved (auto accept: 17 PROPOSE FIX aplicados, 9 Nit aplicados, resto de Nit declinados)

Resumen de categorías: 17 PROPOSE FIX (2 Blocker, 15 Major), 0 CONTEST, 0 ESCALATE, 9 Nit con PROPOSE FIX y el resto de los Nit DECLINE. Verificado contra el código antes de categorizar: `cmd_approve` (`job.py:1772-1792`) pasa a `merging` sin revisores; `write_review_md` solo se llama tras el PASS de los revisores (`job.py:1497`); `human_required` se evalúa tras el aprobador (`job.py:1511`); `job.py:1605` es la rama no `local`; `policy.human_approval.risks` es `["high"]` y en `autonomous` solo cuentan las superficies (`job.py:417-418`).

## Prioritized Findings & AI Suggestions

### [Issue 1] [`egm-design`] design-1-1 - Severity: Blocker
*   **Affected Scope:** líneas 80, 136-140, 175 (Cambio 1, tope, CUJ 4)
*   **Discrepancy Description:** Estacionar por `diff_size` solo deja `job approve`, que aprueba a ciegas; no hay `review.md` en ese camino, `resume` solo atiende `budget` y `job why` no tiene pista para `diff_size`.
*   **Rationale:** El único camino real para un diff grande es aprobar sin ver, justo en los diffs más riesgosos.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Verificado: `cmd_approve` no exige revisores y `review.md` no existe en este camino. El hallazgo es válido y la salida tiene más de una respuesta defendible, así que la propuesta es la más corta y el autor decide.
*   ***Proposed Edit:***
    *   Location: Cambio 1, bullet «Tope»; CUJ 4; `NEXT_ACTION`.
    *   Change: un job estacionado por `diff_size` solo admite `job feedback` (pedir dividir el issue) o `job reject`; `cmd_approve` lo rechaza si `parked_kind == "diff_size"`. `NEXT_ACTION["diff_size"]` y `job why` lo explican. Quien quiera revisar a mano un diff grande sube `review.diff_max_lines` en la config y relanza. El texto «revisa con `review.md` o aprueba con `job approve`» se elimina.

### [Issue 2] [`egm-design`] design-1-2 - Severity: Blocker
*   **Affected Scope:** líneas 82-85, 120-128, 182-186 (Goals, CUJ 2, Cambio 2)
*   **Discrepancy Description:** (a) `risks` es solo `["high"]`; (b) en `autonomous` la condición 1 no opera; (c) una superficie comodín anula la condición 3; (d) el CUJ 2 contradice la config de `ratelimit`.
*   **Rationale:** El invariante «riesgo bajo sin persona, el resto con persona» no lo garantiza el mecanismo.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Los cuatro puntos son correctos contra el código y el texto actual.
*   ***Proposed Edit:***
    *   Location: Goals (condiciones 1 y 3), Cambio 2, CUJ 2.
    *   Change: (a) la config de ProyectoIS fija `human_approval.risks = ["medium", "high"]`. (b) La regla se declara para modo `supervised`; en `autonomous` solo operan las condiciones 2 y 3 (superficies y sin clasificar), y se dice. (c) «Clasificado» significa estar bajo una superficie que tiene entrada en `policy.surface_risk_floor`; una superficie sin piso declarado no clasifica. (d) El CUJ 2 usa un proyecto sin la superficie `ratelimit` configurada (`app/security.py` sin mapear), que es el caso que la regla protege.

### [Issue 3] [`egm-design`] design-1-3 - Severity: Major
*   **Affected Scope:** líneas 173, 197-198, 266
*   **Discrepancy Description:** `job.py:1605` es la rama no `local`; en `local` con remoto `job["base_ref"]` es `origin/<base>` obsoleto, así que el Cambio 1 calcularía un diff inflado y dispararía `diff_size` falsos. El Cambio 4 no es independiente.
*   **Rationale:** Dependencia oculta entre cambios.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Corrige mi descripción anterior: los llamadores son `create_worktree` (816) y `refresh_worktree` (838); en `local` el merge usa `refs/heads/<base>` (1602).
*   ***Proposed Edit:***
    *   Location: Cambio 4, Cambio 1 («Base única»), Rollout, Orden.
    *   Change: quitar la mención a `1605`; declarar que en modo `local` con remoto el Cambio 4 es prerrequisito del Cambio 1 y va antes en el orden de PR (o dentro del PR del núcleo).

### [Issue 4] [`egm-design`] design-1-4 - Severity: Major
*   **Affected Scope:** líneas 71, 173
*   **Discrepancy Description:** Se afirma que inyectar el diff es «la única vía»; pasar el worktree como `cwd` del aprobador no se evalúa.
*   **Rationale:** Afirmación de unicidad sin evidencia.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** `make_spawn` acepta `cwd` y el aprobador recibe `cwd=str(REPO)` (`job.py:1508`); no hay evidencia en el repo de por qué.
*   ***Proposed Edit:***
    *   Location: Problem causa 1; Cambio 1; Alternativas; Open Questions.
    *   Change: sustituir «la única vía que sirve» por «la vía elegida»; agregar la Alternativa H («pasar el worktree como `cwd` del aprobador») y la pregunta abierta «por qué el aprobador corre en `REPO`: aislamiento deliberado, `integrity_ok` o `SPECIAL_ROLES`».

### [Issue 5] [`egm-design`+`egm-style`] design-1-5 / style-1-3 - Severity: Major
*   **Affected Scope:** líneas 69-71
*   **Discrepancy Description:** «La orden literal probablemente pasa» se apoya en `git diff main...HEAD`, pero el prompt usa `origin/main...HEAD`, y no hay caso para el aprobador; dos «probablemente» sobre un `guard.log` que ya no existe.
*   **Rationale:** El título dice que el código «muestra cuatro causas» y solo una está confirmada.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Correcto.
*   ***Proposed Edit:***
    *   Location: Problem (frase introductoria y causa 1); plan de pruebas.
    *   Change: «El código apunta a cuatro causas; solo la del `cwd` está confirmada»; agregar a `bench/guard_cases.json` dos casos (`git diff origin/main...HEAD` para `reviewer-code` y para `approver`).

### [Issue 6] [`egm-design`] design-1-6 - Severity: Major
*   **Affected Scope:** líneas 80, 163, 175, 267
*   **Discrepancy Description:** El tope en líneas no acota el tamaño del prompt; faltan bytes, binarios y estimación de tokens.
*   **Rationale:** El costo declarado no está acotado.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Correcto: 400 líneas largas (lockfiles, JSON minificado) pasan.
*   ***Proposed Edit:***
    *   Location: Cambio 1 («Tope»), Costo, Config.
    *   Change: agregar `review.diff_max_bytes` (supuesto: 40 000 por defecto) junto a `diff_max_lines`; `git diff` sin `--binary` ya sustituye binarios por una línea. Declarar que el diff se re-embebe en cada reintento, revisor y ronda.

### [Issue 7] [`egm-design`+`egm-style`] design-1-7 / style-1-5 / style-1-9 - Severity: Major
*   **Affected Scope:** líneas 80, 90, 122, 148-152, 209-213
*   **Discrepancy Description:** «+30 puntos y ≥ 70 %» no se distingue del ruido (8/20 contra 14/20, p ≈ 0,1); la afirmación sobre 5/20 contra 14/20 no tiene cita; la detección es un `grep`; «≤ 1 por job» es ambiguo y la meta nunca se verifica porque la medición posterior es opcional.
*   **Rationale:** Sin poder estadístico ni regla de decisión.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Correcto; cito Fisher como cálculo propio sin fuente.
*   ***Proposed Edit:***
    *   Location: Goals, Cambio 6, CUJ 5-6.
    *   Change: borrar la frase estadística y declarar los umbrales como supuestos; la detección exige veredicto `CHANGES` o `ESCALATE` cuyo texto nombra el valor vacío o inválido de `TRUSTED_PROXY_COUNT`, no una mención; la meta verificable obligatoria es la medida de proceso (unidad fijada en style-1-4); la medida de detección sigue siendo opcional y el documento dice que sin ella la mejora no se verifica.

### [Issue 8] [`egm-design`+`egm-style`] design-1-8 / style-1-7 - Severity: Major
*   **Affected Scope:** líneas 86, 120, 126, 187
*   **Discrepancy Description:** La comprobación de nombres de `doctor` como error da falsos positivos (`tests/test_auth.py`, `docs/security.md`, `.env.example`) y choca con el CUJ 1.
*   **Rationale:** No hay forma de silenciar un falso positivo.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Correcto. El «error» fue mi elección y no tiene evidencia de baja tasa de falsos positivos.
*   ***Proposed Edit:***
    *   Location: Goals, Cambio 2 («Aviso en `job doctor`»), CUJ 1-2.
    *   Change: `doctor` reporta esos archivos como **aviso**; excluye `tests/` y `docs/`; el CUJ 2 aclara que la protección real es «sin clasificar → persona», no `doctor`.

### [Issue 9] [`egm-design`+`egm-style`] design-1-9 / style-1-6 - Severity: Major
*   **Affected Scope:** líneas 86, 182, 187
*   **Discrepancy Description:** `human_required` no tiene la lista de archivos y se evalúa tras pagar todo el ciclo; el texto dice que la condición 3 es «la única que requiere código nuevo» pero hay también `unclassified_files()` y la extensión de `doctor`.
*   **Rationale:** Se parkea el job después de gastar todo.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** La parte del costo se contesta en parte: la aprobación humana es la última etapa de todo job que la exige (`job.py:1511`) y las revisiones automáticas alimentan el `review.md` que lee la persona; no es un desperdicio. Lo válido es que falta calcular la lista una vez y corregir la afirmación.
*   ***Proposed Edit:***
    *   Location: Cambio 2; glosario.
    *   Change: `unclassified_files(job)` se calcula al entrar en la etapa de revisión (junto a `diff_text`) y se guarda en `job["unclassified"]`; `human_required` solo lee ese campo. Texto: «las condiciones 1, 2 y 4 no requieren código; la 3 requiere `unclassified_files`, el campo en `job` y la lectura en `human_required`». Añadir una frase que explique que la revisión humana va al final por diseño.

### [Issue 10] [`egm-design`+`egm-structural`] design-1-10 / structural-1-2 / structural-1-3 - Severity: Major
*   **Affected Scope:** líneas 184-185, 192, 197, 221-261 (Alternativas)
*   **Discrepancy Description:** A, B, D, E, F cierran con «se prefiere»; A es circular; G remite a «la revisión de la Etapa 5» sin enlace; faltan alternativas para las decisiones grandes.
*   **Rationale:** El estándar exige razones técnicas o de alcance.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Correcto.
*   ***Proposed Edit:***
    *   Location: Alternatives Considered.
    *   Change: reescribir cada «Reason for Rejection» con la razón técnica ya presente en «Cons»; enlazar G a `reviews/fabrica-uso-real-riesgo-bajo/zoom_out_report.md`; agregar las alternativas H (`cwd` del aprobador), I (`tests/` y `docs/` configurables en `policy.neutral_paths`), J (endurecer `human_required` para todos los modos) y K (un nonce aleatorio en lugar de `diff_id[:8]`).

### [Issue 11] [`egm-design`] design-1-11 - Severity: Major
*   **Affected Scope:** líneas 134, 192 (Cambio 3)
*   **Discrepancy Description:** El instalador no define rollback ni comprobación previa; `git check-ignore` funciona sin el archivo; con `--force` y `git add -f` el aviso desaparece.
*   **Rationale:** Estado a medias ante el error.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Correcto: comprobar antes de escribir evita el estado a medias.
*   ***Proposed Edit:***
    *   Location: Cambio 3.
    *   Change: el instalador ejecuta `git check-ignore -q` sobre la lista de rutas que va a escribir (la que luego alimenta el manifiesto) **antes** de escribir nada; si alguna está ignorada y no hay `--force`, termina con error sin tocar el repo. Con `--force` escribe y avisa; que el usuario haga `git add -f` queda fuera de alcance y se dice.

### [Issue 12] [`egm-structural`] structural-1-1 - Severity: Major
*   **Affected Scope:** líneas 154-267
*   **Discrepancy Description:** Falta una sección consolidada de Risks & Mitigations.
*   **Rationale:** Los riesgos están dispersos en bullets «Falla cuando».
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Correcto.
*   ***Proposed Edit:***
    *   Location: nueva sección tras Technical Plan.
    *   Change: tabla Riesgo / Mitigación con los de cada Cambio (tope que estaciona jobs legítimos, falsos positivos de nombres, comodín en superficies, `base_ref` obsoleta, costo del diff, medición sin poder) y mover el costo de 400 líneas desde «Falla cuando» a Costo (style-1-21).

### [Issue 13] [`egm-style`] style-1-1 - Severity: Major
*   **Affected Scope:** líneas 11, 17-18, 38
*   **Discrepancy Description:** «Terminado», «intentado» y «limpio» se mezclan sin definición.
*   **Rationale:** No queda claro si el control cuenta para G3.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Correcto.
*   ***Proposed Edit:***
    *   Location: glosario y Overview.
    *   Change: definir «terminado» (sus dos pasadas llegaron a `merged`), «intentado» (issue de la Fase 2 salvo el control) y decir «4 de 5 cuentan para G3; el quinto es el caso de control».

### [Issue 14] [`egm-style`] style-1-2 - Severity: Major
*   **Affected Scope:** líneas 13, 19-28
*   **Discrepancy Description:** La frase del alcance no menciona el estado condicional de la mejora 2.
*   **Rationale:** Falta la referencia.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Correcto.
*   ***Proposed Edit:***
    *   Location: Overview, último párrafo.
    *   Change: «la mejora 2 queda condicionada a la medición (Alternativa F)».

### [Issue 15] [`egm-style`] style-1-4 - Severity: Major
*   **Affected Scope:** líneas 57, 80
*   **Discrepancy Description:** «Denegación» sin unidad de conteo.
*   **Rationale:** El Goal «≤ 1 por job» es ambiguo.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Correcto.
*   ***Proposed Edit:***
    *   Location: glosario y Goals.
    *   Change: unidad = líneas del `guard.log` del job con rol `reviewer-*` o `approver`, contadas en total por job; cada línea cuenta, también las repetidas.

### [Issue 16] [`egm-style`] style-1-8 - Severity: Major
*   **Affected Scope:** líneas 114, 211
*   **Discrepancy Description:** Cifra doble («unos 8 USD» y «7,68») y extrapolación sin etiquetar.
*   **Rationale:** El costo salió de un job de 5 spawns, no de revisores sobre un diff de 400 líneas.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Correcto.
*   ***Proposed Edit:***
    *   Location: Open Questions y Cambio 6.
    *   Change: una sola cifra, «≈ 7,7 USD (extrapolación de la calibración: 20 × 2 × (0,124 + 0,068)); un diff de 400 líneas puede costar más por spawn».

### [Issue 17] [`egm-style`+`egm-structural`] style-1-10 / structural-1-5 - Severity: Major
*   **Affected Scope:** líneas 172-173 (Cambio 1)
*   **Discrepancy Description:** El párrafo «Qué» tiene ~200 palabras y mezcla función, base única, Cambio 4, prueba y aprobador.
*   **Rationale:** Redundante y difícil de leer.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Correcto.
*   ***Proposed Edit:***
    *   Location: Cambio 1.
    *   Change: dividir en viñetas «Qué», «Base única» (con la prueba), «Aprobador» y «Tope»; sin repetir «describen el mismo cambio».

## Nit

**PROPOSE FIX (baratos):**
*   **style-1-11** (11): cambiar «debió ver» por «no detectó».
*   **style-1-12** (69): «un defecto (`local-5`)».
*   **style-1-13** (71): citar `job.py:1508` donde se afirma que el diff no se ve.
*   **style-1-17 / structural-1-6** (101, 217, 255): dejar una sola fuente del criterio de disparo de la revisión adversarial; borrar el H3 de una línea.
*   **style-1-20 / style-1-28** (152, 211): quitar el texto repetido sobre las 20 repeticiones.
*   **structural-1-4** (207-213): el Cambio 6 gana un bullet «Qué» antes del condicional.
*   **structural-1-7** (116-152): agregar un CUJ para el Cambio 4 (modo `local` sin remoto) y otro para el Cambio 5 (tope por job).
*   **design-1-N1** (174, 265): marca con nonce aleatorio en lugar de `diff_id[:8]` (32 bits derivados del contenido que el autor del diff puede buscar por fuerza bruta).
*   **design-1-N5** (108-114): decir que, si el clon del piloto no existe, se usa el repo de fixture de `bench/golden/`.

**DECLINE:** style-1-14, 1-15, 1-16, 1-18, 1-19, 1-22, 1-23, 1-24, 1-26, 1-27, 1-29, 1-31, 1-32/1-33, 1-34/structural-1-9 (idioma de encabezados; se mantiene la convención de la plantilla EGM), structural-1-8 (glosario largo; se mantiene), design-1-N2, N3, N4, N6.
