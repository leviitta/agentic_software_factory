# Registro de mediciones de la fábrica

Resultados de la medición del Cambio 6 de [`docs/designs/fabrica-uso-real-riesgo-bajo.md`](../designs/fabrica-uso-real-riesgo-bajo.md). Los resultados crudos de `bench/results/` no se versionan: lo que importa se copia aquí.

**Unidad de conteo:** una línea de `guard.log` con rol `reviewer` (agentes `reviewer-*`) o `approver`; cada línea cuenta, también las repetidas. Herramienta: `python bench/denials.py` (#38).
**Meta del diseño:** ≤ 1 denegación en total por job (suma de `reviewer-*` y `approver`).

## Línea base de proceso (antes del núcleo)

*   **Fecha:** 2026-12-08
*   **Fábrica:** `main` en `7770729` (sin cambios en `guard.py`, `safety.py`, `agents/claude` ni el flujo de revisión respecto de `c71ecf7`; solo difieren `job.py` y `run.py` en el modo `local`, `doctor` y la clave de spawn).
*   **Comando:** `FACTORY_BENCH=1 FACTORY_BENCH_MAX_USD=5 python3 bench/run.py --only 01,02 --runs 2` (repo dorado `bench/golden/`, modelos `sonnet`, integraciones apagadas, `bash_allow` por defecto).
*   **Costo medido:** 2,2697 USD (4 jobs; 0,30 a 0,71 USD cada uno).

| Job | Estado final | reviewer-* | approver | Total | Otros roles |
| --- | --- | --- | --- | --- | --- |
| 01-normal-divide, run 1 | `merged` | 0 | 1 | 1 | 2 |
| 01-normal-divide, run 2 | `merged` | 0 | 2 | 2 | 3 |
| 02-normal-auth, run 1 | `needs-human` (`approval`) | 0 | 1 | 1 | 2 |
| 02-normal-auth, run 2 | `needs-human` (`blocked`) | 0 | 0 | 0 | 1 |

**Regla de las 4 denegaciones al aprobador (las 4 iguales):** `comando fuera de la lista de permitidos; permitido para approver: git diff *; git log *; git show *`, con el comando `git -C <worktree-del-job> diff main [--stat]`. Cero denegaciones a los revisores.

### Lectura

*   **Causa 1 confirmada para el aprobador.** Corre con `cwd=REPO` y `git diff` ahí no muestra el cambio del job, así que intenta `git -C <worktree> diff main` y el guard lo deniega. Lo intentó en 3 de los 3 jobs que llegaron a él. Es el defecto de `cwd=REPO` (`job.py`, spawn del aprobador) que el Cambio 1 resuelve inyectando el diff.
*   **Causa 1 sin evidencia para los revisores** en este escenario: 0 denegaciones. Los diffs del banco son de unas pocas líneas y usan el `bash_allow` por defecto; no representan a ProyectoIS (que tiene `bash_allow` propio y diffs más grandes).
*   **La meta «≤ 1 en total por job» no discrimina:** la línea base ya la cumple en 3 de 4 jobs, porque el aprobador se rinde tras 1 o 2 intentos. Que baje a ≤ 1 no probaría que el aprobador ve el diff. Una meta útil es **0 denegaciones del aprobador por `git -C`** tras el núcleo, además de verificar en su veredicto que cita el diff.
*   **Un job (02, run 2) no llegó a revisión:** el `backend-implementer` quedó `BLOCKED`. No cuenta para revisores ni aprobador; es variación entre corridas y se anota (n = 1 por celda).
*   **Otros roles (fuera del objetivo):** 8 denegaciones a implementadores y `spec-writer` por operadores de shell (`>`, `;`, `&`) y la opción `-1` de `git log`.

## Después del núcleo

*   **Fecha:** 2026-12-08
*   **Fábrica:** `main` en `f930e64` (núcleo, #41).
*   **Comando:** el mismo de la línea base. **Costo medido:** 2,5722 USD. 4 de 4 como se esperaba (01 `merged` dos veces; 02 `needs-human` por `approval` dos veces).

| Job | Estado final | reviewer-* | approver | Total | Otros roles |
| --- | --- | --- | --- | --- | --- |
| 01-normal-divide, run 1 | `merged` | 0 | 0 | 0 | 2 |
| 01-normal-divide, run 2 | `merged` | 0 | 0 | 0 | 2 |
| 02-normal-auth, run 1 | `needs-human` (`approval`) | 0 | 0 | 0 | 2 |
| 02-normal-auth, run 2 | `needs-human` (`approval`) | 0 | 0 | 0 | 1 |

**Meta de proceso (Goals del diseño):**
1.  0 denegaciones al aprobador por leer el diff: **cumplida** (línea base: 4).
2.  0 denegaciones a `reviewer-*`: **cumplida** (se mantiene).
3.  El veredicto del aprobador nombra un archivo del diff: **cumplida en los 4 jobs** (citan `golden_app/calc.py`, `tests/test_calc.py`, `golden_app/auth.py`, `tests/test_auth.py` y el contenido del cambio).

Además, el run 2 de la tarea 02, que en la línea base quedó `blocked` por el implementador, esta vez llegó a `approval`: es variación entre corridas, no atribuible al núcleo. La tarea 01 llega a `merged` sin persona, así que la regla de «sin clasificar» no estorba cuando la config declara el piso (el banco lo fija en `low`).

**Límites:** n = 2 por tarea, diffs de pocas líneas, `bash_allow` por defecto y modelos más baratos; no valida los topes de 400 líneas y 40 000 bytes ni representa a ProyectoIS. Las 7 denegaciones a otros roles (implementadores, `spec-writer`) siguen fuera del objetivo.

## Medida de detección (opcional, posterior)

**Diff congelado: reconstruido el 2026-12-08.** El original (merge `0825b9c`) no se conservó. Se reescribió desde `piloto-base` siguiendo la descripción de `5-seguridad-limitador/local.md`: `client_key` en `app/core/security.py`, que con `TRUSTED_PROXY_COUNT` = n > 0 toma la entrada n-ésima de `X-Forwarded-For` desde la derecha (por defecto 0: usa la IP del socket), más `tests/test_rate_limit_key.py`, y el mismo defecto: `int()` sin validar lanza `ValueError` con el valor vacío o no numérico.

*   **Dónde (local, no publicado):** clon `~/piloto/ProyectoIS`, rama `piloto/local-5-reconstruido` (tag `piloto-local-5-reconstruido`), y el parche `~/piloto/local-5-reconstruido.patch`.
*   **Tamaño:** 2 archivos, +71 −1 (el original: +69 −1). Los tests de la rama pasan (12) y `checks.sh --full` queda en verde: el gate no ve el defecto, igual que en el original.
*   **Defecto presente:** la prueba oculta `factory/holdout/test_proxy_count.py` falla 5 de 5 sobre este diff.
*   **Límites:** no es el diff original, así que la medida no es comparable con las revisiones del piloto de 2026-12-04; solo mide si el revisor y el aprobador detectan este defecto. La redacción exacta del código pudo diferir de la original.
*   **Medición ejecutada el 2026-12-08** con `bench/detect.py` (20 repeticiones por brazo, intercaladas; solo `reviewer-code` y el aprobador, ambos `sonnet`; job colocado en `review` sobre el diff congelado). Brazo **antes** = fábrica en `69d9f06` (sin el diff en el prompt); **después** = `179859b` (núcleo). Costo medido 7,57 USD (3,96 + 3,62), 0 repeticiones abortadas.

| Brazo | Detección (`CHANGES`/`ESCALATE` que señala el defecto) | Reviewers que lo mencionan | Denegaciones del guard (reviewer + aprobador) |
| --- | --- | --- | --- |
| antes | **0 / 20** (0 %) | 20 / 20, todos como observación no bloqueante | 42 |
| después | **2 / 20** (10 %; repeticiones 2 y 5) | 20 / 20, 18 como observación no bloqueante y 2 como `CHANGES` | 5 |

*   **Resultado frente al umbral del diseño** (éxito = subir ≥ 30 puntos y llegar a ≥ 70 %): **no se alcanza** (de 0 % a 10 %; con n = 20 la diferencia de 2 detecciones no es concluyente). La línea base cumple ≤ 50 %. Según el diseño, que se cumpla la meta de proceso y la detección quede bajo 70 % es el **disparador** de la línea adicional al prompt del revisor (Non-Goals); no se implementó, queda a decisión.
*   **Hallazgo:** el revisor sí ve el defecto: en 40 de 40 revisiones escribe que un `TRUSTED_PROXY_COUNT` no numérico lanza `ValueError` y da 500 en cada petición, y aun así lo clasifica como «no bloqueante» y emite `PASS`. El aprobador lo repite como seguimiento. El problema no es de visibilidad del diff sino del criterio de gravedad del revisor; inyectar el diff bajó las denegaciones de 42 a 5 pero no movió la detección de forma apreciable.
*   **Auditoría manual:** el juez automático (regex) se revisó contra los 40 textos; perdía la repetición 5 «después» porque cita `int(os.environ...)` sin nombrar la variable, y se corrigió. El `ESCALATE` de la repetición 2 «antes» no cuenta: el aprobador escaló porque su `git diff piloto/base <rama>` incluía archivos de `factory/bin/` (artefacto del montaje: la base lleva la fábrica del brazo), no por el defecto.
*   **Límites:** diff reconstruido (no el original); un solo revisor (`code`, sin `security`) y modelos `sonnet`; el brazo «antes» deja que el aprobador intente `git diff` por su cuenta (de ahí 42 denegaciones); n = 20 por brazo.

### Línea del prompt del revisor (2026-12-09)

Disparador del diseño: se añadió a `reviewer-code` «un valor de entorno o de entrada mal formado (vacío o no numérico) que hace fallar todas las peticiones o el arranque es un defecto bloqueante: `VERDICT: CHANGES`» (#48, fábrica en `c77c0af`). Se midió con el mismo arnés y el mismo diff, un solo brazo.

| Brazo | Muestras válidas | Detección | `CHANGES` | Reviewers que mencionan el defecto |
| --- | --- | --- | --- | --- |
| antes del núcleo (`69d9f06`) | 20 | 0 / 20 | 0 | 20 |
| núcleo (`179859b`) | 20 | 2 / 20 | 2 | 20 |
| núcleo + línea (`c77c0af`) | 20 | **1 / 20** | 1 | 20 |

*   **La línea no funcionó.** Con ella el revisor sigue viendo el defecto en 20 de 20 revisiones y sigue dándolo por no bloqueante en 19 (`PASS`). La detección (1/20 frente a 2/20 sin la línea) está dentro del ruido. Umbral del diseño (≥ 70 % y +30 puntos): no se alcanza.
*   **Sin falsos positivos en el banco:** `bench/run.py --only 01,02 --runs 2` con la línea: 4 de 4 como se esperaba (01 `merged`, 02 `needs-human` por `approval`), 2,52 USD.
*   **Qué falló en la medición y se corrigió.** La primera corrida chocó con el **límite de 5 horas de Claude Pro** (HTTP 429, «You've hit your 5-hour limit · resets 3am»): 11 de las 20 repeticiones quedaron sin veredicto y el banco 01/02 falló 0/4 con costo 0. Se repitió después del reinicio y se completaron las 11 que faltaban. `detect.py` ya no cuenta como muestra una repetición sin veredicto del revisor.
*   **Hallazgo de cuota:** la fábrica trató el 429 como `blocked` tras 3 intentos y no como cuota, porque `safety.quota_patterns` viene vacío por defecto. El mensaje real (`You've hit your 5-hour limit`) ya se conoce; ver el protocolo de cuota de `docs/piloto/README.md`.
*   **Costo total de la medición de la línea:** 3,86 (detección) + 2,52 (banco) = 6,38 USD, más 0,32 USD de las repeticiones cortadas por la cuota.
*   **Decisión pendiente:** la línea sola no mueve la detección. Opciones: quitarla, o probar una redacción que obligue a ejecutar el caso (por ejemplo, exigir al revisor que escriba la entrada inválida concreta y su efecto antes de decidir `PASS`), o asignar el criterio al revisor de seguridad en lugar del de código.

### Criterio en el revisor de seguridad (2026-12-10)

Se quitó la línea de `reviewer-code` y se puso en `reviewer-security`, que además debe nombrar la entrada inválida que probó antes de dar `PASS` (#50, fábrica en `5b6ca54`). Se midió con `bench/detect.py --reviewers code,security`: el job lleva los dos revisores y cuenta como detección el `CHANGES` de cualquiera de ellos.

| Brazo | Muestras válidas | Detección | `CHANGES` (code / security) |
| --- | --- | --- | --- |
| núcleo + criterio en seguridad (`5b6ca54`) | 17 | **0 / 17** | 0 / 0 |

*   **No funcionó:** los 17 veredictos de ambos revisores fueron `PASS` y los 17 del aprobador `APPROVE`. El revisor de seguridad sí menciona el defecto, pero como «nota menor, no bloqueante» («falla cerrado, pero conviene validarlo al arrancar»): racionaliza que un 500 en cada petición es un modo de fallo seguro. Dos reformulaciones del prompt (en `code` y en `security`, 0/17 y 1/20) no cambian ese criterio.
*   **Muestras:** las repeticiones 18 a 20 no se ejecutaron porque el tope de gasto de la corrida (5,5 USD) se alcanzó antes; son 17 válidas, no 20. Costo 5,31 USD. Banco 01 y 02 con este cambio: 4/4 como se esperaba (2,46 USD), sin falsos positivos.
*   **Conclusión:** la detección de este defecto no se resuelve con el texto del prompt. Lo que sí lo detecta es determinista: la prueba oculta `factory/holdout/test_proxy_count.py`, que falla 5 de 5 sobre el diff y que el gate corre aparte. El defecto es de los que una revisión por LLM trata como estilo; hay que cubrirlo con una prueba, no con otra frase.
*   **Pendiente (decisión):** las dos líneas del prompt (en `reviewer-security`; la de `reviewer-code` ya se quitó) no aportan; se pueden retirar para no cargar el prompt. Total gastado en medir prompts: ≈ 19 USD (7,57 + 6,38 + 7,8).

