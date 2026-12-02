# Informe de revisión Zoom Out (Etapa 5)

**Objetivo:** `docs/designs/factory-trustworthy.md` (archivo completo)

## Estado de revisores

| Revisor | Estado |
| --- | --- |
| `egm-zoom-out` | completed |
| `egm-inventive-catalyst` | completed |

## egm-zoom-out

Veredicto: NO listo. El contexto es suficiente (Overview y Problem dejan claro el objetivo), pero el diseño tiene exceso de alcance y parte está a una altitud demasiado detallada. Las referencias de línea de job.py (`run_checks` 726, `run_gate` 801, `make_spawn` 888, `park_human` 928, `tick` 984, `do_merge` 1228, `cmd_approve` 1386) y run.py:65 (`subprocess.run` sin timeout) son exactas. guard.py tiene `agent_type` en la línea 72.

### 1. Alcance: un documento cubre 9 objetivos, 16 grupos de archivos y unos 10 PRs - Severity: Blocker
* **Ámbito:** L44-54, L393-520
* G9 (merge local fast-forward, `review.md`, `update-ref` entre WSL y Windows) no está entre los cuatro fallos de "The Problem"; L72 lista su comportamiento como pregunta abierta.
* G8 (`init` universal, enumeración de monorepo, `.bak`, detección de remoto github) se relaciona poco con los fallos; L78 admite que se diseña antes de tener datos.
* G7 (`bench/` con 3 capas) es sobre todo herramienta de verificación.
* La Alternativa R rechaza dividir, pero las piezas 0-6 entregan la garantía declarada por sí solas.
* Recomendación: recortar a G1-G6 más un bench mínimo (casos del guard y 1 llamada real a claude). Mover G8 y G9 a docs propios tras el ítem 0.

### 2. G1 socava su propia garantía - Severity: Blocker
* **Ámbito:** L177, L183-184
* Un conteo de tests `unknown` pasa el gate; cualquier runner fuera de la tabla de 5 entradas, y `fstep test true`, se tratan como no vacíos.
* El Overview promete "no merge without a gate that has proven it can fail"; el diseño solo detecta "no step reported", "template marker" y "count == 0" en runners conocidos. El marcador se vence con una edición manual.
* `autonomous` (L189) desactiva `human_required`; la única barrera es este gate parcial.
* Arreglo simple: tratar `unknown` como vacuo y aparcar (fail closed); eliminar la tabla por runner a favor de un chequeo tipo exit-code-5 o exigir `min_tests`/`runner` explícito por repo. La Alternativa O (rechazada, L337-341) es la más simple y su contra es el mismo hueco que deja `unknown`.

### 3. Parser de allowlist Bash en el guard - Severity: Major
* **Ámbito:** L199, L443, L476
* Es el mayor parser de seguridad a medida (segmentación, rechazo de `` ` ``, `$(`, `<(`, redirecciones, resolución de rutas, patrones por rol). La Alternativa I se rechazó por "unverified", pero el smoke test de una llamada podría verificarla.
* Opciones más baratas: conjunto fijo de comandos vía `factory/bin/job` o `checks.sh`, denegar Bash en roles review/spec; o `permissions.deny/allow` del harness y guard.py solo para Write/Edit.
* Reutilizar `norm` y `under` (guard.py L38, L45); revisar si `revert_paths` en job.py ya cubre la comprobación posterior.

### 4. Maquinaria de presupuesto mayor que la necesidad - Severity: Major
* **Ámbito:** L164-171, L427
* Segundo ledger (`spend.jsonl`), ventanas semanales UTC, lock de hilo, lectura inversa, `--scope job|day|week`, `parked_from` y 5 transiciones nuevas a `needs-human`.
* Los raises de día/semana no reanudan jobs: cada job necesita `raise-budget <id> 0` manual (L169), una trampa de UX creada por el diseño.
* Para v1: tope por job y por día sumando `costs.jsonl` (Alternativa F); quitar semana y `--scope`. Reanudar con `feedback` o una transición estrecha (L319-323 merece reevaluarse).
* Los spawns no medidos no cuentan (L166): en 4 de 5 harnesses no hay tope efectivo, contra el Overview "no gasta más que un tope conocido". Restringir/declarar o estimar de forma conservadora.

### 5. Caídas de altitud (maleza) - Severity: Major
* **Ámbito:** L410-520, Technical Plan §1, §3, §6, L478-485
* El "Detailed Implementation Plan" lleva números de línea, nombres de función, detalles de thread-lock, `taskkill /F /T /PID`, `os.killpg`, `start_new_session`, cadencia de heartbeat y secuencias `update-ref`. También "20 últimas líneas stderr", tabla de patrones jest, "reintentos tres veces".
* Pertenece a los PRs; en el doc dejar interfaces, ficheros de datos y propiedad.

### 6. Preguntas abiertas condicionan un diseño ya comprometido - Severity: Major
* **Ámbito:** L71-78 vs L158, L196, L240
* `FACTORY_AGENT` por herencia de env y `agent_type` son la base de la identidad del guard; `--max-budget-usd` podría sustituir buena parte de la lógica de presupuesto; si `drive()` evita `run.py` se invalida la cobertura de costes.
* Hacer primero el ítem 0 (L397) y revisar §1, §2 y §5 con datos. Mantener L137-138 (autonomous requiere `safety`).

### 7. Redefinición de `done` y stuck - Severity: Major
* **Ámbito:** L219-224, L435
* Análisis transitivo del dueño del lock, `run_max_idle_sec`, umbral `stuck_minutes`, `parked_kind="error"` sin transición y timeout de lock en 4 comandos: 5 mecanismos de diagnóstico.
* Arreglo raíz: `done` solo si ningún job es no terminal fuera de `needs-human`/`needs-info`; conservar `job why` como único comando nuevo; omitir `status --stuck` y el análisis transitivo hasta ver un atasco real (el doc admite que el bug "salió de leer el código, no de ejecutarlo", L223).

### 8. G6 y G9 cargan `do_merge` - Severity: Major
* **Ámbito:** L192, L209-215
* La aprobación ligada al sha es la corrección de raíz de "approve diff A, merge diff B" (L24): conservar. Descartar la reescritura ff-only/`update-ref`, que además cambia la linealidad del historial (L214, cambio incompatible).

### 9. Dispersión de configuración - Severity: Nit
* **Ámbito:** L123-135, L139
* `policy.autonomy` y bloque `safety` de 7 claves con `bash_allow` por rol. Considerar constantes para `run_max_idle_sec`, `stuck_minutes`, `spawn_timeout_sec`; el doc admite que no están medidas.

### 10. Consistencia del documento - Severity: Nit
* **Ámbito:** fecha, L180-181, Alternatives L/M/N/P/Q, L65, L202
* La fecha 2026-11-30 es posterior a la fecha de revisión. L180-181 repiten detalles de `count`/`unknown_counts`. Alternativas L, M, N, P, Q son historia de proceso; acortar. CUJ 1 promete "ninguno escribe fuera de su worktree", falso para los 4 harnesses sin hook: matizar.

Limitaciones: factory/config.json, claude-settings.fragment.json, cli.py y concepts_brief.md no se leyeron; las afirmaciones sobre ellos (p. ej. L168, `Bash(git:*)`) no están verificadas. job.py, run.py, guard.py y detect.py solo se comprobaron con Grep.

Mínimo v1 recomendado: ítem 0; guard fail-closed con deny por defecto en Write/Edit (G5 sin parser Bash); timeout de spawn y coste medido (G4, G3 solo por job y día); aprobación ligada a sha (G2); gate con `unknown` como vacuo (G1); fix de `done` más `job why` (G6). Diferir G7 salvo casos del guard y smoke de claude, G8 y G9.

## egm-inventive-catalyst

### 1. Tope de presupuesto: compromiso falso - Severity: Major
* **Ámbito:** `budget_check` en `make_spawn`, regla "no medido"
* Se aceptan dos límites: "a parallel wave may overshoot" y que los spawns no medidos no cuentan, así que en opencode, codex, antigravity y pi el tope nunca dispara, incluso en `supervised`.
* Resolución (Acción Preliminar + Amortiguación Previa): reservar un importe de peor caso en `spend.jsonl` antes de lanzar (`--max-budget-usd` o estimación con `prices_usd_per_1m_tokens`, hoy sin uso) y liquidar al salir. Para no medidos, tope proxy por número de spawns y segundos.
* Pasivos: reservas conservadoras aparcan jobs pronto; un crash deja reservas huérfanas (expiración/conciliación); deriva de precios; los proxies son toscos.

### 2. Detección de gate vacío - Severity: Major
* **Ámbito:** sección 3, G1, `fstep`
* G1 promete un gate que "has shown it can fail" pero solo comprueba que algo corrió. `unknown` pasa (`fstep test true`), y un repo solo con lint/typecheck queda bloqueado de `autonomous`. El canario (Alternativa C) se rechazó por coste por `doctor`, pero Future Improvements ya lo liga al hash de `checks.sh`, lo que elimina ese coste.
* Resolución (Acción Preliminar): ejecutar el canario una vez, cacheado por hash de `checks.sh` y base sha; romper algo trivial en un worktree temporal y exigir que el gate falle; guardar en `gate.json`. En `autonomous`, `unknown` es vacuo salvo canario aprobado para ese hash. Da camino a autonomía a repos solo-lint.
* Pasivos: la mutación genérica puede no tocar código cubierto; rerun al cambiar `checks.sh`; un worktree y una ejecución extra en `doctor`.

### 3. Cobertura del guard - Severity: Major
* **Ámbito:** sección 5, Non-Goals, Alternativas H/I/M
* Defensa Bash por allowlist con parsing de shell (<100 ms, cubrir `bash -c`, `$()`, symlinks, `..`) y 4 de 5 harnesses sin garantía (`git push`, `rm -rf` fuera del worktree posibles).
* Resolución (Extracción en `launch()` de `run.py`): sandbox a nivel SO (bubblewrap, contenedor, sandbox-exec) con solo worktree y carpeta del job escribibles, checkout de solo lectura y credenciales de push/token `gh` retirados del entorno hijo. Quitar credenciales por sí solo ya elimina `git push` en todos los harnesses.
* Pasivos: Windows sin equivalente y `/mnt/c` en WSL incómodo; mayor coste de montaje; acciones legítimas que requieren red/toolchain deben permitirse; en Windows el guard sigue siendo la única capa.

### 4. El aparcado por presupuesto no se reanuda solo - Severity: Major
* **Ámbito:** sección 2, scopes day/week, `raise-budget <id> 0`
* Al saltar el tope diario/semanal todos los jobs se aparcan y requieren reanudación manual aunque la ventana se reinicie sola (medianoche UTC o lunes). Con tope a las 23:00 la cola queda inactiva hasta que vuelve un humano.
* Resolución (Autoservicio): `parked_scope` registra el tope; un paso de conciliación en `tick` re-ejecuta `budget_check` para jobs aparcados por `day`/`week` y reanuda a `parked_from`. Scope per-job sigue solo humano.
* Pasivos: el gasto máximo pasa a tope por número de ventanas; riesgo de flapping; requiere flag `safety.budget.auto_resume` y visibilidad en `doctor`.

### 5. Aprobación ligada a sha con merges paralelos - Severity: Major
* **Ámbito:** secciones 4 y 6, CUJ 4, `human_approval.sha` vs `do_merge`
* Ligar al HEAD post-integración hace que cada merge hermano que mueve la base invalide la aprobación; con N jobs paralelos un job con puerta humana (auth, pagos) puede entrar en bucle de re-aprobación hasta 3 reintentos y aparcar aunque el diff sea semánticamente igual.
* Resolución (Segmentación + Intermediario): ligar la aprobación a la identidad del diff del job (`git patch-id` + conjunto de ficheros) y re-preguntar solo si cambia o hay conflicto; serializar `merging` con una cola única sobre `factory_lock`; los checks se re-ejecutan sobre la nueva base.
* Pasivos: un patch idéntico en nueva base no es exactamente lo revisado (justificable solo porque los checks se re-ejecutan; declararlo); patch-id sensible a espacios; la cola añade latencia y un estado.

### 6. Lock retenido durante el gate - Severity: Nit
* **Ámbito:** sección 7, `factory_lock` sobre `tick-all`, espera de 10 s en comandos humanos
* Con gates de hasta 1800 s se serializan los jobs paralelos y `approve`/`raise-budget` fallan repetidamente; el timeout solo convierte el cuelgue en bucle de reintento.
* Resolución (Extracción): marcar el job como ejecutando gate (lease con expiración) bajo lock, liberar, ejecutar el gate sin lock y re-adquirir para confirmar el resultado.
* Pasivos: leases obsoletas tras crash requieren watchdog; dos escritores si la lógica falla; nuevos estados que probar.

Resto de trade-offs examinados con costes declarados; las alternativas A-R rechazadas no se reabren.
