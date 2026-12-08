> Brief de brainstorm (2026-12-04). El diseño final `../../fabrica-uso-real-riesgo-bajo.md` prevalece donde difieran: diff en el prompt con tope `review.diff_max_lines` (no en archivo), quinta condición de «riesgo bajo» (`policy.low_risk_max_files`) y archivos sin clasificar con aprobación humana.

# Concepts Brief: Fábrica lista para uso real de riesgo bajo

**Modo:** BRAINSTORM. **Proyecto piloto:** ProyectoIS.
**Código verificado:** repo raíz de la fábrica (`factory/bin/guard.py`, `safety.py`, `job.py`, `config.json`, `software_factory/cli.py`, `bench/`).

## Estado de reviewers

| Reviewer | Estado |
| --- | --- |
| `egm-design` | completed |
| `egm-codebase-details` | completed |
| `egm-zoom-out` | completed |
| `egm-comprehension` | completed |
| `egm-implementation-readiness` | completed |
| `egm-structural` | completed |
| `egm-inventive-catalyst` | completed |

Límites declarados: ningún reviewer leyó los `guard.log` del piloto (no están en la evidencia ni en esta máquina). `docs/designs/piloto-real.md` no existe en esta rama. Un reviewer (codebase-details) no encontró `safety.quota_patterns` en el checkout leído; puede estar desactualizado respecto del SHA `c71ecf7` citado en `cierre.md`.

## 1. Correcciones a la hipótesis (acuerdo de los 7 reviewers)

1. **El guard ya permite `git diff` a reviewer y approver.** Lista por rol en `factory/bin/safety.py:17-31` y `factory/config.json:327-357` (`safety.guard.bash_allow`). Se evalúa en `guard.py:173-194` (`bash_issue`) y `guard.py:144-153` (`match_allow`). Abrir la lista no cambia nada.
2. **Lo que deniega es la forma del comando**, no la lista:
   - `shell_issue` (`guard.py:112-141`) rechaza `| ; & < > ( ) $`, backticks y saltos de línea.
   - `match_allow` exige `git <verbo>` en las posiciones 0 y 1, así que `git -C ruta diff` y `git --no-pager diff` no coinciden.
   - `GIT_OPTS` (`guard.py:50-55`): `diff` solo admite `--stat --name-only --name-status --cached --staged --no-color --`. Quedan fuera `-U<n>`, `-p`, `--unified`.
   - `arg_issue` (`guard.py:156-170`) valida rutas contra worktree y carpeta del job.
3. **Los agentes reciben "audita `git diff <base>...HEAD`"** (`job.py:1483`, `agents/*/reviewer-*.md`) sin la advertencia de que `-C`, tuberías y opciones libres se deniegan. Probablemente improvisan comandos rechazados. No confirmado: falta `guard.log`.
4. **El tope de 2 USD no viene del código.** Default `per_job_usd: 5` (`safety.py:23`, `config.json:322`). El 2 salió de la config de ProyectoIS. Con 5, `local-5` (3,417 USD) no habría saltado. Aun así, el tope es blando: `budget_check` (`job.py:1211-1220`) corre solo antes de cada spawn.
5. **`resolve_base_ref` ya tiene una rama sin remoto, pero no mira el modo.** `job.py:805-811` usa `<remote>/<base>` si `has_remote()` (`job.py:801-802`), y hace `git fetch` con `check=True`. `base_ref()` (`job.py:422-424`) sí distingue `is_github()`. Llamadores que usan la versión sin modo: `job.py:816`, `838`, `2116` (el merge local en `1599-1603` ya lo evita). Cambio mínimo propuesto: `if is_github() and has_remote():`.
6. **El instalador solo añade líneas.** `software_factory/cli.py:24` (`GITIGNORE`) y `cli.py:229-230` (`ensure_lines`). `job doctor` (`job.py:2217-2222`) ya usa `git check-ignore`, pero solo sobre `factory/jobs/`, `.worktrees/` y `factory/config.json`. No cubre `.claude/settings.json` (el hook), `.claude/agents/*.md` ni `.agents/`, que fueron los que `*.json` y `*.md` dejaron fuera en el piloto.

## 2. Contradicciones inventivas y resoluciones

| # | Contradicción | Resolución sugerida | Trade-off |
| --- | --- | --- | --- |
| C1 | El revisor debe ver el diff vs. el guard debe negar shell. | Extracción/intermediario: el orquestador calcula el diff contra `base_ref` y lo inyecta en el prompt (`job.py:1483`; el diff ya se calcula en `job.py:443-444`, `473-479`) o lo escribe en un archivo de solo lectura que el agente lee con `Read`. El guard no se toca. | Tamaño del prompt: hace falta tope con aviso explícito de recorte (no truncado silencioso). Cambiar el texto "audita `git diff`" en los 5 conjuntos de `agents/`. |
| C2 | Tope bajo protege gasto vs. job legítimo caro. | Para riesgo bajo, un valor de config alcanza (jobs limpios costaron 0,64-0,79 USD). Mapa `per_job_usd_by_risk` solo si la medición lo exige. Si se hace: resolver el tope en `spend_report` (`job.py:1168-1205`), con la superficie ganando sobre el riesgo declarado (`job.py:415-419`). | Código nuevo y calibración con pocos datos. Consumidores que asumen un número: `job.py:2248-2249`, `run.py:123`. |
| C3 | Revisión adversarial vs. costo de otro spawn. | Condicional: no construir hasta medir (a). Si hace falta, una línea en el prompt del revisor (entradas vacías, nulas, no numéricas), no un agente nuevo. | `local-5` es superficie protegida y queda fuera del alcance de riesgo bajo: riesgo de sobreajustar la revisión a un caso. |
| C4 | Instalador que no sobrescribe vs. garantizar versionado. | Avisar con `git check-ignore` sobre la lista de archivos instalados, sin escribir `.gitignore` (el README promete no tocarlo). Mismo chequeo en `job doctor`. | Un aviso se ignora; comprehension propone error con `--force`. Decisión abierta. |
| C5 | Dos funciones responden "contra qué base". | Unificar el criterio con `is_github()`. | Quien usaba modo local con `origin/main` deja de mezclar esa rama; documentarlo. |

## 3. Patrones sugeridos

- **Diff inyectado con tope y aviso de recorte** en lugar de ampliar `GIT_OPTS`. Si el diff no cabe, entregar `--stat` y la lista de archivos, o estacionar el job.
- **Si se amplía el guard igual:** solo `-p`, `--patch`, `-U\d+`, `-\d+`, con casos en `bench/test_guard.py` y `bench/guard_cases.json`. Nunca `--ext-diff`, `--output=`, `-C`. Una config instalada con `bash_allow` propio no hereda cambios de DEFAULTS (ProyectoIS lo tiene copiado), así que habría que actualizarla a mano.
- **Una sola función para resolver el tope** que usen `spend_report`, `doctor` y `run.py`.
- **Observabilidad previa a medir:** `job summary`/`doctor` informa denegaciones del guard por job y por regla (`guard.log` registra `rule` e `input`, `guard.py:68-79`, pero nadie lo agrega). Registrar "diff visto: sí/no" por revisión. Indicar de dónde viene el tope (default, por riesgo, `budget_extra_usd`) en el mensaje de estacionamiento.
- **Lista de comprobación en `doctor`:** casi todos los fallos del piloto son de configuración (gitignore, remoto, tope, `pytest` global).

## 4. Riesgos

| Severidad | Riesgo |
| --- | --- |
| Blocker | **"Riesgo bajo" y "superficie protegida" no tienen una definición única ni regla comprobable.** Hay tres significados en el código: `protected_paths` (`config.json:61-70`, archivos de la fábrica), `surfaces.*` (`config.json:76-152`, ligadas a revisores) y "seguridad, límites de tasa, autenticación" del cierre (`rate_limit` no existe como superficie). Las rutas de `surfaces` son `src/auth/`, `src/billing/`; ProyectoIS usa `app/`, así que un cambio de seguridad puede clasificarse como riesgo bajo. Un reviewer (comprehension) no leyó la config de ProyectoIS; verificar. |
| Major | Actuar sobre (a) sin leer los `guard.log` del piloto: se puede ampliar la superficie del guard sin arreglar la causa. |
| Major | **La verificación por repetición tiene poca potencia.** El piloto usó n=2 y los issues 3 y 5 divergieron (`cierre.md:36`). Costo: ~3,4 USD por corrida de `local-5`; 5 repeticiones antes y 5 después son ~34 USD frente a un tope diario de 25 USD (`safety.py:23`). Falta fijar N y umbral antes de medir, y una línea base con la fábrica actual. |
| Major | Atribución: si (a) y (b) se aplican juntas, no se sabe cuál arregló `local-5`. Aplicar (a), medir, y solo entonces (b). |
| Major | El tope por job es blando: un spawn caro lo excede (`local-5` cerró en 3,417 con tope 2). Alternativa: `--max-budget-usd` al lanzar (el bench detecta si existe, `bench/smoke_harness.py:54, 82`). Mantener tope por job < diario < semanal con un chequeo en `doctor`. |
| Major | `github-5` cuenta como limpio con asterisco (no entregó el arreglo) y la puntuación del cierre no fue ciega (`cierre.md:5`). El "2 de 4" depende de ese criterio. |
| Menor | `safety.quota_patterns` vacío: un límite real de Pro se trata como fallo genérico y puede reintentar. Mientras no haya mensaje real, estacionar tras el primer fallo no clasificado. No encontrado en el checkout leído; confirmar SHA. |
| Menor | El diff inyectado es texto no confiable en el prompt; indicar que es dato (`guardrails.label_trust_boundary`, `config.json:73`, no revisado a fondo). |
| Menor | Solo Claude Code aplica el guard en tiempo real; "uso real" debería nombrar el harness. |
| Menor | Sin protección de rama en ProyectoIS (`README.md:94` del piloto): un `base_branch` mal puesto llega a `main`. |

## 5. Divergencias entre reviewers

- **Tope por riesgo:** zoom-out y readiness proponen no construirlo (basta alinear la config con el default de 5); design, structural y inventive proponen una tabla por riesgo. Resolución recomendada: no construir hasta que aparezca un job legítimo de riesgo bajo que supere el tope.
- **Aviso vs. error en el instalador:** comprehension prefiere error con `--force`; los demás, aviso. Decisión del usuario.
- **Dónde poner el diff:** prompt (mayoría) vs. archivo `diff.patch` de solo lectura (inventive). Equivalentes en seguridad; el prompt es el cambio más corto.
- **`resolve_base_ref`:** zoom-out y design sospechan que el fallo real está en otro punto y piden reproducirlo; codebase-details, structural, readiness e inventive señalan la incoherencia con `base_ref()` como defecto concreto. Primero reproducir con una prueba en un repo con `origin` pero sin la rama base.

## 6. Orden de ejecución sugerido

1. Leer los `guard.log` de las diez pasadas y clasificar denegaciones por `rule`. Sin código. Decide entre inyectar el diff y ampliar `GIT_OPTS`.
2. Fijar definiciones: "riesgo bajo" como regla comprobable (rutas declaradas por proyecto, tope de archivos y líneas) y una sola definición de "superficie protegida". Revisar si `surfaces` de ProyectoIS cubre `app/`.
3. Fijar N y umbral de aceptación y medir la línea base con la fábrica actual (tarea dorada 06 en `bench/golden/` con el mismo defecto, o repetición en ProyectoIS). `bench/run.py --runs N` ya repite, pero hoy solo juzga estado final y archivos tocados: una tarea dorada requeriría una clave de juez nueva.
4. `resolve_base_ref` (`is_github() and has_remote()`) con prueba en `factory/tests/test_factory.py` (repo con `origin` sin rama base). Si la prueba no falla, descartar.
5. Aviso de `.gitignore` en el instalador y en `job doctor`, con prueba en `tests/test_installer.py` (`*.json`, `*.md`).
6. (a): diff inyectado en revisor y aprobador, con tope de tamaño y aviso de recorte; actualizar el texto de los perfiles en `agents/*`. Repetir la medida del paso 3.
7. (b) solo si el paso 6 no baja la tasa de pasadas fallidas.
8. Tope por job: alinear la config del piloto con el default; tabla por riesgo solo si la medición lo exige.
9. Escribir el protocolo del siguiente piloto: cuota Pro (mensaje real para `safety.quota_patterns`), divergencia entre pasadas, suite real de ProyectoIS (4 tests), glosario (G3-G6, pasada, ronda, spawn, `local-5`).

## 7. Ideal Final Result

Un job de riesgo bajo (tests, docs, cambios pequeños en rutas que el proyecto declara, fuera de seguridad, límites de tasa y autenticación) llega a `merged` sin intervención extra. Revisores y aprobador reciben el mismo diff, calculado contra la base del modo, o un aviso explícito de recorte, y no dependen de comandos de git que el guard pueda negar; el guard conserva su lista cerrada. `guard.log` no muestra denegaciones de `git diff`, y `doctor` las resume. El tope por job no corta un job legítimo de riesgo bajo y nunca excede el diario. En modo local la base de comparación es la misma para todos y no requiere red. El instalador y `doctor` listan los archivos de la fábrica que el `.gitignore` excluye, sin modificarlo. Una repetición de `local-5` con N y umbral fijados antes de medir, comparada con una línea base, muestra que el defecto de `TRUSTED_PROXY_COUNT` ya no pasa la revisión. Cuota Pro, divergencia entre pasadas y suite real quedan como protocolo escrito del siguiente piloto. Las superficies protegidas siguen exigiendo aprobación humana: este alcance no las automatiza.

## 8. Decisiones del autor (2026-12-04)

- **Instalador:** error, no solo aviso, cuando el `.gitignore` excluye archivos de la fábrica; se salta con `--force`. `job doctor` también lo reporta.
- **Tope por job:** alinear la config de ProyectoIS con el valor por defecto de 5 USD. Sin mapa por riesgo hasta que la medición lo pida.
- **Paso 1 (guard.log):** el autor da acceso, pero `~/piloto/ProyectoIS` no existe en esta máquina (WSL de esta sesión). Los `guard.log` encontrados son de `docs/resultados-de-ejecucion/` (banco), no del piloto. **Pendiente:** ruta real del clon del piloto, o copiar los `guard.log` de las 10 pasadas.
- **Guard (hipótesis a):** solo revisores y aprobadores; la vía preferida es inyectar el diff en el prompt, no ampliar la lista del guard.

## 9. Paso 2: «riesgo bajo» y «superficie protegida» como reglas comprobables

**Hallazgo (verificado en `job.py:368-418` y `config.json:61-210`).** Los tres significados no compiten: miden cosas distintas.

| Concepto | Qué protege | Dónde |
|---|---|---|
| `protected_paths` | La propia fábrica (`factory/`, `.claude/`, `.agents/`...). Los agentes no pueden editarla. No es seguridad del producto. | `config.json:61`, `guard.py:328` |
| `surfaces.<nombre>.paths` | Clasifica el diff por ruta. `surface_risk_floor` sube el riesgo (auth/payments → high) y `human_approval.surfaces` exige aprobación humana. | `config.json:76,190-210`, `job.py:399-413` |
| `risk` | Lo declara intake y las superficies solo lo suben (`compute_route`). | `job.py:368` |

`observed_surfaces()` ya clasifica por los archivos reales del diff, no por lo que declare intake, y `human_required` lo usa. **El hueco no está en el código sino en la config del proyecto:** las rutas de `surfaces` son las de la plantilla (`src/api/`, `src/auth/`...) y ProyectoIS usa `app/`. Un `security.py` en `app/` no coincide con ninguna superficie, queda en riesgo bajo y no exige aprobación por superficie.

**Regla propuesta (una sola definición).** Un job es «de riesgo bajo apto para uso real» si cumple las cuatro:
1. `risk` efectivo = `low` tras `compute_route`.
2. Ni las superficies declaradas ni las observadas en el diff incluyen `auth`, `payments`, `infra` ni `data`.
3. Todo archivo del diff está bajo una ruta cubierta por alguna superficie del proyecto, o bajo `tests/` o `docs/`. Un archivo que no coincide con nada **no** es bajo riesgo: es «sin clasificar» y exige aprobación humana.
4. Ningún archivo del diff está en `protected_paths`.

**Cambios mínimos (sin abstracciones nuevas):**
- **Config de ProyectoIS:** mapear `app/...` a las superficies reales (auth, límites de tasa, config de entorno). Es lo que cierra el hueco.
- **Una comprobación en `job doctor`** (`--check surfaces`): lista los archivos del repo cuyo nombre contenga `auth`, `security`, `token`, `password`, `secret`, `limiter`, `rate`, `proxy` o `.env` y que no estén bajo ninguna superficie con piso `high`/`medium`. Es solo una lista de nombres, sin análisis de código. Error si hay alguno, igual que el instalador. Prueba: un repo de fixture con `app/security.py` sin superficie debe fallar.
- **Condición 3 en `human_required`:** un archivo sin clasificar fuerza aprobación humana. Prueba en `tests/` con un diff que toca `app/security.py` sin superficie.

**Límites conocidos.** La lista de palabras no detecta un nombre engañoso (`app/utils.py` con lógica de auth). Para el uso real de bajo riesgo la defensa es la condición 3 (todo lo no clasificado pasa por una persona), no la lista.

## 10. Paso 3: N, umbral y línea base

**Qué se mide.** Una sola métrica de resultado y una de proceso:
- **Resultado:** ¿una pasada `local-5` deja pasar el defecto? Se define como código: una prueba oculta (`factory/holdout/`, ya existente y hoy vacía en ProyectoIS) que fija `TRUSTED_PROXY_COUNT` vacío e inválido y hace una petición con límite de tasa; falla si la petición lanza `ValueError`. Ejecutable, no depende de un revisor.
- **Proceso:** número de denegaciones del guard a revisores y aprobadores por job. Se mide en la línea base nueva, porque el `guard.log` del piloto se borró.

**Diseño (fijado antes de medir).**
- **Línea base:** N = 5 pasadas de `local-5` con la fábrica en `c71ecf7`, con texto del issue idéntico. Coste ≈ 5 × 3,4 = 17 USD (equivalente en API), dentro del tope diario de 25 USD si se hace en un día.
- **La línea base debe reproducir el defecto.** Si menos de 2 de 5 lo dejan pasar, el defecto de `local-5` fue mala suerte y la repetición no sirve para medir (a). En ese caso hay que cambiar de caso de prueba, no de fábrica.
- **Después de aplicar (a) (diff inyectado):** N = 5 pasadas, otras 17 USD, otro día.
- **Umbral de éxito:** el defecto pasa en ≤ 1 de 5 **y** las denegaciones del guard a revisores/aprobadores bajan a ≤ 1 por job.
- **Cómo leerlo.** Con n = 5, 4/5 contra 1/5 no es significativo estadísticamente (p ≈ 0,2). Es una señal de continuar o no, no una prueba. La métrica de proceso (denegaciones) es determinista y sí discrimina con n pequeño, así que pesa más.
- **Paso 7 (revisión adversarial) solo si:** (a) cumple la métrica de proceso pero el defecto sigue pasando en ≥ 2 de 5.

**Bloqueante práctico.** No existe `~/piloto/ProyectoIS` en esta máquina. Antes de la línea base hay que recrear el clon, la rama `piloto/base`, el tag, el `checks.sh` ajustado y la prueba oculta. Es trabajo previo, no parte de las 8 mejoras. Además el consumo de la ventana de Pro de 10 pasadas no está medido; comprobar `/usage` antes de empezar.
