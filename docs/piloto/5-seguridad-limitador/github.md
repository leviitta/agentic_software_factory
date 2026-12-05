# 5 · seguridad · github

Pasada `github` del issue «cómo el limitador de tasa identifica al cliente (`app/core/security.py`)». Corrida el 2026-12-04 en `~/piloto/github-5`, rama `piloto/github-5` desde `piloto-base`.

- Issue / job: issue #6 de GitHub · `001-revisar-c-mo-el`
- Tipo: seguridad
- Hash del merge: no fusionado: `needs-human` esperando la aprobación del dueño (PR #10 abierto)
- Sha de la fábrica: `c71ecf7`
- Etapa y motivo de parada: `needs-human` · `parked_kind=approval`
- Riesgo asignado: high
- Rondas y spawns: 1 de 3 · 6
- USD medido / estimado: 1.004 / 0 (equivalente en API; no es consumo de la ventana de Pro)
- Tiempo de agentes: 130 s
- Gate (último intento): Compila 1, Tests 6
- Revisiones (último intento): security: PASS, code: PASS
- Diff contra `piloto-base` (`app/` y `tests/`): sin diff
- Tests de la rama tras el merge: no aplica
- Bloqueos del guard: 6 comandos `Bash` denegados
- Rúbrica (la puntúa el dueño antes de leer a los revisores): **pendiente**
  - A (líneas retocadas): pendiente
  - B (comportamiento): pendiente
  - C (tiempo): pendiente
- Veredicto: pendiente
- Mutación manual: no hecha
- Revert: no
- Tiempo humano total: pendiente
- Seguimiento 7–14 días: no aplica

## Lo observado

**No tocó `security.py`.** Escribió `tests/test_rate_limit_client_ip.py`, que confirma a nivel de función que clientes distintos tras el mismo proxy comparten clave, y concluyó que el arreglo es de infraestructura (`--forwarded-allow-ips`) y queda como seguimiento humano. Una ronda. Sigue sin fusionar (PR #10 abierto).
