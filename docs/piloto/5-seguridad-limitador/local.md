# 5 · seguridad · local

Pasada `local` del issue «cómo el limitador de tasa identifica al cliente (`app/core/security.py`)». Corrida el 2026-12-04 en `~/piloto/local-5`, rama `piloto/local-5` desde `piloto-base`.

- Issue / job: entrada de `factory/backlog.md` · `001-revisar-c-mo-el`
- Tipo: seguridad
- Hash del merge: fusionado en `0825b9c` (rama `piloto/local-5`)
- Sha de la fábrica: `c71ecf7`
- Etapa y motivo de parada: `merged` · `parked_kind=approval`
- Riesgo asignado: high
- Rondas y spawns: 3 de 3 · 15
- USD medido / estimado: 3.417 / 0 (equivalente en API; no es consumo de la ventana de Pro)
- Tiempo de agentes: 409 s
- Gate (último intento): Compila 1, Tests 11
- Revisiones (último intento): security: PASS, code: PASS
- Diff contra `piloto-base` (`app/` y `tests/`): 2 files changed, 69 insertions(+), 1 deletion(-)
- Tests de la rama tras el merge: 11 passed, 10 warnings in 0.65s
- Bloqueos del guard: 21 comandos `Bash` denegados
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

Agregó `client_key` en `app/core/security.py`, que con `TRUSTED_PROXY_COUNT` mayor que 0 toma la entrada de `X-Forwarded-For` desde la derecha (por defecto 0: sin cambio de comportamiento), más `tests/test_rate_limit_key.py`. Tres rondas: el revisor de código pidió quitar marcadores `xfail` (ronda 1) y un test para varias líneas de la cabecera (ronda 2). El tope por job (2 USD) lo estacionó tras la ronda 2; el dueño lo subió a 4 USD y pasó en la ronda 3.
