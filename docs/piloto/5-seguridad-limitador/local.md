# 5 · seguridad · local

Pasada `local` del issue «cómo el limitador de tasa identifica al cliente (`app/core/security.py`)». Corrida el 2026-12-04 en `~/piloto/local-5`, rama `piloto/local-5` desde `piloto-base`.

- Issue / job: entrada de `factory/backlog.md` · `001-revisar-c-mo-el`
- Tipo: seguridad
- Hash del merge: fusionado en `0825b9c` (rama `piloto/local-5`)
- Sha de la fábrica: `c71ecf7`
- Etapa y motivo de parada: llegó a `merged`. Antes se detuvo en `needs-human` · `parked_kind=approval` (aprobación humana en todo merge)
- Riesgo asignado: high
- Rondas y spawns: 3 de 3 · 15
- USD medido / estimado: 3.417 / 0 (equivalente en API; no es consumo de la ventana de Pro)
- Tiempo de agentes: 409 s
- Gate (último intento): Compila 1, Tests 11
- Revisiones (último intento): security: PASS, code: PASS
- Diff contra `piloto-base` (`app/` y `tests/`): 2 files changed, 69 insertions(+), 1 deletion(-)
- Tests de la rama tras el merge: 11 passed, 10 warnings in 0.44s; `checks.sh --full`: ALL GREEN
- Rúbrica (puntuada por el asistente el 2026-12-04, **después de leer a los revisores**: no es ciega y no sustituye la del dueño):
  - A (líneas retocadas): 0 retocadas; el defecto pendiente son ~3 de 69 líneas (4 %) → cumple
  - B (comportamiento): **1 de lógica** (`TRUSTED_PROXY_COUNT` vacío o inválido rompe todas las peticiones), 0 estilo → **no cumple**
  - C (tiempo): estimado a mano 60 min · corrección ~5 min (8 %) → cumple
- Veredicto: no limpio
- Mutación manual: 4 de 4 mutaciones detectadas sobre el código del cambio (toma la entrada falsificable de la izquierda; solo la primera línea de X-Forwarded-For; confía en el proxy por defecto; n=0 también lee X-Forwarded-For).
- Revert: no
- Tiempo humano total: no medido (el dueño aprobó sin editar)
- Seguimiento 7–14 días: pendiente (merge del 2026-12-04)
- Bloqueos del guard: 21 comandos `Bash` denegados

## Lo observado

Agregó `client_key` en `app/core/security.py`, que con `TRUSTED_PROXY_COUNT` mayor que 0 toma la entrada de `X-Forwarded-For` desde la derecha (por defecto 0: sin cambio de comportamiento), más `tests/test_rate_limit_key.py`. Tres rondas: el revisor de código pidió quitar marcadores `xfail` (ronda 1) y un test para varias líneas de la cabecera (ronda 2). El tope por job (2 USD) lo estacionó tras la ronda 2; el dueño lo subió a 4 USD y pasó en la ronda 3. **Defecto que ninguna de las tres rondas de revisión detectó (verificado a mano):** si `TRUSTED_PROXY_COUNT` está vacío o no es un entero, `client_key` lanza `ValueError` y toda petición con límite de tasa falla. Un arreglo de ~3 líneas.
