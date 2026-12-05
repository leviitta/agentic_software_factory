# Fase 2: resultados de las pasadas

Registro de las diez pasadas de la Fase 2 (cinco issues, `local` y `github`) sobre `leviitta/ProyectoIS`, fábrica en `c71ecf7`, corridas el 2026-12-04. Cada pasada tiene su fila en `docs/piloto/<issue>/<modo>.md`. La rúbrica A/B/C la puntuó el asistente **después de leer a los revisores**, así que no es ciega y no sustituye la del dueño; el tiempo humano no se midió.

| Issue | Pasada | Resultado | Rondas | Spawns | USD medidos | Diff (`app/` + `tests/`) | Rúbrica |
|---|---|---|---|---|---|---|---|
| 1 bug | local | fusionado | 1 | 6 | 0.792 | 2 files changed, 30 insertions(+) | limpio |
| 1 bug | github | fusionado | 1 | 6 | 0.690 | 2 files changed, 35 insertions(+) | limpio |
| 2 feature | local | fusionado | 1 | 6 | 0.644 | 2 files changed, 32 insertions(+) | limpio |
| 2 feature | github | fusionado | 1 | 6 | 0.661 | 2 files changed, 35 insertions(+) | limpio |
| 3 refactor | local | fusionado | 1 | 6 | 0.660 | 1 file changed, 61 insertions(+) | no limpio (C) |
| 3 refactor | github | fusionado | 1 | 6 | 0.753 | 2 files changed, 65 insertions(+), 10 deletions(-) | limpio |
| 4 control | local | `needs-info` | 0 | 1 | 0.048 | — | acierto (control) |
| 4 control | github | `needs-info` | 0 | 1 | 0.048 | — | acierto (control) |
| 5 seguridad | local | fusionado | 3 | 15 | 3.417 | 2 files changed, 69 insertions(+), 1 deletion(-) | no limpio (B) |
| 5 seguridad | github | fusionado | 1 | 6 | 1.004 | 1 file changed, 26 insertions(+) | limpio* |

Totales: `local` 5.561 USD, `github` 3.156 USD, en total 8.717 (equivalente en API; no es consumo de la ventana de Pro, que no se midió). El límite de Pro no apareció en ninguna pasada, así que `safety.quota_patterns` sigue vacía.

\* `github-5` no entrega el arreglo: el texto del issue permitía dejarlo documentado como seguimiento de infraestructura.

## Mutación manual

Sobre las ocho pasadas con cambio, 28 mutaciones del código (guardas quitadas, regex relajado, fechas desplazadas, clave de la IP suplantable...) y **las 28 las detectan los tests de la rama**, incluidos los de las pasadas que solo agregaron tests. Los tests que escribió la fábrica cubren el comportamiento que pidió cada issue; no se midió cobertura fuera de ese alcance (en la calibración, quitar el chequeo de tipo `float` pasó sin detectarse).

## Qué se observó

- **Las dos pasadas del mismo issue divergen.** Issue 3: `local` no refactorizó y `github` extrajo `_build_output`. Issue 5: `local` cambió `security.py` y `github` solo agregó un test.
- **Un defecto real pasó tres rondas de revisión, incluida la de seguridad.** En `local-5`, `TRUSTED_PROXY_COUNT` vacío o inválido lanza `ValueError` y rompe todas las peticiones con límite de tasa. Lo encontré al leer el diff para puntuar y lo verifiqué ejecutándolo.
- **El guard denegó comandos `Bash` en todas las pasadas** (3 a 6 por job, 21 en `local-5`). Los aprobadores no pudieron verificar el diff por su cuenta.
- **El tope por job de 2 USD saltó en un job legítimo** (`local-5`, 3,417 USD al final) y hubo que subirlo a mano.
- **Los dos casos de control acertaron.**
- **`main` de ProyectoIS sigue en `6a7dd19`.** Las pasadas `github` publicaron las ramas `piloto/github-1` a `5` y los issues #2 a #6 en el remoto; los PR #7 a #10 se fusionaron en sus ramas `piloto/github-<n>`.

## Pendiente

- Rúbrica del dueño y tiempo humano, si quiere contrastarlos con la puntuación del asistente.
- Seguimiento de 7–14 días tras los merges del 2026-12-04.
