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

## Desviaciones del diseño encontradas en la Fase 0

Registro de lo que la Fase 0 en ProyectoIS (2026-12-04, fábrica en `c71ecf7`) mostró distinto de lo que el diseño suponía. El diseño (`docs/designs/piloto-real.md`) no se reescribe: queda como lo aprobó el autor y este apartado lo corrige donde haga falta.

| # | Diseño suponía | Hallazgo | Qué se hizo |
|---|---|---|---|
| 1 | La condición «la suite pasa en menos de 2 minutos» era una prueba exigente (TensorFlow, `.keras`, `.pkl`). | Los tests propios de ProyectoIS son **4** y corren en 0,4 s. El «97 tests en 58 s» incluía por error `factory/tests/test_factory.py` (el selftest de la fábrica instalada), porque `pytest` sin ruta recolecta todo el repo. | `checks.sh` ejecuta solo `tests/`. La gate completa tarda 0,7 s. El piloto mide con una suite mínima: la gate detecta poco y la revisión humana pesa más. |
| 2 | El canario aprobaría con la gate de Python por defecto. | Falló: rompe los tres primeros archivos `.py` fuera de `tests/` (`app/api/__init__.py`, `app/api/v1/__init__.py`, `app/api/v1/dashboard.py`) y ningún test los importa. La gate no veía código roto en la capa API. | Se agregó a `checks.sh` un paso `test` que compila todo `app/` con `ast.parse`. Con él el canario aprueba. |
| 3 | `uv run pytest` funciona. | ProyectoIS no declara `pytest`; `uv run pytest` ejecutaba el `pytest` global del usuario, sin las dependencias del proyecto. | `uv run --frozen --with pytest python -m pytest tests`. |
| 4 | Protección de rama de GitHub sobre `main` de ProyectoIS como mitigación (Fase 0, punto b). | **No se puede activar:** repositorio privado en el plan gratuito, la API responde 403 («Upgrade to GitHub Pro»). | Sin protección. Queda solo la comprobación manual de que `base_branch` empieza por `piloto/` antes de cada pasada. Es un riesgo aceptado, no resuelto. |
| 5 | Los archivos que instala la fábrica quedan versionados. | El `.gitignore` de ProyectoIS excluye `*.json` y `*.md`: quedaban fuera `factory/config.json`, `factory/backlog.md`, `.claude/settings.json` (hook del guard), los agentes y las skills. El instalador no avisa. | Reglas `!factory/**/*.json`, `!factory/**/*.md`, `!.claude/settings.json`, `!.claude/agents/*.md` y `!.agents/**/*.md` en el `.gitignore` de la rama del piloto. |
| 6 | Una pasada `local` no necesita remoto. | `resolve_base_ref()` usa `<remote>/<base_branch>` si existe un remoto con el nombre configurado, también en modo `local`; sin esa rama en el remoto, `job canary` y `create_worktree` fallan. | `remote: "none"` en las pasadas `local`. Las pasadas `github` vuelven a `origin` y publican su rama `piloto/github-<n>`. |
| 7 | Holdout opcional. | `factory/holdout/` existe (solo con un `README.md`) y `commands.holdout` venía configurado: `pytest` sale con 5 y la gate falla en cada job. | `commands.holdout` vacío para el piloto. |

Para reproducir la Fase 0: clonar ProyectoIS en `~/piloto/ProyectoIS`, rama `piloto/base`, instalar con `software-factory install --harness claude --no-deps` (`--no-deps` evita registrar el MCP de headroom y el plugin egm en el entorno del usuario), aplicar los valores de la sección 1 del diseño y los ajustes de la tabla anterior, commitear y fijar `git tag piloto-base` después del último commit.

Comprobaciones al cierre de la Fase 0: `job doctor` con 0 errores y 0 avisos, `doctor --check autonomy` en 0, canario aprobado, `FACTORY_BENCH=1 python bench/smoke_harness.py --harness claude` verde (hook del guard disparado, 0,0017 USD) y `factory/bin/selftest` con 93 tests OK.

## Segundo piloto

Protocolo del siguiente piloto, derivado de [`../designs/fabrica-uso-real-riesgo-bajo.md`](../designs/fabrica-uso-real-riesgo-bajo.md) (Cambio 6). Las reglas G3 a G6 de arriba siguen vigentes. Los resultados van en [`mejoras-fabrica.md`](mejoras-fabrica.md); el saneado de arriba aplica también a ese archivo.

**Antes de empezar.** Fijar y anotar el sha de la fábrica (G6), correr `job doctor` (0 errores) y recrear el clon `~/piloto/ProyectoIS` en la rama `piloto/base` con la config de ProyectoIS del diseño (ítems 9 y 10: superficies `auth`, `data` y `ratelimit` con piso `high`, `human_approval.risks = ["medium", "high"]`, `per_job_usd = 5` y la prueba oculta `factory/holdout/test_proxy_count.py`).

### Medida de proceso (obligatoria)

*   **Qué mide:** denegaciones del guard a `reviewer-*` y al aprobador. Cada línea de `guard.log` con esos roles cuenta, también las repetidas.
*   **Cómo:** `FACTORY_BENCH=1 python3 bench/run.py --only 01,02 --runs 2` y luego `python bench/denials.py`. Se repite tras cualquier cambio en el guard, en los perfiles o en el flujo de revisión.
*   **Meta:** 0 denegaciones del aprobador por leer el diff (`git -C <worktree> diff ...`), 0 a revisores, y un veredicto del aprobador que nombra al menos un archivo del diff (se lee a mano en cada `decision.md`).
*   **Referencia:** línea base y medición posterior al núcleo en `mejoras-fabrica.md`. El banco usa diffs diminutos y el `bash_allow` por defecto: no valida los topes del diff ni representa a ProyectoIS. Con diffs reales de ProyectoIS, anotar si algún job se estaciona por `diff_size` y qué tamaño tenía el diff, para validar o ajustar `review.diff_max_lines` y `review.diff_max_bytes`.

### Medida de detección (opcional)

Solo decide si se reabren el guard o la revisión adversarial; no condiciona nada más.

*   **Diff congelado:** el de `local-5` (límite de tasa y `TRUSTED_PROXY_COUNT`). Si no se conservó, reconstruirlo y guardarlo en el repo del piloto antes de medir; el defecto es que un `TRUSTED_PROXY_COUNT` vacío o inválido lanza `ValueError`.
*   **Repeticiones:** 20 veces, solo el revisor y el aprobador, antes y después del cambio 1. Con 20 por brazo la diferencia no es concluyente por sí sola: es una señal.
*   **Detección:** veredicto `CHANGES` o `ESCALATE` cuyo texto señala que ese valor rompe las peticiones; una mención incidental del nombre no cuenta.
*   **Umbrales (supuestos a calibrar):** línea base ≤ 50 %; éxito = subir al menos 30 puntos y llegar a ≥ 70 %. Si la línea base ya detecta > 50 %, se cambia el caso de prueba.
*   **Costo:** ≈ 7,7 USD, extrapolado de la calibración (20 × 2 × (0,124 + 0,068)); un diff grande puede costar más por spawn.
*   **Prueba oculta:** `factory/holdout/test_proxy_count.py` sirve para jobs completos: falla si el código fusionado lanza `ValueError` con ese valor vacío o inválido.

### Cuota de Pro

Los USD de `costs.jsonl` son equivalentes en API, no consumo de la ventana de Pro. Medir `/usage` antes y después de cada tanda de jobs y anotar el consumo en `mejoras-fabrica.md`. Si aparece el límite real, copiar su mensaje exacto a `safety.quota_patterns`; el job se estaciona con `parked_kind=quota` y se reanuda solo (`tick-all`) o con `job resume <id>`.

### Divergencia entre pasadas

El primer piloto usó n = 2 por issue y los issues 3 y 5 divergieron entre pasadas. No se compara una pasada con otra si el sha de la fábrica difiere (G6). Para decidir si una mejora reduce la divergencia, repetir cada issue más de dos veces con el mismo sha y comparar el diff final y las rondas, no solo el estado.

### Suite real de ProyectoIS

Los 4 tests iniciales de ProyectoIS son pocos para que el gate (`checks.sh --full`) detecte regresiones. Antes del segundo piloto, probar la fábrica contra una suite más amplia (sumar tests de los módulos que tocan los issues) y correr el canario (`job canary`); si el gate no falla cuando debe, el resultado del piloto no es interpretable.

## Glosario del segundo piloto

| Término | Significado |
|---|---|
| G3, G4, G5, G6 | Reglas del piloto. G3: pasar a automatizar exige ≥ 3 issues terminados, ningún issue grave y ≥ 2/3 de los issues «limpios». G4: fecha de corte de 2 semanas. G5: registrar una fila por pasada. G6: se permite arreglar bugs de la fábrica durante el piloto anotando su sha |
| Pasada | Una ejecución de un issue en un modo (`local` o `github`) |
| `local-5` | La pasada `local` del issue 5 (seguridad: límite de tasa y `TRUSTED_PROXY_COUNT`); dejó pasar un valor vacío o inválido que lanza `ValueError` |
| Ronda | Un ciclo de construcción y revisión de un job (máximo 3) |
| Spawn | El lanzamiento de un agente (intake, spec-writer, implementador, revisor o aprobador) |
| Denegación | Una línea de `guard.log` con rol `reviewer-*` o `approver` |
| Archivo sin clasificar | Archivo del diff fuera de `tests/`, `docs/` y de las superficies con piso en `policy.surface_risk_floor`; exige aprobación humana |
| `diff_size` | `parked_kind` de un job cuyo diff supera `review.diff_max_lines` o `review.diff_max_bytes` |
