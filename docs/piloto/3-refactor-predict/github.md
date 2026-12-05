# 3 · refactor · github

Pasada `github` del issue «extraer el tramo repetido de `predict.py` sin cambiar el comportamiento». Corrida el 2026-12-04 en `~/piloto/github-3`, rama `piloto/github-3` desde `piloto-base`.

- Issue / job: issue #4 de GitHub · `001-refactorizar-app-services-predict`
- Tipo: refactor
- Hash del merge: fusionado en `b58ce20` (rama `piloto/github-3`)
- Sha de la fábrica: `c71ecf7`
- Etapa y motivo de parada: `merged` · `parked_kind=approval`
- Riesgo asignado: low
- Rondas y spawns: 1 de 3 · 6
- USD medido / estimado: 0.753 / 0 (equivalente en API; no es consumo de la ventana de Pro)
- Tiempo de agentes: 114 s
- Gate (último intento): Compila 1, Tests 6
- Revisiones (último intento): code: PASS
- Diff contra `piloto-base` (`app/` y `tests/`): 2 files changed, 65 insertions(+), 10 deletions(-)
- Tests de la rama tras el merge: 6 passed, 10 warnings in 1.46s
- Bloqueos del guard: 5 comandos `Bash` denegados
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

**Sí hubo refactor:** extrajo `_build_output(data, values, n_future_steps)` en `predict.py`, que ambas funciones llaman dentro de su `try`, con firmas y mensajes sin cambios (+65 −10 entre código y tests).
