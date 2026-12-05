# 1 · bug · github

Pasada `github` del issue «`preprocess` devolvía 120 meses de ceros sin filas de OPERACION de KIT/FALLA». Corrida el 2026-12-04 en `~/piloto/github-1`, rama `piloto/github-1` desde `piloto-base`.

- Issue / job: issue #2 de GitHub · `001-corregir-preprocess-no-debe`
- Tipo: bug
- Hash del merge: fusionado en `b798a89` (rama `piloto/github-1`)
- Sha de la fábrica: `c71ecf7`
- Etapa y motivo de parada: `merged` · `parked_kind=approval`
- Riesgo asignado: low
- Rondas y spawns: 1 de 3 · 6
- USD medido / estimado: 0.690 / 0 (equivalente en API; no es consumo de la ventana de Pro)
- Tiempo de agentes: 100 s
- Gate (último intento): Compila 1, Tests 8
- Revisiones (último intento): code: PASS
- Diff contra `piloto-base` (`app/` y `tests/`): 2 files changed, 35 insertions(+)
- Tests de la rama tras el merge: 8 passed, 10 warnings in 1.72s
- Bloqueos del guard: 4 comandos `Bash` denegados
- Rúbrica (la puntúa el dueño antes de leer a los revisores): **pendiente**
  - A (líneas retocadas): pendiente
  - B (comportamiento): pendiente
  - C (tiempo): pendiente
- Veredicto: pendiente
- Mutación manual: no hecha
- Revert: no
- Tiempo humano total: pendiente
- Seguimiento 7–14 días: pendiente (merge del 2026-12-04)

## Lo observado

Cambio en `preprocess.py` y sus tests. El diff no se revisó línea a línea para este registro.
