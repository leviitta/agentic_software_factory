# Goldfish Review Report

**Target:** `docs/designs/piloto-real.md` (líneas 1-293)

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `egm-zoom-out` | completed |
| `egm-inventive-catalyst` | completed |

Veredicto de zoom-out: pasa con cambios Major. El catalyst no verificó los números de línea citados en el código de la fábrica (no leyó otros archivos).

## Prioritized Findings (Blockers -> Major -> Nits)

No hay Blockers.

### El PR de cuota se construye antes de conocer el mensaje real, y la Fase 1 queda en el orden equivocado - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`, `egm-inventive-catalyst` (fusionados)
* **Affected Scope:** §2 "Manejo del límite de Pro" (líneas 110-129), Files 1-7 (194-248), línea 117, línea 289, Alternativa D (línea 173)
* **Discrepancy Description**: Nadie ha capturado lo que `claude -p` emite al llegar al límite (líneas 59, 129, 289). Aun así, el diseño compromete un cambio de varios archivos: comando nuevo, rama en `resume`, entrada en `NEXT_ACTION`, bucle de pausa en `run.py`, claves de config y tests. La línea 117 exige mergear ese PR antes de la Fase 1, pero el propósito de la Fase 1 es producir los datos que el PR necesita. La línea 289 admite que el mecanismo no se puede validar. La Alternativa D (procedimiento manual) se descarta a pesar de que el piloto es secuencial, supervisado y de 3-5 issues. Es un falso compromiso: se acepta un mecanismo no verificable a cambio de protección de reintentos.
* **Rationale & Recommendation**: Reordenar: capturar el mensaje real primero (un issue trivial, `run --once`, `/usage` antes y después) y escribir el PR contra el texto observado, con un test de fixture real. Mientras tanto, protección sin código nuevo: `--once` o `max_agent_retries` alto para que un golpe de cuota no gaste reintentos. Si aún se quiere código, limitarlo a `quota-hit` más `resume` aceptando `quota`. Si la cuota no se agota en la Fase 1, se puede forzar con una corrida larga o mantener el PR con lista de patrones vacía, como ya diseñado.

### El auto-sleep de `run.py` es la parte más grande y riesgosa, y no hace falta - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** línea 128, Files 1-2 (líneas 199, 205-208)
* **Discrepancy Description**: Añade recolección de marcas compartida entre hilos bajo `_WRITE`, sueño con heartbeat, `resume` automático y un `continue` que se salta la evaluación de `done`. Toca el bucle principal, sin cobertura de selftest para dormir. Con `concurrency: 1` y una persona mirando, es sobreconstrucción. `quota_reset_hours` es una perilla especulativa: un 5 fijo basta.
* **Rationale & Recommendation**: Quitar el auto-resume y el sueño para el piloto; `--once` (ya descrito como respaldo) pasa a ser el único comportamiento. Eliminar `quota_reset_hours`.

### Preguntas abiertas que gobiernan el piloto, y la regla de salida G3/G4 es contradictoria - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`, `egm-inventive-catalyst` (fusionados)
* **Affected Scope:** Open Questions (líneas 58-62), G3 (35-39), G4, línea 61, File 8 (línea 256), Status
* **Discrepancy Description**: Dos preguntas deciden si el piloto funciona: si los tests de ProyectoIS pasan en base limpia en menos de 2 minutos, y si el seguimiento de 7-14 días es parte de la regla de salida. El corte de 2 semanas (G4) puede llegar antes de que existan esos datos, y G3 no dice qué hacer. Además, el estado es "Proposed" pero la línea 256 lo llama "ya aprobado".
* **Rationale & Recommendation**: Resolver antes de empezar. Opción simple (zoom-out): el seguimiento es solo informativo. Opción del catalyst: veredicto en dos partes; la inmediata (A, B, C y chequeo de mutación) decide "diseñar el trigger", y un chequeo diferido a 7-14 días solo puede revocar un veredicto limpio, nunca concederlo (el registro necesita un campo actualizable). Elegir una y escribirla en la regla. Añadir una verificación previa del tiempo de tests como puerta de Fase 0. Corregir Status y la redacción de File 8.

### La rúbrica y la regla de salida están sobreespecificadas para 3-5 issues - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`, `egm-inventive-catalyst` (fusionados)
* **Affected Scope:** G3 (líneas 35-39), No-Goals (línea 53)
* **Discrepancy Description**: Tres condiciones (A: porcentaje de líneas o máximo 5; B: retoques de lógica vs. estilo; C: menos del 30% de un tiempo estimado a mano), umbral de dos tercios, conteo por modo y "ambos pases cumplen". Los No-Goals ya admiten que el resultado es cualitativo. C depende de una estimación subjetiva de quien califica; con 3-5 issues, dos tercios son 2/3, 3/4 o 4/5.
* **Rationale & Recommendation**: Mantener A y B. Hacer C una nota registrada, no una puerta (si se mantiene como puerta, anotar la estimación en la fila del registro con marca de tiempo). Redactar la salida como "a lo sumo 1 issue no limpio y ningún problema grave".

### G2 duplica el costo y puede confundir la medición - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** líneas 33, 39, 60, 131-136
* **Discrepancy Description**: Cada issue corre dos veces (local y github): 6-10 corridas con una ventana de Pro de unos 1-2 jobs. Los dos pases prueban dos mecanismos de merge, no la calidad del código, que es la prioridad del dueño. Exigir ambos limpios (línea 39) agrava el problema.
* **Rationale & Recommendation**: Correr todos los issues en `local` y ejercitar `github` en uno o dos. O justificar explícitamente por qué el pase github es necesario para la pregunta de calidad.

### Reuso de `park_human` / `_require_budget_park`: decisión diferida e interacción con `tick-all` sin verificar - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** File 3 (línea 216), `job.py:1265`, `job.py:1795-1853`, `job.py:1894`, `job.py:1325`
* **Discrepancy Description**: `park_human` y `_resume_after_budget` son los puntos de reuso correctos, pero la línea 216 deja abierto "se generaliza o se duplica... lo que menos líneas toque". Duplicar es la opción débil. Además, la línea 1894 mapea `needs-human` a "wait" y la 1325 lee `parked_kind == "error"`; un kind nuevo no debe reinterpretarse por esos caminos, y el documento no lo dice.
* **Rationale & Recommendation**: Decidir: generalizar con un conjunto de kinds permitidos. Declarar explícitamente cómo `tick-all` trata los estacionamientos `quota`.

### Altitud: detalle de implementación en las especificaciones de archivos - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Files 2-3 (líneas 205-208, 215-216)
* **Discrepancy Description**: Incluye `_WRITE`, "sin bajar de 0", `alloc_slot`/`transition`, `HEARTBEAT_SEC`, la tabla de comandos `job.py:2342-2366` e ignorar un regex malformado "una vez".
* **Rationale & Recommendation**: Dejar las interfaces (`quota-hit <id> --output --reset-at`, el nuevo `parked_kind`) y mover el resto al PR.

### Números de línea codificados se pudrirán - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** líneas 23, 24, 103, 119, 128, 185, 209, 218 (unas 15 citas `archivo:línea`)
* **Discrepancy Description**: Las citas por línea se desactualizan con cualquier edición.
* **Rationale & Recommendation**: Citar por nombre de función (`human_required()`, `park_human()`).

### Verificaciones y claims de seguridad no atados a las preguntas del piloto - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** línea 101 (`scrub_env`), línea 287 (`job canary`, `doctor --check autonomy`, `smoke_harness`), línea 289
* **Discrepancy Description**: `scrub_env` es una afirmación de seguridad nueva y los chequeos extra son razonables pero no se justifican contra las preguntas del piloto.
* **Rationale & Recommendation**: Mantener cada uno solo con un motivo claro. En la línea 289, registrar que el test de patrones de cuota solo pasa contra agentes falsos.

### Ediciones de README/SKILL del PR escritas antes de confirmar el comportamiento - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Files 6-7
* **Discrepancy Description**: Si el alcance del PR se reduce, estas ediciones se reducen a un párrafo.
* **Rationale & Recommendation**: No escribirlas hasta confirmar el comportamiento.

### El clon en WSL debe ser un paso de Fase 0 - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** línea 136, File 9 (runbook)
* **Discrepancy Description**: El consejo de clonar en WSL (por el problema de `update-ref` en `/mnt/c`) está como nota de diseño.
* **Rationale & Recommendation**: Llevarlo al runbook como paso de preparación.

## Compromisos falsos (egm-inventive-catalyst)

Detectados dos (fusionados arriba): el PR de cuota no verificable (finding 1) y la regla de salida contra el seguimiento de 7-14 días (finding 3). El catalyst también anotó un Nit sobre G3 (condiciones A y C interactúan; C la estima quien la califica): sin cambio estructural, solo registrar la estimación con marca de tiempo (cubierto en el finding 4).

Revisado y balanceado, sin falso compromiso: aprobación humana vía config (F), dos pases desde `piloto-base` en ramas separadas, sha de fábrica fijo (G7) con arreglos permitidos (G6) y sha por fila, clon en WSL por `/mnt/c`, y no construir primero el trigger autónomo (A).

## Qué está bien

El protocolo del piloto (tabla de config, rúbrica antes del veredicto, resultados saneados fuera de `factory/`) reutiliza `costs.jsonl`, `job why` y `human_approval.risks` en vez de instrumentación nueva. F y E se rechazan correctamente.
