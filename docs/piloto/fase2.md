# Fase 2: resultados de las pasadas

Registro de las diez pasadas de la Fase 2 (cinco issues, `local` y `github`) sobre `leviitta/ProyectoIS`, fábrica en `c71ecf7`, corridas el 2026-12-04. Cada pasada tiene su fila en `docs/piloto/<issue>/<modo>.md`. La rúbrica A/B/C, el veredicto, la mutación manual y el tiempo humano son del dueño y están pendientes; este archivo no los puntúa ni cuenta todavía contra la regla de salida.

| Issue | Pasada | Resultado | Rondas | Spawns | USD medidos | Diff (`app/` + `tests/`) |
|---|---|---|---|---|---|---|
| 1 bug | local | fusionado | 1 | 6 | 0.792 | 2 files changed, 30 insertions(+) |
| 1 bug | github | fusionado | 1 | 6 | 0.690 | 2 files changed, 35 insertions(+) |
| 2 feature | local | fusionado | 1 | 6 | 0.644 | 2 files changed, 32 insertions(+) |
| 2 feature | github | fusionado | 1 | 6 | 0.661 | 2 files changed, 35 insertions(+) |
| 3 refactor | local | fusionado | 1 | 6 | 0.660 | 1 file changed, 61 insertions(+) |
| 3 refactor | github | fusionado | 1 | 6 | 0.753 | 2 files changed, 65 insertions(+), 10 deletions(-) |
| 4 control | local | `needs-info` | 0 | 1 | 0.048 | — |
| 4 control | github | `needs-info` | 0 | 1 | 0.048 | — |
| 5 seguridad | local | fusionado | 3 | 15 | 3.417 | 2 files changed, 69 insertions(+), 1 deletion(-) |
| 5 seguridad | github | `needs-human` (aprobación) | 1 | 6 | 1.004 | — |

Totales: `local` 5.561 USD, `github` 3.156 USD (equivalente en API). El límite de Pro no apareció en ninguna pasada, así que `safety.quota_patterns` sigue vacía.

## Qué se observó

- **Las dos pasadas del mismo issue divergen.** Sobre el issue 3, `local` no refactorizó y `github` sí. Sobre el issue 5, `local` cambió `security.py` y `github` solo agregó un test. La regla de salida de G3 cuenta ambas pasadas de un issue; con resultados distintos, el dueño decide cuál puntúa como «limpia».
- **El issue 5 costó 3,417 USD en `local` (3 rondas, tope subido de 2 a 4 USD) y 1,004 en `github`.** El tope por job de 2 USD, pensado como alarma, saltó en un job legítimo.
- **El guard denegó comandos `Bash` en todas las pasadas** (3 a 6 por job, 21 en `local-5`). Los aprobadores no pudieron verificar el diff por su cuenta y se apoyaron en los informes de los revisores.
- **Los dos casos de control acertaron:** terminaron en `needs-info` sin llegar a `build`.
- **Ninguna pasada tocó `main` de ProyectoIS** (sigue en `6a7dd19`). Las pasadas `github` publicaron las ramas `piloto/github-1` a `5` y los issues #2 a #6 en el remoto; los PR #7 a #9 se fusionaron en sus ramas `piloto/github-<n>` y el #10 sigue abierto.
- **El texto de los issues importa.** El issue 3 prometía una duplicación que el código ya había resuelto en parte, y `local` lo señaló en vez de forzar un cambio.

## Pendiente

- Rúbrica A/B/C, veredicto, tiempo humano y mutación manual de las diez pasadas.
- Aprobar o rechazar `github-5` (PR #10).
- Decidir cuál versión del issue 5 y del issue 3 cuenta para la regla de salida.
