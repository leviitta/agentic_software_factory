# 2 · feature · local

Pasada `local` del issue «validar el formato AAAA-MM de `dates` en `validate_dataframe`». Corrida el 2026-12-04 en `~/piloto/local-2`, rama `piloto/local-2` desde `piloto-base`.

- Issue / job: entrada de `factory/backlog.md` · `001-validar-el-formato-de`
- Tipo: feature
- Hash del merge: fusionado en `f827a3b` (rama `piloto/local-2`)
- Sha de la fábrica: `c71ecf7`
- Etapa y motivo de parada: llegó a `merged`. Antes se detuvo en `needs-human` · `parked_kind=approval` (aprobación humana en todo merge)
- Riesgo asignado: low
- Rondas y spawns: 1 de 3 · 6
- USD medido / estimado: 0.644 / 0 (equivalente en API; no es consumo de la ventana de Pro)
- Tiempo de agentes: 88 s
- Gate (último intento): Compila 1, Tests 8
- Revisiones (último intento): code: PASS
- Diff contra `piloto-base` (`app/` y `tests/`): 2 files changed, 32 insertions(+)
- Tests de la rama tras el merge: 8 passed, 10 warnings in 0.44s; `checks.sh --full`: ALL GREEN
- Rúbrica (puntuada por el asistente el 2026-12-04, **después de leer a los revisores**: no es ciega y no sustituye la del dueño):
  - A (líneas retocadas): 0 de 32 líneas retocadas → cumple
  - B (comportamiento): 0 lógica, 1 estilo (f-string sin placeholder, nit del revisor) → cumple
  - C (tiempo): estimado a mano 20 min · corrección 0 min → cumple
- Veredicto: limpio
- Mutación manual: 4 de 4 mutaciones detectadas sobre el código del cambio (sin validar el formato; acepta cualquier texto; acepta el mes 13 a 19; el mensaje no muestra el valor inválido).
- Revert: no
- Tiempo humano total: no medido (el dueño aprobó sin editar)
- Seguimiento 7–14 días: pendiente (merge del 2026-12-04)
- Bloqueos del guard: 4 comandos `Bash` denegados

## Lo observado

Validación de formato en `utils.py` y tests en `tests/test_utils.py`. El revisor de código dio PASS con un nit (un f-string sin placeholder).
