# calibración · local

Fila de la Fase 1. No cuenta en la regla de salida. Corrida el 2026-12-04 con `factory/bin/run --once` repetido, en `~/piloto/ProyectoIS`, rama `piloto/calibracion` (desde `piloto-base`).

- Issue / job: entrada de `factory/backlog.md` (sin issue de GitHub) · `001-agregar-tests-para-validate`
- Tipo: calibración (solo tests: `validate_dataframe` de `app/utils/utils.py` no tenía ninguno)
- Hash del merge: `3152b64` (fast-forward de `piloto/calibracion`, modo `local`; `main` de ProyectoIS no se tocó)
- Sha de la fábrica: `c71ecf7`
- Etapa y motivo de parada: llegó a `merged`. Antes se detuvo en `needs-human` · `parked_kind=approval` (política: `human_approval.risks` incluye `low`; superficie `tests`), la parada esperada con aprobación humana en todo merge; el dueño aprobó con `job approve` y un `run --once` hizo el merge.
- Rondas y spawns: 1 de 3 · 5 (intake, spec-writer, qa-test-implementer, reviewer-code, approver)
- USD medido / estimado: 0,625 / 0 (intake 0,084 · spec 0,156 · build 0,193 · review 0,124 · approve 0,068). Con Pro es un equivalente en API, no consumo de ventana.
- Tiempo de agentes: 74 s (9 + 17 + 22 + 14 + 13); 77 s de reloj de punta a punta, en 6 vueltas de `run --once`.
- Gate: `PASS`. Tras el merge, los 9 tests pasan en la rama (`pytest tests`, 0,7 s). Pasos: «Compila» (1) y «Tests» (9: los 4 de ProyectoIS más 5 nuevos). Holdout omitido (`commands.holdout` vacío).
- Diff: 1 archivo nuevo, `tests/test_utils.py`, 45 líneas, 5 tests (válido, columna faltante, columna extra, ambas, nulos en dos columnas). `app/` intacto.
- Rúbrica (la puntúa el dueño antes de leer a los revisores): **pendiente**.
  - A (líneas retocadas): pendiente
  - B (comportamiento): pendiente
  - C (tiempo): pendiente
- Veredicto: pendiente
- Mutación manual: 4 de 5 mutaciones detectadas sobre `app/utils/utils.py` (sin chequeo de nulos; sin columnas faltantes en el mensaje; sin columnas inesperadas en el mensaje; acepta cualquier conjunto de columnas). No detectada: quitar el chequeo de tipo `float`. Está fuera del alcance del issue, que no pedía tests de dtype.
- Revert: no
- Tiempo humano total: pendiente
- Seguimiento 7–14 días: pendiente (merge del 2026-12-04)

## Lo observado

- **El límite de Pro no apareció.** Cinco spawns de `sonnet` no lo alcanzaron, así que `safety.quota_patterns` sigue vacía y el mensaje real de `claude -p` sigue sin capturar. La detección del PR #31 no se pudo ejercitar con claude real.
- **El consumo de ventana de Pro no se midió.** No hay forma de leer `/usage` desde la fábrica: el dueño debe compararlo antes y después de la siguiente corrida.
- **El guard bloqueó comandos `Bash` con tuberías (`|`) o fuera de lista en tres spawns** (implementador, revisor y aprobador). El aprobador lo dijo en su decisión: no pudo confirmar el diff con git y se basó en `checks.md` y en el informe del revisor. Con un solo revisor (`code`) y riesgo bajo, la «segunda opinión» del aprobador no verificó el diff por su cuenta.
- La fábrica completó el flujo sin intervención: no hubo reintentos ni estacionamientos inesperados.
