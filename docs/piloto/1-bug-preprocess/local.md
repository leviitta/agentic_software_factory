# 1 · bug · local

Pasada `local` del issue «`preprocess` devolvía 120 meses de ceros sin filas de OPERACION de KIT/FALLA». Corrida el 2026-12-04 en `~/piloto/local-1`, rama `piloto/local-1` desde `piloto-base`.

- Issue / job: entrada de `factory/backlog.md` · `001-corregir-preprocess-no-debe`
- Tipo: bug
- Hash del merge: fusionado en `160ae95` (rama `piloto/local-1`)
- Sha de la fábrica: `c71ecf7`
- Etapa y motivo de parada: llegó a `merged`. Antes se detuvo en `needs-human` · `parked_kind=approval` (aprobación humana en todo merge)
- Riesgo asignado: low
- Rondas y spawns: 1 de 3 · 6
- USD medido / estimado: 0.792 / 0 (equivalente en API; no es consumo de la ventana de Pro)
- Tiempo de agentes: 95 s
- Gate (último intento): Compila 1, Tests 7
- Revisiones (último intento): code: PASS
- Diff contra `piloto-base` (`app/` y `tests/`): 2 files changed, 30 insertions(+)
- Tests de la rama tras el merge: 7 passed, 10 warnings in 0.47s; `checks.sh --full`: ALL GREEN
- Rúbrica (puntuada por el asistente el 2026-12-04, **después de leer a los revisores**: no es ciega y no sustituye la del dueño):
  - A (líneas retocadas): 0 de 30 líneas retocadas (aprobado sin edición) → cumple
  - B (comportamiento): 0 lógica, 0 estilo → cumple
  - C (tiempo): estimado a mano 15 min · corrección 0 min → cumple
- Veredicto: limpio
- Mutación manual: 2 de 2 mutaciones detectadas sobre el código del cambio (sin guarda de KIT vacío; sin guarda de FALLA vacío).
- Revert: no
- Tiempo humano total: no medido (el dueño aprobó sin editar)
- Seguimiento 7–14 días: pendiente (merge del 2026-12-04)
- Bloqueos del guard: 3 comandos `Bash` denegados

## Lo observado

Lanza `ValueError` con los mensajes de la spec si KIT o FALLA quedan vacíos tras filtrar; 3 tests nuevos. La guarda va antes de `_sumar_por_dates`. No tocó `dashboard.py`.
