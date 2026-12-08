# Informe de comprensión (Etapa 6, re-auditoría)

Lector sin contexto (`egm-comprehension`) sobre `fabrica-uso-real-riesgo-bajo.md` (FeatureRange 1..264, DetailedRange 265..341). Sin estándar de documento y sin `GoldfishContext`. El lector no tenía herramienta de escritura; este archivo lo guardó el agente principal con el contenido entregado. La primera ronda está en `comprehension_report_round1.md`.

## Resumen de lectura

### Rango FeatureRange (líneas 1..264)

**What this proposes**

El piloto de la fábrica (un sistema que orquesta agentes para construir, revisar y fusionar cambios en un repo) sobre el repo ProyectoIS no cumplió la regla de salida G3. La revisión automática dejó pasar un defecto real, `TRUSTED_PROXY_COUNT` vacío o inválido que lanza `ValueError`. Los aprobadores aprobaron sin ver el diff.

El documento propone seis cambios.
1. Inyectar el diff completo en el prompt de revisores y aprobador, con un tope de 400 líneas. Si el diff lo excede, el job se estaciona en `needs-human` con `parked_kind=diff_size`.
2. Hacer «riesgo bajo» una regla de cuatro condiciones comprobables. Todo archivo que no esté bajo una superficie, `tests/` o `docs/` exige aprobación humana.
3. Que el instalador falle si el `.gitignore` excluye archivos de la fábrica. `--force` lo salta y `job doctor` lo reporta como aviso.
4. Que en modo `local` no se use remoto ni `git fetch`.
5. Devolver el tope de gasto por job de ProyectoIS a 5 USD.
6. Medir antes y después: una medida de proceso obligatoria (denegaciones del guard) y una medida de detección opcional (20 repeticiones sobre un diff congelado).

No amplía el guard, no edita perfiles de agentes y no automatiza superficies de seguridad.

**How the existing system works, per this document**

Un orquestador (`factory/bin/job`, que ejecuta `job.py`) lleva cada job por rondas de construcción y revisión (máximo 3). Lanza «spawns» de agentes (intake, spec-writer, implementador, revisores, aprobador). Los revisores reciben la orden «revisa el diff `<base>...HEAD`» y la ejecutan con comandos filtrados por un guard con lista cerrada. El aprobador corre con `cwd=REPO`, la copia principal del repo, donde ese diff no muestra el cambio del job.

`compute_route` calcula riesgo, superficies y revisores. `human_required` decide si hace falta persona, y hoy solo cuentan el riesgo `high` y las superficies `auth` y `payments`. Un archivo fuera de toda superficie queda en riesgo bajo. Las superficies de la config son las de la plantilla (`src/...`) y ProyectoIS usa `app/`. El gate (`checks.sh`) impide tocar `protected_paths` y `integrity_ok` invalida la revisión si el worktree cambia. En modo `local`, `resolve_base_ref` usa `<remote>/<base>` y hace `git fetch` si existe el remoto, y falla si la rama base no está allí.

### Rango DetailedRange (líneas 265..341)

**What this proposes**

Un orden de entrega en cuatro pasos: (a) la medida de proceso del cambio 6, con la fábrica sin cambios; (b) los PR independientes de los cambios 4, 3 y 5; (c) el PR del núcleo (cambios 1 y 2); (d) opcionalmente, la medición de detección.

Después lista once archivos con sus modificaciones concretas. `job.py`: `diff_text`, `UNTRUSTED_DIFF`, `unclassified_files`, el cambio en `human_required`, la ampliación de `doctor` y el cambio en `resolve_base_ref`. `cli.py`: `check-ignore` y `--force`. `config.json`: `review.diff_max_lines`. Pruebas del orquestador y del instalador, documentación y tres archivos de ProyectoIS o del banco (config, prueba oculta y tarea dorada). Cierra con un plan de verificación: compilar, ejecutar tres suites, `selftest` y las dos medidas E2E.

**How the existing system works, per this document**

Los cambios caen en `job.py`, `cli.py` y `config.json`. Las pruebas viven en `factory/tests/test_factory.py` y `tests/test_installer.py`. El instalador escribe un manifiesto (`.factory-backup/manifest.json`, campo `owned`), revierte todo ante una excepción y no sobrescribe un `config.json` existente. Los proyectos con config propia no reciben `review` y por eso el código usa 400 como valor por defecto. El banco (`bench/run.py --runs N`, tareas en `bench/golden/`) repite tareas, pero hoy solo juzga estado final y archivos tocados.

## Hallazgos

### Blocker

Ninguno. Las dos secciones se pudieron parafrasear.

### Major

1. **Contradicción en la cobertura de pruebas (líneas 336 vs 294-299).** El plan dice que cada uno de los 6 cambios tiene al menos una prueba que falla antes y pasa después. Los archivos 4 y 5 cubren los cambios 1, 2, 3 (instalador) y 4. El cambio 5 es solo config y el cambio 6 es medición: ninguno tiene prueba listada. La parte `doctor` del cambio 3 (aviso por `.gitignore`) tampoco tiene prueba; el caso (d) cubre solo nombres sensibles.
2. **Posible hueco en la regla de aprobación humana para la superficie de límites de tasa.** Las líneas 77 y 180 solo agregan `infra` y `data` a `human_approval.surfaces`. La línea 180 crea además «una superficie para límites de tasa y configuración de entorno», sin decir cómo se llama, qué piso de riesgo tiene ni si exige persona. Con `human_approval.surfaces` solo en `auth`, `payments`, `infra` y `data`, un cambio en el limitador podría quedar sin aprobación humana, lo que choca con el Non-Goal de la línea 88. La línea 181 exige piso `high` o `medium` para esa superficie, pero el documento no lo fija.
3. **Dependencia entre los cambios 1 y 4 descrita de forma inconsistente (líneas 167, 192, 260, 267).** La línea 167 mezcla el estado actual y el propuesto: dice que `diff_id` usa hoy `base_ref()` y, en la misma frase, que ambos usan `job["base_ref"] or base_ref()`. Dice también que si la prueba del cambio 4 no falla, «el 4 se descarta y el Cambio 1 no cambia»; no se entiende si el cambio 1 es el mismo con o sin el 4. El rollout (línea 260) lo llama independiente. No queda claro si en modo `local` hay un periodo en que `diff_text` y `diff_id` parten de bases distintas.
4. **Disparador de revisión adversarial con una métrica distinta de la medición (líneas 95, 211 vs 146, 205).** La condición es «el defecto sigue pasando en ≥ 2 de 5». No se define qué son esos 5: no son las 20 repeticiones ni los 5 issues del piloto, y no se vincula con el umbral de 70 % / +30 puntos. La medición de detección es opcional, así que el disparador puede no tener datos.
5. **Cifras del piloto que no cuadran (líneas 11, 17, 38).** El Overview dice «2 de 4 issues limpios» y el contexto dice «5 issues, dos veces cada uno»; no se explica qué pasó con el quinto. G3 se define con «≥ 3 issues terminados» y «≥ 2/3 limpios», sin decir cuántos terminaron ni cuál es el denominador de «2 de 4». «Limpio» remite a «A: líneas, B: lógica, C: tiempo» sin umbrales.
6. **El guard no se define.** Es el concepto central del Problem y aparece desde la línea 65. Solo se infiere que es un filtro de comandos con lista cerrada (`guard.py`, `GIT_OPTS`, `shell_issue`, `match_allow`) y un hook (línea 242). No se dice cómo decide, qué es `guard.log` ni qué se mide como «denegación». El glosario no lo incluye.
7. **`diff_id` y la «aprobación» no se definen.** `diff_id` es un identificador del diff que usan la aprobación, las marcas `DIFF-<diff_id[:8]>` y `integrity_ok`. Nunca se dice qué es, cómo se calcula ni qué aprobación lo usa. El texto del cambio 1 depende de ese concepto para su seguridad.

### Nit

1. Comandos y artefactos sin definir en glosario ni inline: `job doctor`, `job why`, `job summary`, `job approve`, `factory/bin/run --once`, `checks.sh --full`, `selftest`, `review.md`, `integrity_ok`, `budget_check`, `bench/run.py`, las etapas de revisión y aprobación, intake y spec-writer.
2. ProyectoIS no tiene descripción de qué es, más que ser el repo del piloto. `app/` y `bash_allow` propio se entienden solo por contexto.
3. Línea 95: «un agente nuevo de revisión adversarial» se resuelve después como «una línea en el prompt del revisor». Cambio de significado sin aclarar; la línea 211 lo repite.
4. Línea 78: «Código nuevo en `human_required`» es ambigua; se lee como una instrucción.
5. Severidades de `doctor`: el Cambio 2 la llama «error, como el del instalador»; el Cambio 3 dice que el `.gitignore` es solo aviso en `doctor`. «Como el del instalador» confunde porque el instalador sí falla.
6. Referencias `archivo:línea` con `~`: se aclara que son aproximadas (línea 59), pero el Detailed Plan se apoya en ellas; es frágil como guía de edición.
7. «Cambio 5» y la mejora 4: el Cambio 5 resuelve solo el caso de ProyectoIS (config), no el tope por job en general; el glosario lo presenta como solución de «Tope de gasto por job».
8. «Tope blando» se define en el glosario y se repite tres veces (líneas 56, 172, 199). Redundante, no daña.
9. Línea 98 y el resto de Non-Goals: algunos no son no-objetivos sino notas de contexto («proteger la rama main de ProyectoIS», «leer los `guard.log`»).

Resumen: 0 Blocker, 7 Major, 9 Nit.


## Compromisos aceptados tras la re-auditoría (Etapa 6, límite de una repetición)

El autor pidió actualizar el diseño por segunda vez; el límite de una re-auditoría por etapa está alcanzado, así que no se repite la Etapa 6. Se aplicaron los 7 Major (pruebas por cambio con alcance declarado; superficie `ratelimit` con piso `high` y persona obligatoria; base única de `diff_text` y `diff_id` en un solo PR con el Cambio 4 independiente; disparador de revisión adversarial ligado a la medición opcional de detección; cifras del piloto y umbrales A, B y C; guard, `diff_id` y `integrity_ok` en el glosario) y los Nit 1 a 5 y 7. Quedan como compromisos aceptados: referencias `archivo:línea` con `~` (Nit 6), repetición de «tope blando» (Nit 8) y Non-Goals que son notas de contexto (Nit 9).
