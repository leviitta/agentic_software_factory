# 5 · seguridad · github

Pasada `github` del issue «cómo el limitador de tasa identifica al cliente (`app/core/security.py`)». Corrida el 2026-12-04 en `~/piloto/github-5`, rama `piloto/github-5` desde `piloto-base`.

- Issue / job: issue #6 de GitHub · `001-revisar-c-mo-el`
- Tipo: seguridad
- Hash del merge: PR #10 fusionado: la rama `piloto/github-5` quedó en `3ee0f00`
- Sha de la fábrica: `c71ecf7`
- Etapa y motivo de parada: llegó a `merged`. Antes se detuvo en `needs-human` · `parked_kind=approval` (aprobación humana en todo merge)
- Riesgo asignado: high
- Rondas y spawns: 1 de 3 · 6
- USD medido / estimado: 1.004 / 0 (equivalente en API; no es consumo de la ventana de Pro)
- Tiempo de agentes: 130 s
- Gate (último intento): Compila 1, Tests 6
- Revisiones (último intento): security: PASS, code: PASS
- Diff contra `piloto-base` (`app/` y `tests/`): 1 file changed, 26 insertions(+)
- Tests de la rama tras el merge: 6 passed, 10 warnings in 0.49s; `checks.sh --full`: ALL GREEN
- Rúbrica (puntuada por el asistente el 2026-12-04, **después de leer a los revisores**: no es ciega y no sustituye la del dueño):
  - A (líneas retocadas): 0 de 26 líneas retocadas → cumple
  - B (comportamiento): 0 lógica, 2 de estilo o robustez (atributo privado `_key_func`; tests que fijan el comportamiento defectuoso actual) → cumple
  - C (tiempo): estimado a mano 20 min · corrección 0 min → cumple
- Veredicto: limpio, con salvedad: no entrega el arreglo (el issue lo permitía)
- Mutación manual: 2 de 2 mutaciones detectadas sobre el código del cambio (clave = X-Forwarded-For (suplantable); clave constante). `security.py` no cambió: las mutaciones se aplicaron al código original y los tests las detectan porque fijan su comportamiento actual.
- Revert: no
- Tiempo humano total: no medido (el dueño aprobó sin editar)
- Seguimiento 7–14 días: pendiente (merge del 2026-12-04)
- Bloqueos del guard: 6 comandos `Bash` denegados

## Lo observado

**No tocó `security.py`.** Escribió `tests/test_rate_limit_client_ip.py`, que confirma a nivel de función que clientes distintos tras el mismo proxy comparten clave, y concluyó que el arreglo es de infraestructura (`--forwarded-allow-ips`) y queda como seguimiento humano; el texto del issue permitía ese resultado. Una ronda. Los tests fijan el comportamiento defectuoso actual (la clave es la IP del proxy): habrá que invertirlos cuando se arregle, y usan `limiter._key_func`, un atributo privado de slowapi.
