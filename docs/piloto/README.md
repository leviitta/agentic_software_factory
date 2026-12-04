# Piloto real de la fábrica en ProyectoIS

Protocolo operativo del piloto definido en [`../designs/piloto-real.md`](../designs/piloto-real.md) (estado `Approved`). Este archivo es lo que el dueño sigue durante el piloto; el diseño explica el porqué.

**Prerrequisitos:** el PR de cuota de la fábrica está mergeado y el PR de documentación (este archivo) también. Todo el piloto corre en un clon de `leviitta/ProyectoIS` dentro del sistema de archivos de WSL (por ejemplo `~/piloto/ProyectoIS`), nunca en `/mnt/c`, y nunca sobre `main` de ProyectoIS.

## Fases

Resumen; el detalle de cada fase está en la sección 4 del diseño.

0. **Preparación.** Rama `piloto/base` desde `main`; instalar la fábrica del sha del PR de cuota con `software-factory install --harness claude`; ajustar `factory/config.json` y `factory/checks.sh`; crear `factory/backlog.md`; commitear todo y **solo entonces** `git tag piloto-base`. Comprobar: `factory/bin/job doctor`, `doctor --check autonomy`, `job canary`, `FACTORY_BENCH=1 python bench/smoke_harness.py --harness claude`, `uv run pytest` sobre `piloto-base` en menos de 2 minutos, protección de rama de GitHub sobre `main` de ProyectoIS (PR obligatorio, sin push directo) y que la fábrica ve las dos fuentes (`backlog.md` y `gh issue list --label factory`).
1. **Calibración.** Un issue trivial con `factory/bin/run --once` en modo `local`. Medir `/usage` antes y después. Si aparece el límite de Pro, copiar el mensaje real a `safety.quota_patterns`. Fila: `docs/piloto/calibracion.md`. No cuenta en la regla de salida.
2. **Los issues.** 4 o 5 issues, cada uno dos veces con texto idéntico (entrada de `factory/backlog.md` para la pasada `local`, issue de GitHub con la etiqueta `factory` para la pasada `github`). Antes de cada pasada: crear la rama `piloto/<modo>-<n>` desde el tag, ponerla como `base_branch` y comprobar que empieza por `piloto/`.
3. **Cierre.** `docs/piloto/cierre.md` (tabla por issue, checklist de salida y decisión «pasar a automatizar / no»).

## Rúbrica y regla de salida

Copia literal de G3, G4, G5 y G6 del diseño. Si el diseño cambia, este bloque se actualiza con él.

*   **G3.** Definir antes de empezar la rúbrica de calidad, los criterios de parada y la regla de salida.
    *   **Issue «limpio»:** cumple las tres condiciones siguientes.
        *   **A (líneas):** el humano retocó como máximo el 20 % de las líneas del diff de la fábrica, o como máximo 5 líneas en total.
        *   **B (comportamiento):** 0 retoques que cambien la lógica y como máximo 2 de estilo o nombres, puntuados antes de ver el veredicto de los LLM.
        *   **C (tiempo):** corregir tomó menos del 30 % del tiempo estimado de escribir el cambio a mano, estimación anotada antes de ver el resultado.
    *   **Definiciones.** Una pasada está **terminada** cuando su job llegó a `merged` tras la aprobación humana. Un issue está **terminado** cuando sus dos pasadas (`local` y `github`) están terminadas, y es **limpio** cuando sus dos pasadas cumplen A, B y C. En A basta una de las dos medidas (20 % de las líneas o 5 líneas). El issue ambiguo es el caso de control: se espera que su job termine en `needs-info` sin llegar a `build` (acierto). Si llega a `build`, es un hallazgo de intake; se vuelve issue grave solo si llega a `merged`. El caso de control no cuenta como terminado ni entra en el cálculo de «limpio». **Merge roto:** después del merge, `factory/checks.sh --full` falla sobre la rama de la pasada (la gate corre antes del merge; esta corrida detecta lo que cambió entre la gate y el merge, como un conflicto con la base). **Archivo tocado fuera de lo pedido:** el diff incluye un archivo que no está en el alcance del job según el spec.
    *   **Para pasar a automatizar:** al menos 3 issues terminados (6 pasadas), ningún issue grave (merge roto o archivo tocado fuera de lo pedido) y al menos dos tercios de los issues **intentados** «limpios». Los issues intentados son todos los de la Fase 2 salvo el caso de control; uno estacionado, fallido o rechazado por el humano cuenta como no limpio. El cálculo es por issue, no por pasada. La regla usa solo lo medido hasta el merge; el seguimiento posterior (sección 4 del Technical Plan) es informativo y no entra en ella.
*   **G4.** Fecha de corte de 2 semanas. Si para entonces no hay 3 issues terminados, el piloto se cierra con lo que haya. Se detiene antes ante un issue grave. Un revert o retoque que aparezca en el seguimiento después del cierre se anota en `docs/piloto/` y reabre la decisión de automatizar.
*   **G5.** Registrar por issue y por modo (una pasada) una fila con: id del issue y del job, hash del merge, tipo de issue, modo, etapa y motivo de parada, rondas y spawns, USD medido y estimado por separado, veredicto de la rúbrica, líneas retocadas, tiempo humano, resultado de la mutación manual, revert sí o no, y sha de la fábrica.
*   **G6.** Permitir arreglar bugs de la fábrica durante el piloto, anotando el sha de la fábrica en la fila de cada issue. Los resultados de issues con shas distintos no se comparan sin aclararlo.

El dueño puntúa A, B y C de cada pasada **antes** de leer el veredicto de los revisores LLM, y anota antes de ver el resultado la estimación de C (cuánto habría tardado en escribir el cambio a mano).

**Mutación manual** (informativa, no entra en A, B, C ni en la regla de salida): tras el merge de cada pasada, revertir en una copia el cambio de código del fix o de la feature (no sus tests) y correr la suite. Si algún test falla, la mutación se detectó; si ninguno falla, los tests no cubren el cambio.

**Seguimiento** (informativo): a los 7–14 días de cada merge, anotar reverts y retoques. Si revela un problema después del cierre, reabre la decisión de automatizar.

## Plantilla de la fila

Un archivo por pasada: `docs/piloto/<issue>/local.md` y `docs/piloto/<issue>/github.md` (y `docs/piloto/calibracion.md` en la Fase 1). Copiar y llenar:

```markdown
# <issue> · <modo>

- Issue / job: <id del issue> · <id del job>
- Tipo: bug | feature | refactor | control | seguridad
- Hash del merge: <sha> (o «no llegó a merged»)
- Sha de la fábrica: <sha del commit de `factory/` usado en esta pasada>
- Etapa y motivo de parada: <etapa> · <parked_reason, o «ninguna»>
- Rondas y spawns: <rounds_used> · <spawns>
- USD medido / estimado: <medido> / <estimado>   (por separado, nunca sumados)
- Rúbrica (puntuada antes de leer a los revisores):
  - A (líneas retocadas): <líneas retocadas> de <líneas del diff> → cumple | no cumple
  - B (comportamiento): <retoques de lógica> · <retoques de estilo o nombres> → cumple | no cumple
  - C (tiempo): estimado a mano <min> · corregir <min> → cumple | no cumple
- Veredicto: limpio | no limpio | grave (<motivo>)
- Mutación manual: detectada | no detectada | no hecha
- Revert: sí | no
- Tiempo humano total: <min>
- Seguimiento 7–14 días: <fecha> · <notas>
```

## Runbook de una página

**Parar el piloto.**
- `Ctrl-C` en `factory/bin/run` **no** detiene al agente: corre en su propio grupo de procesos. Para cortar un spawn en vuelo, buscar el proceso del agente (`ps aux | grep "claude -p"`) y matar su grupo (`kill -TERM -<pgid>`); después ver el estado con `factory/bin/job why <id>`.
- Para dejar un job sin continuar: `factory/bin/job reject <id>`.
- Un job estacionado por la ventana de Pro se reanuda solo (`tick-all`) o a mano con `factory/bin/job resume <id>`. Si pasó a `blocked`: leer `factory/jobs/<id>/needs-human.md` y el log del último spawn, y decidir `job feedback <id>` o `job reject <id>`.

**Revertir un merge.** No hay comando de la fábrica para esto. En el clon: `git revert -m 1 <sha-del-merge>` (merge commit) o `git revert <sha>` (commit), sobre la rama `piloto/<modo>-<n>` correspondiente, nunca sobre `main`. Anotar `Revert: sí` en la fila.

**Candados.** `factory/bin/job locks` lista los locks entre jobs. Si un comando dice «la fábrica está ocupada», el pid y la hora están en `factory/jobs/.lock.info`; esperar o, si el proceso ya no existe, borrar el candado a mano.

**Criterios de parada.** Parar el piloto ante un issue grave (merge roto o archivo tocado fuera de lo pedido), al cumplirse la fecha de corte de 2 semanas, o si en la Fase 0 la suite de ProyectoIS no pasa en menos de 2 minutos (no hay go).

## Saneado antes de commitear

Los archivos de `docs/piloto/` se commitean en el repo de la fábrica. Antes de cada commit, el dueño revisa a mano que **no** contengan:
- el cuerpo de los issues de ProyectoIS (`issue.md` del job, `logs/*.prompt.md`);
- rutas absolutas de su equipo (`/home/<usuario>`, `/mnt/c/Users/<usuario>`);
- el contenido de `guard.log` sin revisar;
- tokens, correos u otros datos personales.

En su lugar se escribe un resumen y las rutas relativas al repo de ProyectoIS.
