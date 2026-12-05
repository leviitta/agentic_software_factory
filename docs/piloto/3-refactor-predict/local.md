# 3 · refactor · local

Pasada `local` del issue «extraer el tramo repetido de `predict.py` sin cambiar el comportamiento». Corrida el 2026-12-04 en `~/piloto/local-3`, rama `piloto/local-3` desde `piloto-base`.

- Issue / job: entrada de `factory/backlog.md` · `001-refactorizar-app-services-predict`
- Tipo: refactor
- Hash del merge: fusionado en `5e385d9` (rama `piloto/local-3`)
- Sha de la fábrica: `c71ecf7`
- Etapa y motivo de parada: llegó a `merged`. Antes se detuvo en `needs-human` · `parked_kind=approval` (aprobación humana en todo merge)
- Riesgo asignado: low
- Rondas y spawns: 1 de 3 · 6
- USD medido / estimado: 0.660 / 0 (equivalente en API; no es consumo de la ventana de Pro)
- Tiempo de agentes: 98 s
- Gate (último intento): Compila 1, Tests 8
- Revisiones (último intento): code: PASS
- Diff contra `piloto-base` (`app/` y `tests/`): 1 file changed, 61 insertions(+)
- Tests de la rama tras el merge: 8 passed, 10 warnings in 0.43s; `checks.sh --full`: ALL GREEN
- Rúbrica (puntuada por el asistente el 2026-12-04, **después de leer a los revisores**: no es ciega y no sustituye la del dueño):
  - A (líneas retocadas): 0 retocadas, pero falta el entregable: hacer el refactor serían ~10 líneas de 61 (16 %) → cumple
  - B (comportamiento): 0 lógica, 0 estilo → cumple
  - C (tiempo): estimado a mano 25 min · corregir = hacer el refactor, ~25 min (100 %) → **no cumple**
- Veredicto: no limpio (entrega parcial). Si el dueño acepta el argumento del agente (no quedaba duplicación que extraer), sería limpio.
- Mutación manual: 5 de 5 mutaciones detectadas sobre el código del cambio (sin recorte a 0; fechas futuras desplazadas; SARIMA muta el modelo original; mínimo de meses de SARIMA 12; fecha base de SARIMA = primer dato). El cambio de esta pasada es solo de tests: las mutaciones se aplicaron a `predict.py` para medir la cobertura que dejó.
- Revert: no
- Tiempo humano total: no medido (el dueño aprobó sin editar)
- Seguimiento 7–14 días: pendiente (merge del 2026-12-04)
- Bloqueos del guard: 5 comandos `Bash` denegados

## Lo observado

**No hubo refactor.** El agente concluyó que `_generate_future_dates` y `_format_predictions` ya existen y que no quedaba duplicación; la tarea T2 salió como no-op y solo se agregaron 4 tests de caracterización de SARIMA. El texto del issue exageraba la duplicación.
