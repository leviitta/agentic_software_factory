# 2 · feature · local

Pasada `local` del issue «validar el formato AAAA-MM de `dates` en `validate_dataframe`». Corrida el 2026-12-04 en `~/piloto/local-2`, rama `piloto/local-2` desde `piloto-base`.

- Issue / job: entrada de `factory/backlog.md` · `001-validar-el-formato-de`
- Tipo: feature
- Hash del merge: fusionado en `f827a3b` (rama `piloto/local-2`)
- Sha de la fábrica: `c71ecf7`
- Etapa y motivo de parada: `merged` · `parked_kind=approval`
- Riesgo asignado: low
- Rondas y spawns: 1 de 3 · 6
- USD medido / estimado: 0.644 / 0 (equivalente en API; no es consumo de la ventana de Pro)
- Tiempo de agentes: 88 s
- Gate (último intento): Compila 1, Tests 8
- Revisiones (último intento): code: PASS
- Diff contra `piloto-base` (`app/` y `tests/`): 2 files changed, 32 insertions(+)
- Tests de la rama tras el merge: 8 passed, 10 warnings in 0.65s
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

Validación de formato en `utils.py` y tests en `tests/test_utils.py`. El revisor de código dio PASS con un nit (un f-string sin placeholder).
