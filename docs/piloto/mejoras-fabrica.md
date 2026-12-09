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
*   **Pendiente:** correr las 20 repeticiones antes y después del cambio 1 (≈ 7,7 USD; pide autorización de gasto).
