# Goldfish Review Report: Intermediate Zoom Out (Stage 8)

**Target:** `docs/designs/factory-trustworthy.md` (documento completo, 739 líneas)

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `egm-zoom-out` | completed |

## Veredicto global

El documento no ha cambiado desde la Etapa 5: las líneas citadas por Z1 (22, 504-508, 584-595) y Z2 (279, 287-291, 390) coinciden con el texto actual. Los hallazgos de Etapa 6 son casi todos de claridad y no mueven el alcance. Los de Etapa 7 sí lo mueven en dos direcciones: piden más mecanismo para blindar piezas que ya estaban sobredimensionadas, y añaden piezas que el propio documento ya difirió. Aplicarlos todos literalmente haría crecer el diseño más allá de los cuatro dolores del Problem (fusionar roto, gastar sin límite, escribir donde no debe, atascarse, más el párrafo de `init`).

Contexto: `concepts_brief.md` registra decisiones del dueño (tres topes de gasto, líneas 77 y 48; aprobación fijada al sha, línea 81; modo local ff-only, línea 82; `init` universal, línea 76; banco mínimo, líneas 54 y 33-34). Recortar G3-día/semana, `patch_id` o G9 sin consultar al dueño contradiría el brief. El diseño no cita esa autoridad. G7 y G9 no responden a ninguno de los cuatro dolores.

## Veredicto sobre los Blockers de Etapa 5

| Hallazgo | Veredicto |
| --- | --- |
| Z1, nueve piezas y diez PRs | **Cambia (baja a Major).** Sigue el texto "El documento cubre las nueve piezas en un solo diseño." y el riesgo "G7 y G8 se diseñen antes de tener los datos del PR 0", pero la amplitud viene de decisiones del dueño y G7/G8 ya van al final (PR 9, PR 8). Falta enlazar esa autoridad. |
| Z2, lista de permitidos de Bash con parser propio | **Sigue en pie (se acota).** El brief exige "Bash deny-by-default" (línea 52); basta denegación por defecto con argv exacto. La regla 3 con `"*"` final en `["git","add","*"]` y `["git","commit","-m","*"]` reabre los hooks de git. La alternativa I sigue "sin verificar". |

## Prioritized Findings

### Z2 persiste: sección 5 sobredimensionada - Severity: Blocker
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Sección 5 (líneas 279, 287-291, 390)
* **Discrepancy Description**: Gramática con `shlex`, cuatro reglas, `realpath` y lista de opciones de git, bajo un modelo de amenaza que dice "No es un sandbox". El `"*"` final en `add` y `commit` es la causa raíz de M4.
* **Rationale & Recommendation**: Reducir a denegación por defecto con argv exacto, sin `"*"` en `add` ni `commit`. Ampliar solo si el PR 0 o casos adversariales lo exigen. Esto además resuelve M4 sin parches por opción.

### Z1 reclasificado: alcance sin autoridad enlazada - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Overview, líneas 22, 504-508, 584-595
* **Discrepancy Description**: Un lector no distingue "decidido por el dueño" de "añadido por el diseño". G7 y G9 no responden a un dolor del Problem.
* **Rationale & Recommendation**: Citar en el Overview la fuente de cada pieza; marcar G7 y G9 como "no responden a un dolor del Problem; entregadas por decisión del dueño"; condicionar PR 7 a 9 a los datos del PR 0. No dividir el documento salvo petición del dueño.

### E6-2, dependencias circulares entre PR 1, 2, 4 y 5 - Severity: Major (dentro de alcance)
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Plan de PRs
* **Discrepancy Description**: PR 1 y 2 ya dicen "el guard solo protege cuando PR 1 y PR 2 están dentro".
* **Rationale & Recommendation**: Aplicar: reordenar, fusionar en un hito o declarar el estado efectivo por PR.

### B1, canario con falso pasa - Severity: Major (dentro de alcance, Problem 1)
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Canario
* **Discrepancy Description**: Un worktree sin dependencias falla por razones ajenas a los tests y el resultado queda guardado por hash.
* **Rationale & Recommendation**: Aplicar solo una corrida de control (base sin romper debe salir 0). No aplicar C1 (modo `FACTORY_CANARY` en `fstep`): suma mecanismo contra Z6. Decidir primero si el canario sobrevive a Z6.

### M1, identidad del guard falla abierta - Severity: Major (dentro de alcance, Problem 3)
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Overview, garantía 3
* **Discrepancy Description**: La garantía 3 depende del PR 0.
* **Rationale & Recommendation**: Declararla condicional al PR 0. No añadir autochequeo con spawn de prueba.

### M5, "atascado" frente a reintentos y ticks largos - Severity: Major (dentro de alcance, Problem 4)
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Detección de atasco
* **Discrepancy Description**: El umbral no considera reintentos ni ticks largos.
* **Rationale & Recommendation**: Medir desde el último spawn o inicio de gate y exigir `run_max_idle_sec` mayor que la suma de timeouts.

### M2, `patch-id` ignora espacios - Severity: Major (empuja deriva)
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Aprobación fijada al sha
* **Discrepancy Description**: El requisito nace del brief, pero la solución añade maquinaria sobre `patch_id`.
* **Rationale & Recommendation**: Aplicar el mínimo de Z5 (no sobrescribir `gate.sha`, re-estacionar si `HEAD` difiere) o declarar la brecha. Sin hashing nuevo.

### Hallazgos de Etapa 7 que añadirían alcance - Severity: Major (no aplicar)
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** M3, M4 (tal cual), M6, M8, C1, C2, C3, C5
* **Discrepancy Description**:
  * M3 (estimar por segundos y modelo): complejidad sobre cifras no medidas (Z4).
  * M6 (reconciliación de doble libro): hace crecer un libro que Z3 recomienda quitar.
  * M8 (confirmación interactiva en `init`): producto nuevo.
  * C2 (lease de gate fuera de `factory_lock`) y C3 (reservas por oleada): ya están en Future Improvements.
  * C5 (scrub de `GH_TOKEN`, `core.hooksPath`, `pushurl`): amplía la garantía 3 a los cinco harnesses, contra un Non-Goal.
* **Rationale & Recommendation**: No aplicar. Alternativas mínimas: M3, renombrar a "estimación fija configurable" y volver condicional la garantía 2; M6, un solo libro derivado del otro si lo exigen los topes día/semana; M8, solo WARN en `doctor` y `autonomous` deshabilitado hasta confirmar; C5, solo retirar credenciales de push del entorno del hijo como opción documentada.

### E6-5, glosario de funciones internas - Severity: Nit (riesgo de altitud)
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Glosario
* **Discrepancy Description**: Definir catorce símbolos del código añade peso y se desactualiza.
* **Rationale & Recommendation**: No aplicar; referir al archivo. Añadir solo `SCRIPT_OWNED` y `fail_round` si el texto los explica de pasada.

### Nits de Etapa 6, 7 y otros - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** E6-1, E6-3, E6-4, E6-6 a E6-11, M7, S1-S4, T1-T8, C4, C6, C7, C8
* **Discrepancy Description**: Mayormente claridad y redacción.
* **Rationale & Recommendation**:
  * Aplicar: E6-1 (una línea de Glosario); E6-3 y S1/T8 (lista cerrada de `parked_kind`, eliminando `humano`, `slot` y `presupuesto`); E6-4 (tabla de una línea por pieza); conteo de preguntas abiertas, `usd` nulo y enlace roto en línea 4; S3/S4 (JSON de config, lista de capa 0); T1 a T5 (acotar garantías absolutas); M7 solo quitando "Rejected by author:".
  * No aplicar: desglose de los 24 casos (que viva en `guard_cases.json`); C6, C7, C8 (riesgo aceptado, contradice Z4, ya diferido). Quitar números de línea del Plan Detallado (Z8).
  * C4 (`run.lock`): diferido en Future Improvements; si se adopta, lock exclusivo con el helper existente.

## Resumen para consolidar

1. **Aplicar:** E6-1, E6-2, E6-3, E6-4, E6-6, E6-8; B1 (solo corrida de control); M1 (declarar condición del PR 0); M5; S1-S4; T1-T8.
2. **No aplicar:** E6-5, M3, M4 (parches), M6, M8, C1, C2, C3, C5, C6, C7, C8.
3. **Parcial:** M2 (mínimo de Z5), C4.
4. **Alcance:** enlazar en el Overview las decisiones del brief; marcar G7 y G9 como sin dolor asociado; reducir sección 5 a argv exacto.

Limitación: el revisor leyó solo la parte necesaria del baseline (`job.py`, `guard.py` por búsqueda, `concepts_brief.md`); no abrió `run.py`, `config.json`, `detect.py` ni `cli.py`.
