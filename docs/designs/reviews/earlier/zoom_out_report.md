# Informe de Revisión Zoom Out (Etapa 5)

**Target:** `docs/designs/factory-trustworthy.md` (847 líneas, archivo completo)

## Estado de los revisores

| Revisor | Estado |
| --- | --- |
| `egm-zoom-out` | completado |
| `egm-inventive-catalyst` | completado |

Resumen: 1 Blocker, 11 Major (8 zoom-out, 3 catalyst), 6 Nit (4 zoom-out, 2 catalyst).

---

## egm-zoom-out

Veredicto: aprobado con cambios. Contexto suficiente (objetivo, porqué y cuatro problemas raíz claros). Reuso verificado: `factory_lock` en `job.py` (línea 112), `SCRIPT_OWNED` en `job.py` (29) y `guard.py` (26), `prices_usd_per_1m_tokens` en `config.json` (40), `detect()` en `detect.py` (79).

### 1. Alcance: G7 (banco) y G9 (modo local) fuera del problema - Blocker
* **Líneas:** 22, 668, 410-425, 559-563, 374
* **Cita:** "Las piezas G7 (banco) y G9 (modo local) no responden a ninguno de los cuatro problemas de 'The Problem'"
* **Descripción:** el propio documento admite que dos de las nueve piezas son especulativas respecto del problema raíz. La mitad del plan es banco (capas 0, 1 y 2, tareas doradas, repo de ejemplo). El modo local reescribe `do_merge` con `update-ref`, `merge_retries` y casos de WSL, un cambio de comportamiento que rompe historial (línea 374). La alternativa R justifica el documento único "por decisión del dueño", que es autoridad y no simplicidad. `init` universal (G8) tampoco resuelve un problema de seguridad directo; la parte de superficies sí (línea 562).
* **Recomendación:** mover G9 y G7 capas 1 y 2 a documentos propios. Dejar aquí el PR 0 y `bench/test_guard.py`.

### 2. Libro central `spend.jsonl` más `costs.jsonl` - Major
* **Líneas:** 251-252, 487-497, 447, 628
* **Cita:** "Si el proceso muere entre las dos escrituras, el libro subcuenta"
* **Descripción:** doble contabilidad con archivo extra, `spend.lock`, comando `raise` y chequeo de divergencia en `doctor`, solo para topes de día y semana. La lectura inversa por crecimiento (línea 628) es optimización prematura.
* **Recomendación:** calcular día y semana recorriendo los `costs.jsonl` de los jobs y no borrar `jobs/`. Aplazar el libro.

### 3. Tres topes, estimación por spawn y `raise-budget --scope` - Major
* **Líneas:** 224, 257-266
* **Cita:** valores que "no salen de una medición"
* **Descripción:** ningún dato respalda día ni semana. Un tope por job más el de `run.py` cubre el riesgo. El `raise` global no reanuda a los demás (línea 263), semántica confusa. `prices_usd_per_1m_tokens` existe en `config.json` y no se menciona como reutilizable; la alternativa AA lo descarta sin decir si se elimina o se ignora.
* **Recomendación:** un tope por job y `resume` como único comando de reanudación; aclarar el destino de `prices_usd_per_1m_tokens`.

### 4. Subsistema de canario - Major
* **Líneas:** 87, 288-295, 541-545
* **Descripción:** mecanismo más caro del diseño (worktree temporal, corrida de control, corrida rota con edición de tres fuentes, `FACTORY_CANARY`, `canary.json` con hashes, estado `base_red`), solo para la condición 3 (conteo cero o desconocido). La línea 87 deja fuera `assert True` y `echo "5 passed"`, así que protege una evasión que el documento no persigue. Romper archivos con errores de sintaxis por lenguaje es heurístico.
* **Recomendación:** tratar `unknown` como gate vacía y que el dueño lo declare (p. ej. `commands.min_tests`).

### 5. Altura: pseudocódigo y detalle de implementación - Major
* **Líneas:** 744-761, 336-339, 276, 291, 700, 194, 816
* **Descripción:** pseudocódigo de shell de `fstep`, regex por runner, `go test -json` contando `"Action":"pass"`, cadenas de error de sintaxis (`def :`, `}}}(`, `func (`, `fn (`), firma `launch(sp, template, root, dry, safety)` y gramática de `shlex.shlex(..., punctuation_chars=True)`. La línea 194 afirma "el Plan Detallado no cita números de línea" pero la 816 cita la línea 4 de los perfiles.
* **Recomendación:** fijar interfaces y flujo de datos; el detalle va al PR o a pruebas.

### 6. `safety.py` como módulo nuevo para `DEFAULTS` y `file_lock` - Major
* **Líneas:** 227, 252, 692
* **Descripción:** `factory_lock` ya implementa el candado portable (`job.py` 112). La necesidad real es que `run.py` y `guard.py` lean los defaults (`DEFAULTS` y `get()`). `file_lock` con `timeout` y `LOCK_NB` solo existe por `spend.lock` (hallazgo 2) y la espera de 10 s (hallazgo 8).
* **Recomendación:** reducir el módulo si se elimina el libro.

### 7. Lista de Bash por rol con gramática propia - Major
* **Líneas:** 323, 335-354, 442, 499-503
* **Cita:** "no es un sandbox"
* **Descripción:** analizador de comandos con ocho reglas, cuyos bypasses el documento acepta. Solo el implementador tiene un permiso real (`bash factory/checks.sh --fast`); los otros cuatro roles solo leen git.
* **Recomendación:** denegar Bash a reviewer, intake, spec-writer y approver (entregarles el diff ya calculado) y permitir un único argv al implementador. Elimina comodines, reglas de `realpath` y lista de opciones de git.

### 8. Cambios a `factory_lock` y máquina de estados - Major
* **Líneas:** 261, 382, 396-398
* **Cita:** "ejecutar la gate sin sostenerlo queda como mejora futura"
* **Descripción:** espera de 10 s con pid y transiciones de `needs-human` a cinco etapas resuelven un síntoma sin corregir la causa. `parked_kind="lock"` con detección de ciclos (397) es lógica fina para un caso raro.
* **Recomendación:** regla simple para `done` (jobs no terminales con `parked_reason` y sin spawns, entonces no `done`); dejar el ciclo de locks para cuando ocurra.

### 9. Dependencia externa sin resolver (PR 0) - Major
* **Líneas:** 17, 97-104
* **Cita:** "depende de que el PR 0 confirme"
* **Descripción:** el diseño del guard y de los PR 1 a 6 se escribe antes de conocer la respuesta; si falla se "revisa la sección 5".
* **Recomendación:** ejecutar el PR 0 antes de cerrar el diseño y registrar el resultado.

### 10. Estimación `unmeasured_usd_per_spawn` y tope de oleada - Major
* **Líneas:** 99, 250, 255, 439-440
* **Descripción:** 1.0 USD fijo sin medición; el tope no se evalúa dentro de una oleada, por lo que el encabezado de la garantía 2 ("un job no gasta más que un tope conocido") sobrepromete. Si `--max-budget-usd` (línea 99) existe, el estimador y la lógica de oleadas pierden casi toda su razón de ser.
* **Recomendación:** verificar `--max-budget-usd` en el PR 0 y ajustar el encabezado de la garantía.

### 11. Densidad de alternativas - Nit
* **Líneas:** 453-617
* **Descripción:** 27 alternativas (A a AA); varias son decisiones menores (K, L, P, Q, V, W, X, Y, Z, AA).
* **Recomendación:** agrupar en tabla o mover a notas de PR.

### 12. Redundancia de configuración - Nit
* **Líneas:** 198-229, 343
* **Descripción:** `bash_allow` vacío "por brevedad" y repetido completo en 343; `scrub_env` vacío por defecto con la recomendación aparte.

### 13. Reformateo incidental de `config.json` - Nit
* **Líneas:** 406, 432
* **Descripción:** `init --write` reformatea con sangría de 2 espacios; diff ruidoso que no resuelve ningún problema del documento.

### 14. Coherencia interna - Nit
* **Líneas:** 4, 36, 183, 651, 734
* **Descripción:** el PR 0 aparece como "0 y 9" sin explicación; el PR 3 depende de transiciones de la máquina de estados que la tabla lista solo como `config.json (transiciones, topes)`; el orden de secciones sitúa "Detailed Implementation Plan" (651) después de Alternatives y NFR.

---

## egm-inventive-catalyst

Nota del revisor: no leyó los archivos de GoldfishContext; los puntos 1 a 3 asumen sin comprobar que `make_spawn`, `factory_lock` y los hooks se comportan como el documento los describe.

### C1. Hueco de gasto en oleadas paralelas aceptado como inevitable - Major
* **Ámbito:** Sección 1 (límites documentados), Sección 2, tabla de Riesgos. Líneas 255, 439, 640, 99.
* **Cita:** L255 "el tope solo se evalúa entre spawns; una oleada paralela puede pasarse"; L439 "El tope de gasto se pasa dentro de una oleada paralela … Aceptado".
* **Falso compromiso:** garantía de gasto frente a ejecución paralela desatendida, justo el caso objetivo. `make_spawn` ya corre bajo `factory_lock`, conoce `spawns[key]` y tiene `unmeasured_usd_per_spawn`.
* **Resolución (Preliminary Action):** `budget_check` suma la estimación de cada spawn emitido sin línea en `costs.jsonl`; la oleada queda limitada a `floor(restante / estimación)` spawns. Para claude, `--max-budget-usd` acota el spawn individual.
* **Pasivos:** sobre-reserva, reservas huérfanas si `run.py` muere (necesita expiración por `spawn_timeout_sec` o reconciliación), más estado derivado.

### C2. Concurrencia frente a capacidad de respuesta del dueño - Major
* **Ámbito:** Sección 7 (`factory_lock`), Future Improvements. Línea 398.
* **Cita:** "`factory_lock` hoy se mantiene durante todo `tick-all`, incluidos gates de hasta 1800 s … No se cambia dónde se toma el lock".
* **Falso compromiso:** durante una gate de hasta 30 min, `approve`, `raise-budget`, `resume` y `reject` fallan tras 10 s, contra CUJ 2 y CUJ 4. Se trata el mensaje de error y no la causa.
* **Resolución (Segmentation + Intermediary):** ejecutar la gate fuera del lock con lease por job (`gate_started_at` y pid ya se escriben) y tomar el lock global solo para el commit de estado. Alternativa menor: lock por job (`jobs/<id>/.lock`) para comandos humanos y `factory_lock` solo para `tick-all` y `alloc_slot`.
* **Pasivos:** revalidar estado al volver, leases vencidos o pid muerto, orden de locks más delicado, flock poco fiable en `/mnt/c`.

### C3. "Fallar cerrado" frente a "no romper la sesión del dueño" - Major
* **Ámbito:** G5, Sección 5 (Identidad), PR 0 a PR 1. Líneas 17, 327, 331.
* **Cita:** L327 "Sin ninguna de las dos señales, el guard actúa como una sesión no identificada"; L331 "un error interno sigue terminando en exit 0".
* **Falso compromiso:** si `FACTORY_AGENT` o `agent_type` no llegan al hook, la protección se desactiva en silencio (falla abierta), lo que vuelve condicional la garantía 3.
* **Resolución (Extraction):** `run.py` inyecta el hook solo en los spawns con `claude --settings <archivo-de-spawn>` apuntando a `guard.py --factory-spawn`; la presencia del hook es la identidad y el guard falla cerrado sin condiciones. La sesión del dueño conserva solo el hook actual de archivos de estado. Elimina dos preguntas abiertas del PR 0. Verificar si `--settings` se fusiona o reemplaza `.claude/settings.json`.
* **Pasivos:** un archivo de settings más por spawn, dependencia de un flag de la CLI, dos rutas de registro del guard; los harnesses sin hook no cambian.

### C4. `scrub_env` opcional y vacío por defecto - Nit
* **Ámbito:** líneas 229, 313, 323, 358, 443.
* **Cita:** "Vacía por defecto; se recomienda `["GH_TOKEN", "GITHUB_TOKEN", "SSH_AUTH_SOCK"]`".
* **Falso compromiso:** es la única defensa contra `git push` autenticado desde código del repo y la precondición de `autonomous` (L313) no la exige.
* **Resolución (Preliminary Action):** lista recomendada como valor por defecto, o precondición de `autonomous` en `doctor --check autonomy`.
* **Pasivos:** rompe tests que necesitan red autenticada o `gh`; el dueño debe vaciar la lista explícitamente.

### C5. Dos `run.py` simultáneos "No soportado" - Nit
* **Ámbito:** líneas 449, 646.
* **Falso compromiso:** `safety.file_lock(path, timeout)` se crea en el PR 1; el "pidfile con candado exclusivo" aplazado equivale a tomar `factory/run.lock` al arrancar `run.py`, pocas líneas en el PR 2.
* **Resolución (Self-Service):** `run.py` toma `file_lock("factory/run.lock", timeout=0)` y sale con mensaje claro si no lo obtiene.
* **Pasivos:** lock obsoleto en `/mnt/c` bajo WSL; si es global bloquea ejecuciones legítimas sobre repos distintos.

---

## Failed Reviewers

Ninguno.
