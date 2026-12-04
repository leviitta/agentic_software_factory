# Goldfish Review Report (Zoom Out intermedio, Etapa 8, re-auditoría)

**Target:** `docs/designs/piloto-real.md` (líneas 1-357)

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `egm-zoom-out` | completed |

Veredicto: pasa con Nits. No hay Blockers ni Majors. Las correcciones del autor se verificaron:

- La sección 2 (líneas 147-148) y File 3 (línea 272) coinciden. Al llegar `quota_hits` a `quota_max_hits`, el job se estaciona con `kind="blocked"` y `tick-all` no lo reanuda.
- `kind="blocked"` ya existe en el código. `park_human` lo usa por defecto (`factory/bin/job.py:1265`) y existe `NEXT_ACTION["blocked"]` (`job.py:1912`). No añade un concepto nuevo.
- El conteo de claves es coherente en tres en las líneas 136, 257, 284 y 306: `quota_patterns`, `quota_reset_hours`, `quota_max_hits`.
- File 5 prueba el caso de bloqueo en el tope. Risks y las Alternativas D-G son coherentes con lo anterior.

El revisor no auditó el resto del código de la fábrica. Su búsqueda se limitó a `blocked` y al conteo de tareas doradas.

## Prioritized Findings (Blockers -> Major -> Nits)

### Conteo de tareas doradas posiblemente erróneo - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** línea 12 (Overview) y línea 19 (Problema)
* **Discrepancy Description**: El texto dice "5/5 en 4 tareas doradas". `docs/resultados-de-ejecucion/README.md:10` reporta 5/5 en las tareas 01-05, que son cinco. El revisor no pudo confirmar el número desde los archivos del banco de pruebas.
* **Rationale & Recommendation**: Verificar y decir "5 tareas doradas" o "5/5 tareas" según corresponda.

### Semántica de `quota_hits` sin precisar - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** líneas 147 y 272
* **Discrepancy Description**: El contador nunca se reinicia. Un job legítimo que cruce tres ventanas de Pro terminaría `blocked`, no solo uno con un regex de falso positivo. El texto sugiere que el tope solo protege contra bucles.
* **Rationale & Recommendation**: Declarar en una línea que `quota_hits` cuenta durante toda la vida del job, o reiniciarlo cuando un spawn tenga éxito. Elegir una. No añadir más mecanismo.

### El rechazo de la Alternativa G está repetido tres veces - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** líneas 137, 140 y 240-244
* **Discrepancy Description**: El argumento "el PR no lleva patrones y no depende de la muestra" aparece tres veces. Ya se señaló en la corrida anterior y sigue igual.
* **Rationale & Recommendation**: Conservar una copia y que las otras apunten a ella.

### Risks, glosario y Fase 0 siguen sobrecargados - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** líneas 187-200 (Risks), 68-87 (glosario), 171 (Fase 0)
* **Discrepancy Description**: Son los mismos Nits de la corrida anterior. Unas 7 de las 10 filas de Risks repiten texto de otras secciones. El glosario nombra funciones internas (`alloc_slot`, `factory_lock`, `Refused`) que un lector nuevo no necesita. La Fase 0 junta unos 8 pasos en una viñeta. Su punto (c), que `job doctor` lee backlog e issues, no se pudo confirmar.
* **Rationale & Recommendation**: Recorte opcional. Para (c), verificar la afirmación o marcarla como no verificada.

### Detalle de implementación residual en Files 2-3 - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Files 2-3
* **Discrepancy Description**: Quedan "sin bajar de 0", la referencia a la tabla de comandos `job.py:2342-2366`, "regex ignorado una vez" y la extracción `_resume_parked`. Están un poco por debajo de la altitud de diseño. Son aceptables porque File 3 es la especificación del PR.
* **Rationale & Recommendation**: Mover a la descripción del PR solo si hace falta acortar el documento.

## Accepted by author

Decisiones que el autor mantuvo con motivo registrado. Se listan una vez, sin severidad:

- Dos pases por issue (G2).
- La regla de dos copias por issue. Una nota de consistencia interna: la línea 173 exige texto idéntico, pero ningún paso lo verifica. Bastaría una línea "copiar desde una sola fuente" en `docs/piloto/README.md` (File 9).
- El tope `quota_hits` y el auto-resume.
- El criterio C de la rúbrica.
