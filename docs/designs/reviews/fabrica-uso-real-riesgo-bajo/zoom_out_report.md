# Goldfish Review Report

**Target:** `docs/designs/fabrica-uso-real-riesgo-bajo.md` (archivo completo)

Etapa 5 (Initial Zoom Out Review), re-auditoría tras ediciones, tratada como revisión nueva. Modo REVIEW.

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `egm-zoom-out` | completed |
| `egm-inventive-catalyst` | completed |

## Veredicto

Sin Blockers. 4 Major, 7 Nit. El núcleo (inyectar el diff en el prompt, tope que estaciona, no tocar el guard) es simple y coherente con el código. Los problemas están en lo que se le cuelga alrededor: medición desproporcionada, regla de "sin clasificar", base del diff indefinida y una fuente duplicada para `.gitignore`.

Afirmaciones verificadas contra el código por ambos revisores: el aprobador corre con `cwd=REPO` (`job.py:1508`); `git diff main...HEAD` está permitido (`bench/guard_cases.json:22`); `GIT_OPTS["diff"]` no admite `-U/-p/--patch` y `shell_issue` rechaza `| ; & < > ( )` y `$` (`guard.py`); `per_job_usd: 5` (`safety.py:23`); `install()` revierte ante cualquier excepción (`cli.py:152-166`); `human_required` solo mira riesgo y superficies (`job.py:411-419`); `budget_check` corre antes de cada spawn (`job.py:1211-1220`).

## False Compromise (inventive catalyst)

Ningún falso compromiso Blocker. Los puntos 1 a 4 de abajo se reportan como hallazgos (Major 4 y Nits 7 a 10).

## Prioritized Findings (Blockers -> Major -> Nits)

### Medición desproporcionada que bloquea el núcleo - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Cambio 6, archivo 11 de Target Files, orden de rollout (líneas ~56-61, 94, 151-153, 213, 272-275)
* **Discrepancy Description**: La línea base se toma antes de fusionar el Cambio 1 y depende de un diff de `local-5` que quizá no existe, de una tarea dorada nueva, de una clave de juez nueva en `bench/run.py` y de un mecanismo de repetición marcado "por definir". Reconstruir un diff sintético que reproduzca el defecto mide si el revisor halla lo que el autor ya sabe que está. Los umbrales (≤50 %, +30 puntos, ≥70 %) son inventados y el doc lo admite. Es un experimento de un solo caso, sobre una superficie fuera del riesgo bajo (línea ~194).
* **Rationale & Recommendation**: El Cambio 1 es barato y reversible; no lo condiciones a este experimento. Deja en este diseño solo la medida de proceso: 2 jobs completos y denegaciones por rol en `guard.log` (ya existe, `guard.py:68-79`). Mueve diff congelado, tarea dorada y clave de juez a otro diseño o márcalos opcionales y no bloqueantes. Declara qué se hace si los revisores muestran ~0 denegaciones (la causa 1 queda desmentida salvo para el aprobador).

### Regla "sin clasificar" por defecto-denegar - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Cambio 2 (líneas ~32, 124-129, 222; `job.py:411-419`)
* **Discrepancy Description**:
  a) `tests/` y `docs/` quedan cableados en código. Un proyecto con `test/`, `spec/` o `documentation/` tendrá todo "sin clasificar". Es política dentro del orquestador, sin opción de config.
  b) Fuerza `human_required=True` también en modo `autonomous`. Ese modo existe para que solo `auth` y `payments` exijan persona (`job.py:412-418`). Con la regla, `autonomous` queda inútil fuera de `tests/` y `docs/`. El doc lo llama "costo aceptado" (línea ~126) sin declarar que cambia la semántica de un modo existente.
  c) `doctor --check surfaces` con lista de nombres es redundante con la condición 3 y da falsos positivos: `rate` coincide con `generate`, `migrate`, `operate`, `iterate` y termina con exit 1. El doc ya admite que no detecta `app/utils.py` (línea ~129). `cmd_doctor` ya emite un aviso cuando ninguna superficie coincide con archivos rastreados (`job.py:2223-2228`) y el doc no lo menciona.
* **Rationale & Recommendation**: Declara explícitamente el efecto sobre `autonomous` o limita la regla a `supervised`. Decide si las rutas seguras son configurables. Reutiliza o extiende el aviso existente de `doctor`; descarta la lista de nombres o déjala como `warn`.

### "Mismo diff" sin base definida - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Problem 3 (línea ~21), Cambio 1 (líneas ~28, 100-115), Cambio 4 y Rollout (líneas ~138-141, 206)
* **Discrepancy Description**: Hoy hay dos bases. `diff_id` usa `base_ref()` (`job.py:473-478`), que en modo `local` es la rama base. La orden al revisor y el gate usan `job["base_ref"]` (999, 1041, 1056, 1483), que en modo `local` con remoto es `origin/<base>`. El doc dice "igual que diff_id" y a la vez "contra la base del modo del job": no son lo mismo mientras el Cambio 4 no se aplique. Los jobs en vuelo conservan el `base_ref` viejo. El Rollout llama independiente al Cambio 4, y no lo es para la coherencia del diff. Además, `resolve_base_ref` no "exige remoto": hace `git fetch` con `check=True` si existe `origin` (`job.py:805-811`); el fallo real es un `origin` sin la rama base.
* **Rationale & Recommendation**: Fija que `diff_text` usa `base_ref()`, igual que `diff_id`. Declara el Cambio 4 como prerrequisito del Cambio 1 en modo `local`, o que los jobs en vuelo terminen antes de actualizar. Reescribe la causa del Problem 3 para que la prueba (e) apunte al fallo real.

### Lista de `.gitignore` duplicada a mano - Severity: Major
* **Reviewer Lens:** `egm-inventive-catalyst`
* **Affected Scope:** Cambio 3 y punto 1 de Target Files (`job.py` `doctor`)
* **Discrepancy Description**: El doc dice derivar la lista de lo que escribe el instalador para evitar desajuste, pero fija a mano en `doctor` `.claude/settings.json`, `.claude/agents/*.md`, `.agents/**/*.md`, `factory/config.json`, `factory/backlog.md`. El instalador ya tiene una fuente única: `.factory-backup/manifest.json`, campo `owned` (`cli.py:281`). Con dos listas el desajuste queda garantizado y los harnesses distintos de `claude` quedan fuera.
* **Rationale & Recommendation**: Que `doctor` y el instalador lean el mismo manifiesto. Pasivo: `.factory-backup/` está ignorado, así que en un clon fresco `doctor` no lo tiene y debe degradar con un aviso; mantener estable el esquema.

### `git check-ignore` no sirve para el caso de `doctor` - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Cambio 3, CUJ 3 (línea ~134)
* **Discrepancy Description**: `git check-ignore` no expande globs y, para archivos rastreados, reporta "no ignorado" salvo con `--no-index`. CUJ 3 promete que `doctor` "sigue reportándolos".
* **Rationale & Recommendation**: Documenta `--no-index` y la expansión de globs, o `doctor` no detectará nada en un repo ya commiteado.

### Comprobación `per_job ≤ per_day` especulativa - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Cambio 5 (líneas ~145, 225, 240f)
* **Discrepancy Description**: El incidente fue el contrario (tope por job demasiado bajo). El cambio real es una edición de config en otro repo. Con topes `None` la comparación lanza `TypeError` (`test_factory.py:693, 739` usan `None`).
* **Rationale & Recommendation**: Quítala; si se queda, protege `None`.

### Tope contado solo en líneas - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Cambio 1 (líneas ~117, 221), sección Costo
* **Discrepancy Description**: Un diff de 300 líneas con archivos minificados o líneas enormes entra completo y rompe el control de costo que la sección Costo dice tener.
* **Rationale & Recommendation**: Cuenta también caracteres con un múltiplo fijo, o anota el límite conocido.

### Segunda comprobación del tope en `approve` redundante - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Cambio 1 (líneas ~117, 221)
* **Discrepancy Description**: Entre `review` y `approve`, `integrity_ok` ya invalida cualquier cambio de worktree (`job.py:1489-1491`); el diff es idéntico.
* **Rationale & Recommendation**: Quita la comprobación repetida.

### Altitud: detalle de implementación en el diseño - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Technical Plan (líneas ~102-111), Detailed Plan
* **Discrepancy Description**: Pseudocódigo, números de línea (`~470`, `1148`, `2171`, `2317`), `d.count("\n")`, formato exacto de la marca `DIFF-<diff_id[:8]>`, mensajes de error y subpruebas a-f. Los números de línea se desfasan con cualquier commit.
* **Rationale & Recommendation**: Deja interfaces y flujo de datos; mueve el detalle al PR.

### Citas de código desfasadas - Severity: Nit
* **Reviewer Lens:** `egm-inventive-catalyst`
* **Affected Scope:** referencias a `job.py` en el documento
* **Discrepancy Description**: `NeedsHuman.kind` está en `job.py:46`, no 49. La orden a los revisores está en `1483-1485` (`make_spawn` en 1486), no `1477-1480`; puede ser de `c71ecf7` sin declararlo.
* **Rationale & Recommendation**: Corrige o declara el commit de referencia.

### Tope de gasto blando aceptado como inevitable - Severity: Nit
* **Reviewer Lens:** `egm-inventive-catalyst`
* **Affected Scope:** Cambio 1 "Falla cuando", Cambio 5, Alternativa B
* **Discrepancy Description**: Se acepta "un spawn caro puede excederlo" tres veces como ley, pero el código tiene `unmeasured_usd_per_spawn` y calibraciones de 0,124 y 0,068 USD por spawn. `budget_check` podría estacionar si `gastado + costo_p95_del_rol > tope` (Beforehand Cushioning). Pasivo: estaciona jobs que habrían cabido y añade una perilla.
* **Rationale & Recommendation**: Si hay pocos jobs, reescribe "aceptado" como "no se resuelve por falta de datos".

### Estacionar como única opción para diffs grandes - Severity: Nit
* **Reviewer Lens:** `egm-inventive-catalyst`
* **Affected Scope:** Cambio 1, Alternativas B y C
* **Discrepancy Description**: Se descartó repartir el diff por superficie o archivo entre revisores (Segmentation); cuesta más spawns y el aprobador sigue necesitando vista global.
* **Rationale & Recommendation**: Para diffs de 26 a 69 líneas estacionar es razonable; anótalo como "fuera de alcance", no como única opción.

### CUJ 5 mezcla dos mediciones - Severity: Nit
* **Reviewer Lens:** `egm-inventive-catalyst`
* **Affected Scope:** CUJ 5 y Cambio 6
* **Discrepancy Description**: Pide "denegaciones ≤ 1 por job" sobre una repetición de solo revisor y aprobador, donde no hay job completo. La métrica de proceso ya la cubren los 2 jobs completos.
* **Rationale & Recommendation**: Quita la cláusula del CUJ 5 o déjala como observación.

No false compromise detected (Blocker): el catalizador no halló ningún falso compromiso de severidad Blocker; solo consecuencias de redacción listadas arriba.


## Compromisos aceptados tras la re-auditoría (Etapa 5, límite de una repetición)

El autor pidió actualizar el diseño por segunda vez; el límite de una re-auditoría por etapa está alcanzado, así que no se repite la Etapa 5. Se aplicaron a `fabrica-uso-real-riesgo-bajo.md` los 4 Major (medición de detección desacoplada del núcleo; rutas fijas y semántica de `autonomous` declaradas, nombres por palabra completa y extensión de la comprobación `covered` en lugar de un `--check` nuevo; base única `job["base_ref"]` con el Cambio 4 como prerrequisito en modo `local`; lista de `.gitignore` derivada del manifiesto) y estos Nit: `--no-index` y rutas concretas, quitar la comprobación `per_job ≤ per_day`, quitar la segunda comprobación del tope en `approve`, citas corregidas, CUJ de medición separados.

Quedan como compromisos aceptados, sin cambio: el tope cuenta solo líneas; el tope de gasto sigue siendo blando; estacionar es la única acción para diffs grandes; el diseño conserva números de línea y detalle de implementación; las rutas `tests/` y `docs/` fijas en código (decisión del autor).
