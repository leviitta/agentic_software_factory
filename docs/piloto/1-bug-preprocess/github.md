# 1 · bug · github

Pasada `github` del issue «`preprocess` devolvía 120 meses de ceros sin filas de OPERACION de KIT/FALLA». Corrida el 2026-12-04 en `~/piloto/github-1`, rama `piloto/github-1` desde `piloto-base`.

- Issue / job: issue #2 de GitHub · `001-corregir-preprocess-no-debe`
- Tipo: bug
- Hash del merge: fusionado en `b798a89` (rama `piloto/github-1`)
- Sha de la fábrica: `c71ecf7`
- Etapa y motivo de parada: llegó a `merged`. Antes se detuvo en `needs-human` · `parked_kind=approval` (aprobación humana en todo merge)
- Riesgo asignado: low
- Rondas y spawns: 1 de 3 · 6
- USD medido / estimado: 0.690 / 0 (equivalente en API; no es consumo de la ventana de Pro)
- Tiempo de agentes: 100 s
- Gate (último intento): Compila 1, Tests 8
- Revisiones (último intento): code: PASS
- Diff contra `piloto-base` (`app/` y `tests/`): 2 files changed, 35 insertions(+)
- Tests de la rama tras el merge: 8 passed, 10 warnings in 0.44s; `checks.sh --full`: ALL GREEN
- Rúbrica (puntuada por el asistente el 2026-12-04, **después de leer a los revisores**: no es ciega y no sustituye la del dueño):
  - A (líneas retocadas): 0 de 35 líneas retocadas → cumple
  - B (comportamiento): 0 lógica, 0 estilo → cumple
  - C (tiempo): estimado a mano 15 min · corrección 0 min → cumple
- Veredicto: limpio
- Mutación manual: 2 de 2 mutaciones detectadas sobre el código del cambio (sin guarda de KIT vacío; sin guarda de FALLA vacío).
- Revert: no
- Tiempo humano total: no medido (el dueño aprobó sin editar)
- Seguimiento 7–14 días: pendiente (merge del 2026-12-04)
- Bloqueos del guard: 4 comandos `Bash` denegados

## Lo observado

Cambio en `preprocess.py` y sus tests. El diff no se revisó línea a línea para este registro.
