# Agentic Software Factory

Fábrica de software agéntica para **Claude Code** y **OpenCode**: un issue entra, pasa por
intake → spec → implementadores → gate de checks → revisores → aprobador → merge, con estado,
reintentos, locks y rutas protegidas gestionados por scripts deterministas (Python stdlib), no por el LLM.

## Para agentes: instalar esta fábrica en un proyecto

Si eres un agente (Claude Code, Codex, OpenCode, Antigravity, Pi…) y el usuario te pidió instalar la fábrica, sigue esto. Es no interactivo: nunca pregunta nada.

1. **Requisitos:** el proyecto debe ser un repo git (si no lo es, pregunta al usuario antes de `git init`) y debe haber `uv` (`uv --version`). Sin uv: `pipx run --spec git+https://github.com/leviitta/agentic_software_factory software-factory …`, o clona este repo y usa `bash install.sh …`. Funciona igual en Linux, WSL y Windows (ver «Plataformas»).
2. **Elige el harness tú mismo:** el agente en el que estás corriendo (`claude`, `codex`, `opencode`, `antigravity` o `pi`). No uses el valor por defecto (`dual`). Pregunta solo si el usuario quiere más de uno (`--harness claude,codex`).
3. **Ensaya y luego instala** (`--json`: stdout es un único JSON, el log humano va a stderr):

   ```bash
   SF="uvx --from git+https://github.com/leviitta/agentic_software_factory software-factory"
   $SF install --harness <tu-harness> --dry-run --json   # no escribe nada
   $SF install --harness <tu-harness> --json
   ```
   Si el `.gitignore` del proyecto excluye archivos que instala la fábrica (por ejemplo `*.json` deja fuera `factory/config.json`), `install` termina con error antes de escribir nada y lista esos archivos; con `--force` instala igualmente y avisa. Un archivo ya rastreado por git no cuenta como excluido. `job doctor` repite la comprobación como **aviso** a partir de `.factory-backup/manifest.json` (que no se versiona: en un clon nuevo se omite).

   Respuesta: `{"ok": true, "action": "install", "changed": [...], "next_steps": [{"run": "...", "why": "..."}]}`. Con `ok: false` el campo `error` dice qué falló y **no queda nada a medias** (rollback automático): corrige la causa, no reintentes en bucle. Código de salida 0 = ok, 1 = error.
4. **Adapta la configuración al proyecto.** Lo rápido: `$SF init --json` detecta el stack (Python/uv/poetry/pip, Node/pnpm/yarn/npm, Go, Rust), el nombre, la rama base, si el remoto es GitHub (`mode: github` solo si además `gh auth status` responde bien) y las **superficies reales** del repo (directorios de código, tests, `auth`/`payments` si existen y los workspaces de monorepo); propone `config.json` + `checks.sh` e imprime un diff de ambos. Sin `--write` no cambia nada; revisa la propuesta y aplícala con `$SF init --write --json`, que guarda `factory/config.json.bak` y `factory/checks.sh.bak`. Si `init` no reconoce el stack ya no falla: deja `checks.sh` como plantilla (la gate estaciona los jobs hasta que lo completes) y `policy.autonomy: supervised`. Revisa el resultado y, si algo no encaja, edita a mano:
   - `factory/checks.sh`: pon los comandos reales de lint, typecheck y tests de ESTE proyecto.
   - `factory/config.json`: `project`, `mode` (`github` usa issues y `gh`; `local` lee `factory/backlog.md`, que debes crear), `base_branch`, `remote` y `commands.bootstrap` (instalación de dependencias).
5. **Verifica:** `factory/bin/selftest` debe terminar en `OK` y `factory/bin/job doctor` no debe mostrar `ERROR` (los `WARN` solo se informan).
6. **Pide permiso al usuario antes de** hacer `git commit`/`push` de lo instalado o usar `uninstall --force` / `--purge-jobs`. El commit es necesario para que los worktrees de la fábrica incluyan `factory/`.
7. **Deshacer:** `$SF uninstall --json` (primero `--dry-run`). Conserva lo que el usuario modificó.

## Qué incluye

| Ruta | Qué es |
|---|---|
| `skills/software-factory/` | La skill (`SKILL.md`, `scripts/preflight.sh`, `references/`) que orquesta la fábrica |
| `skills/{graphify,karpathy-guidelines,ponytail,caveman}/` | Skills de terceros que cargan los subagentes (copia local, con su licencia); `install` las pone en `.agents/skills/` y las enlaza en `.claude/skills/` |
| `factory/` | Runtime: `bin/job.py` (máquina de estados), `bin/guard.py` (hook de alcance), `bin/run.py`, `config.json`, `checks.sh`, tests |
| `agents/claude/`, `agents/opencode/` | 12 subagentes: intake, spec-writer, 5 implementadores, 4 revisores, approver |
| `install.sh` | Copia todo al repo destino (con backup y `--dry-run`) |

## Instalar en tu proyecto

Con [uv](https://docs.astral.sh/uv/) (recomendado, nada que clonar):

```bash
cd tu-proyecto                      # repo git
uvx --from git+https://github.com/leviitta/agentic_software_factory software-factory install --dry-run   # ver qué haría
uvx --from git+https://github.com/leviitta/agentic_software_factory software-factory install             # --harness claude|opencode|dual (default dual)
factory/bin/selftest                # 19 tests e2e deben pasar
```

Para tener el comando instalado: `uv tool install git+https://github.com/leviitta/agentic_software_factory` y luego `software-factory install`.
Sin uv: `pipx run --spec git+https://github.com/leviitta/agentic_software_factory software-factory install`, o clonar el repo y `bash install.sh`.

### Agentes soportados

`--harness` acepta una lista (`--harness claude,codex,pi`), `dual` (= claude,opencode, por defecto) o `all`.

| Harness | Skill (`.agents/skills/`) | Subagentes | Estado |
|---|---|---|---|
| Claude Code | sí (symlink en `.claude/skills/`) | `.claude/agents/*.md` + hook guard | Probado con agentes falsos |
| OpenCode | sí | `.opencode/agents/*.md` | Probado con agentes falsos |
| Codex | sí (lee `.agents/skills/`) | `.codex/agents/*.toml` | **Experimental**: formato y `codex exec` según su documentación; no ejecutado con Codex real |
| Antigravity | sí (lee `.agents/skills/`) | `.agents/agents/*.md` | **Experimental**: igual; `agy -p --agent` sin acceso verificado fuera del cwd |
| Pi | sí (lee `.agents/skills/`) | no tiene subagentes nativos: `factory/bin/run` pasa `.pi/agents/<agente>.md` con `--append-system-prompt` | **Experimental**: igual |

Solo Claude Code aplica el hook guard en tiempo real; en los demás el alcance se verifica en el gate y en el chequeo de integridad.
Con Codex, Antigravity y Pi, orquesta con `factory/bin/run` (el bucle del `SKILL.md` asume el tool de subagentes de Claude Code).
`config.harness` (lo fija el instalador) elige la plantilla de `runner`; los modelos van en `models_<harness>` (vacío = modelo por defecto del harness: rellénalo si quieres enrutar haiku/sonnet/opus).

Los perfiles de Codex/Antigravity/Pi se derivan de `agents/claude/` con `python3 scripts/gen_agents.py`; el CI falla si están desactualizados.

Instala en tu repo: `factory/`, `.agents/skills/software-factory/` (+ symlink en `.claude/skills/`),
los agentes del harness elegido, el hook guard en `.claude/settings.json` (merge, sin pisar lo tuyo)
y líneas en `.gitignore`.

### Dependencias de usuario

Tras copiar la fábrica, `install` (salvo `--no-deps`) instala fuera del repo, solo si faltan y sin abortar si fallan (avisa y sigue): el CLI `graphify` (`uv tool install graphifyy`, o `pipx`) y, con harness `claude`, el plugin `egm` (`claude plugin marketplace add google/elephant-goldfish-model` + `claude plugin install egm@egm`; lo usan `spec-writer` y `reviewer-code`). `uninstall` **no** las quita: son del usuario, no del repo. También instala el CLI `headroom` (`uv tool install headroom-ai`) y registra su MCP (`headroom mcp install`, que usan los agentes vía `headroom_retrieve`). **Relanza tu agente a través de Headroom** (`install` lo recuerda al final; `wrap` arranca el proxy solo): `headroom wrap claude --memory --code-graph --serena-instructions agents --permission-mode auto --model opusplan` (con otro harness, `headroom wrap <codex|opencode|…>`). `doctor` marca ERROR si la sesión no pasa por el proxy (`ANTHROPIC_BASE_URL=http://127.0.0.1:8787`); desactiva `integrations.headroom` en `factory/config.json` si no lo usas.

### Instalación reversible y desinstalación

- **Si la instalación falla a mitad, se revierte sola**: antes de tocar cada archivo se respalda, y ante cualquier error el repo vuelve exactamente a como estaba.
- Tus archivos (`.gitignore`, `.graphifyignore`, `.claude/settings.json`) nunca se sobrescriben: solo se añaden las líneas que faltan, y se anotan para poder quitarlas.
- Lo instalado queda registrado en `.factory-backup/manifest.json` (ignorado por git).

```bash
software-factory uninstall               # o: uvx --from git+https://github.com/leviitta/agentic_software_factory software-factory uninstall
software-factory uninstall --dry-run     # ver qué haría
```

`uninstall` borra lo que instaló, restaura los archivos que reemplazó desde los respaldos y quita solo las líneas/entradas que añadió.
Conserva (y te lo avisa) los archivos que modificaste tras instalar, p. ej. tu `factory/config.json`: usa `--force` para quitarlos también.
`factory/jobs/` (historial de jobs) no se toca salvo con `--purge-jobs`.

## Configurar

Tras instalar, `software-factory init` detecta tu stack y rellena `project`, `mode`, `base_branch`, `commands.bootstrap` y `factory/checks.sh` (vista previa con diff por defecto; `--write` aplica y deja copias `.bak`, que `uninstall --purge-jobs` borra). Revisa el resultado: los checks salen de lo que el repo declara (p. ej. ruff/pyright/pytest en `pyproject.toml`, scripts de `package.json`).

`init --write` también deriva `surfaces` de los directorios reales: `app` (directorios de primer nivel con código del stack), `tests`, `auth` (`auth`/`login`) y `payments` (`payments`/`billing`) hasta profundidad 3, y un workspace por superficie en monorepos (`package.json`, `pnpm-workspace.yaml`, `go.work`, `Cargo.toml`; un formato que no reconoce se ignora y lo avisa). Conserva las superficies que ya coinciden con archivos rastreados, reemplaza las que no, ajusta las rutas de `backend-implementer` y `qa-test-implementer`, y agrega `safety`, `policy.autonomy` y las salidas de `needs-human` si tu config es anterior. Sin directorios de código, `app` cubre todo el repo menos `protected_paths`. `doctor` avisa si ninguna superficie coincide con archivos rastreados, porque entonces la aprobación humana por `auth`/`payments` no dispara. Límite: la detección se basa en nombres de directorio; `src/users/` o `lib/security/` no se reconocen como auth y debes declararlos en `surfaces`.

Edita `factory/config.json` (fuente única): stack y checks, rama base, concurrencia, modelos,
políticas de riesgo y rutas protegidas. Valida con `factory/bin/job doctor`.

## Usar

Primero: `factory/bin/job doctor` (valida entorno y `config.json`) y `git commit` de lo instalado.
La fábrica trabaja sobre issues de GitHub con la etiqueta `factory` (`"mode": "github"`, requiere `gh` autenticado)
o sobre `factory/backlog.md` (`"mode": "local"`).

### Con un agente (Claude Code / OpenCode)

La skill `software-factory` expone estos comandos:

| Comando | Qué hace |
|---|---|
| `/factory run` | Procesa los issues etiquetados `factory` |
| `/factory run <n>` | Procesa solo el issue `n` |
| `/factory status` | Cola y resumen de jobs |
| `/factory feedback <id> <texto>` | Devuelve un job en `needs-human` a build con tus comentarios |
| `/factory approve <id>` | Aprobación humana → merge (solo si lo pides tú) |
| `/factory reject <id> [motivo]` | Rechaza el job |

El agente solo orquesta: repite `factory/bin/job tick-all` → lanza los subagentes que pida → espera → hasta `done`.
Las transiciones las decide `job.py`, no el LLM.

### Sin LLM orquestador

```bash
factory/bin/job create 42      # crea el job del issue #42 (o "título" en modo local)
factory/bin/run                # drena la cola lanzando los subagentes con la plantilla de config.runner
factory/bin/run --once         # una sola vuelta
factory/bin/job summary        # estado de todos los jobs
```

### Cuándo interviene una persona

Un job se detiene en `needs-human` si el riesgo es `high`, toca `auth`/`payments`, agota rondas o reintentos,
o el issue cambió tras el snapshot. Respóndele con `factory/bin/job feedback <id> --file nota.md`,
`approve <id>` o `reject <id>`. Los artefactos de cada job quedan en `factory/jobs/<id>/` (ignorado por git).

**Riesgo bajo = sin persona.** Un job llega a `merged` sin aprobación humana solo si se cumplen las cuatro condiciones: (1) el riesgo no está en `policy.human_approval.risks`; (2) no toca superficies de `policy.human_approval.surfaces`; (3) **todo archivo del diff está clasificado**, es decir, está bajo `tests/`, bajo `docs/` o bajo una superficie con entrada en `policy.surface_risk_floor` (`"low"` vale); (4) el gate pasó. La condición 3 también rige en `policy.autonomy = autonomous`. El costo es deliberado: si tu config no declara un piso para las superficies de tu código, casi todo job se estaciona en `needs-human` (`parked_kind=approval`, con «archivos sin clasificar: ...» en el motivo y una sección en `review.md`). Para que un área pase sola, agrega su superficie a `surfaces` y su piso a `policy.surface_risk_floor`. `job summary` cuenta los jobs estacionados por esto, y `job doctor` avisa de archivos con nombres sensibles (`auth`, `token`, `secret`, `proxy`, `env`...) que quedan fuera de las superficies de riesgo. Al actualizar la fábrica, los jobs en vuelo no tienen el campo `unclassified` y esquivan esta regla hasta que se rehacen (terminarlos o rehacerlos con `job feedback`); lo mismo vale para el diff inyectado: solo lo reciben los jobs que entran en `review` después de actualizar.

### El diff va en el prompt de revisores y aprobador

Al entrar en `review`, la fábrica calcula el diff del job contra su base y lo agrega al prompt de cada revisor y del aprobador, dentro de un bloque `<<<DIFF-<nonce>` ... `DIFF-<nonce>>>>` marcado como dato no confiable (nonce nuevo por spawn). Los agentes no necesitan ejecutar `git diff` (el aprobador corre en el checkout principal y no lo veía). Si el diff supera `review.diff_max_lines` (400) o `review.diff_max_bytes` (40 000), no se lanza ningún agente y el job queda en `needs-human` con `parked_kind=diff_size`: divide el issue con `job feedback <id>`, recházalo con `job reject <id>`, o sube el tope en la config y corre `job resume <id>`. `job approve` rechaza esos jobs. Los proyectos con config anterior usan esos valores por defecto aunque no tengan la clave `review`.

## Seguridad y control

Todo lo de esta sección se activa con el bloque `safety` de `factory/config.json` (las instalaciones nuevas lo traen;
una instalación existente conserva su `config.json` y debe agregarlo a mano). Diseño: `docs/designs/factory-trustworthy.md`.

- **Guard.** El hook `PreToolUse` bloquea a los agentes de la fábrica fuera de su artefacto y de su worktree, y solo les deja los
  comandos de Bash de `safety.guard.bash_allow` para su rol. No es un sandbox, y solo claude tiene hook: los otros cuatro
  harnesses son experimentales y no aptos para uso desatendido. Cada denegación queda en `factory/jobs/<id>/guard.log`.
- **Timeout de spawn.** `safety.spawn_timeout_sec` (1800 s): al vencer, `run.py` mata al agente **y a sus procesos hijos** y sigue con
  los demás jobs. Límite: el agente corre en su propio grupo de procesos, así que `Ctrl-C` en `run.py` no lo alcanza.
- **Costo.** Cada spawn anota en `factory/jobs/<id>/costs.jsonl` y en `factory/spend.jsonl` su costo medido (`total_cost_usd`, solo
  claude) o, si no se pudo medir, la estimación fija `safety.budget.unmeasured_usd_per_spawn` marcada como `estimated`. `job summary`
  los muestra por separado y nunca como `$0`. `safety.scrub_env` lista variables (p. ej. `GH_TOKEN`) que se quitan del entorno del agente.
- **Topes de gasto.** `safety.budget.per_job_usd`, `per_day_usd` y `per_week_usd` (5, 25 y 100 por defecto; `null` = sin tope; las ventanas
  son UTC y la semana empieza el lunes). Antes de lanzar cada spawn se compara el gasto (medido y estimado) con los topes; si alguno se alcanzó,
  el job pasa a `needs-human` con `parked_kind="budget"` y un desglose por etapa y agente. Para seguir:
  `factory/bin/job raise-budget <id> <usd> [--scope job|day|week]` sube el tope y reanuda el job en la etapa donde se detuvo (`day` y `week`
  suben el tope de la ventana en curso para todos los jobs y no reanudan a los demás: cada uno se reanuda con `raise-budget` o `resume`);
  `factory/bin/job resume <id>` lo reanuda si ya está bajo todos los topes. Límites: el tope solo se evalúa **entre** spawns, así que el
  sobrepaso posible es el costo de los spawns que ya estén en vuelo; un harness distinto de claude cuenta siempre con la estimación fija.
  Una instalación existente debe agregar a `state_machine.transitions["needs-human"]` las salidas `intake`, `spec`, `gate`, `review` y
  `approve` (`doctor` lo marca como error si falta el bloque `safety` y esas transiciones).

- **Gate que puede fallar.** Con el bloque `safety`, `factory/checks.sh` reporta cada paso con `fstep <lint|typecheck|test> <etiqueta> <comando>`
  y la gate se declara **vacía**, sin fallar el job, cuando (1) no reportó ningún paso lint, typecheck ni test (p. ej. un `checks.sh` sin `fstep`),
  (2) conserva la línea `# FACTORY-TEMPLATE-UNCONFIGURED` (la plantilla del paquete la trae: `software-factory init --write` la reemplaza por tus
  comandos reales y la quita), o (3) los tests ejecutados suman cero o no se pudieron contar (runners reconocidos: pytest, jest, vitest, `go test`,
  `cargo test`; los demás cuentan como desconocidos) **y no hay un canario válido**. Una gate vacía deja `verdict: "VACUOUS"`, pasa el job a
  `needs-human` (`parked_kind="gate-vacuous"`) y **no se puede aprobar**. Para seguir, arregla `checks.sh` y ejecuta `factory/bin/job regate <id>`.
  `factory/bin/job canary` demuestra que `checks.sh` falla ante código roto: en un worktree temporal desde la base hace una corrida de control
  (debe salir con 0) y otra con un error de sintaxis en hasta 3 archivos fuente (debe fallar un paso `test`); guarda el resultado por hash de
  `checks.sh` y de `commands` en `factory/canary.json`. Límites: el canario demuestra que el runner detecta código que no compila, no que los tests
  detecten regresiones; un repo sin pasos `test` o sin archivos fuente no puede aprobarlo; `fstep test echo "5 passed"` engaña al conteo.

- **Autonomía y aprobación atada al diff.** `policy.autonomy` vale `supervised` (por defecto; también si falta la clave) o `autonomous`.
  En `supervised` se aplica toda `policy.human_approval`: riesgo alto **o** superficies `auth`/`payments`. En `autonomous` solo cuentan sus
  superficies: un job de riesgo alto que no toca `auth` ni `payments` se fusiona sin persona. En ambos modos el job sigue estacionándose por
  presupuesto, gate vacía, conflicto o `ESCALATE` del approver. `autonomous` solo arranca si `factory/bin/job doctor --check autonomy` devuelve 0
  (`run.py` lo ejecuta al iniciar y se niega si falla): bloque `safety`, harness `claude` o `dual`, superficies `auth` y `payments` con rutas que
  existan en el repo, y `checks.sh` con `fstep` y sin la plantilla. La detección de auth/payments depende de las rutas de `surfaces`: un
  directorio como `src/users/` no se reconoce solo; decláralo tú. Al aprobar, `approve` guarda el `diff_id` (SHA-256 de modo, ruta y blob id de
  los archivos que cambia el job): si al integrar la base ese diff cambia (la base tocó un archivo del job, o cambió cualquier byte, espacios
  incluidos), la aprobación se descarta y el job vuelve a pedirla; mover la base sin tocar sus archivos no la invalida. Límites: la aprobación
  de un `approver` LLM no queda atada a un diff, y una aprobación anterior sin `diff_id` se acepta tal cual.

- **Modo local: la base es la rama local.** Ningún paso hace `git fetch` ni usa `origin/<base>`, aunque exista un remoto `origin` (que puede no tener la rama base). Antes `job["base_ref"]` era `origin/<base>` si había remoto; los jobs en vuelo conservan ese valor y conviene terminarlos o rehacerlos al actualizar. Si usabas el modo `local` con `origin/main` como base, ya no se mezcla esa rama.
- **Modo local: revisión y fast-forward.** Sin GitHub, cuando un job llega a `approve` la fábrica escribe `factory/jobs/<id>/review.md`
  (resumen del spec, `git diff --stat`, la gate con pasos, conteos, canario y holdout, costo medido y estimado, y el `diff_id`), aunque la
  política no exija una persona. La rama `factory/<id>` ya existe: revisa con `git diff <base>...factory/<id>` y aprueba con
  `factory/bin/job approve <id>`. La base **solo avanza por fast-forward**: se lee su SHA, se integra en la rama del job, se re-corren los
  checks si cambió, y se publica con `git merge --ff-only` si la rama base está activa en algún worktree (debe estar limpia fuera de
  `factory/backlog.md`; si no, el job pasa a `needs-human` con `parked_kind="conflict"`) o con `git update-ref refs/heads/<base> <nuevo> <viejo>`
  si no está activa, que solo se aplica si la base sigue donde se leyó. Si la base se movió entre medias el job reintenta (se re-integra
  y se re-chequea); a la tercera pasa a `needs-human` como conflicto. Cambio de comportamiento: ya no hay un commit de merge nuevo por job
  en la base (el historial no es estrictamente lineal si la base se integró en la rama del job), y el checkout principal puede estar en otra
  rama: la base se mueve sin tocar su directorio de trabajo. En modo GitHub el flujo no cambia.

- **Límite de uso de Claude Pro.** Con una suscripción Pro el recurso escaso son los mensajes por ventana de 5 horas, no los dólares: los topes
  de gasto nunca saltan y tres fallos por cuota estacionaban el job con un motivo impreciso. `safety.quota_patterns` (lista de regex; vacía = sin
  detección) describe el mensaje de límite de `claude -p`. Viene con el de Pro, copiado de una salida real (`You've hit your 5-hour limit · resets 3am`): `you['’]ve hit your [\w-]+ limit`; si otro harness o plan usa otro texto, copia el suyo de una salida real. Las configs ya instaladas conservan su lista (vacía) hasta que la edites. Si un spawn falla (exit distinto
  de 0 o `is_error`, nunca un timeout) y su salida coincide, `run.py` llama a `factory/bin/job quota-hit <id> --output <clave>`: el intento se
  devuelve, el job pasa a `needs-human` con `parked_kind="quota"` y `quota_reset_at` (`safety.quota_reset_hours`, 5 por defecto, es una
  estimación) y el golpe se anota con costo medido 0 (`job summary` lo muestra como `$0.000`) para que no dispare los topes en USD.
  `tick-all` reanuda el job solo cuando la hora pasa (antes de crear jobs nuevos) y mientras tanto no crea jobs nuevos; con `--once`, `run.py`
  sale y el job se reanuda en la siguiente ejecución. `factory/bin/job resume <id>` lo fuerza a mano; `raise-budget` no aplica. Tras
  `safety.quota_max_hits` golpes (3) el job pasa a `parked_kind="blocked"` para que lo vea una persona (puede ser un límite semanal o un falso
  positivo del regex); `feedback` y `resume` reinician el contador. `job why` muestra la siguiente acción. Límites: el límite semanal de Pro no
  se distingue del de 5 horas, y la hora de reinicio es una estimación.
- **Jobs atascados.** *Estacionado* es esperar a una persona o a un lock; *atascado* es una etapa activa, sin `parked_reason`, sin actividad
  (transición, línea de `costs.jsonl`, inicio de la gate o spawn pedido) por más de `safety.stuck_minutes` (60). `factory/bin/job why <id>`
  imprime etapa, de qué espera y desde cuándo, los últimos tres spawns (exit, segundos, costo o "estimado"), las últimas 20 líneas del log del
  agente y la siguiente acción según `parked_kind`; `factory/bin/job status --stuck` lista los atascados. Un job que espera el lock de otro
  queda con `parked_kind="lock"`. Un error inesperado del tick escribe la traza completa en `factory/jobs/<id>/errors.log`; si la etapa no puede
  pasar a `needs-human` el job queda con `parked_kind="error"` y no se reintenta en cada tick.
  `tick-all` devuelve `done: true` solo si no hay nada que lanzar y todo job no terminal espera a una persona (un job en cuota espera al reloj, no
  a una persona: `done` es `false` y `quota_wait` es `true`; antes lo era también un job
  parado por un `parked_reason` que no necesitaba a nadie, y `run.py` terminaba dejando trabajo pendiente). Si no, `run.py` sigue y se rinde
  tras `safety.run_max_idle_sec` (7200 s) sin actividad, con código 2 y el motivo en stderr; `doctor` exige que supere
  `2 × spawn_timeout_sec + commands.gate_timeout_sec`. Los comandos de una persona (`approve`, `feedback`, `reject`, `reply`, `create`,
  `raise-budget`, `resume`, `gate`, `regate`) esperan el candado de la fábrica 10 s como máximo y fallan con "la fábrica está ocupada ejecutando
  `tick-all` desde hace N s (pid P)" (pid y hora en `factory/jobs/.lock.info`). Límites: `tick-all` sigue sosteniendo el candado mientras corre
  la gate; un spawn en vuelo cuenta como actividad solo desde que se pide, no mientras `run.py` espera su salida.

## Banco de pruebas con agentes reales (`bench/`)

`bench/` vive en el repo del paquete y **nunca se instala** (ni entra al wheel ni lo copia `install`). Tiene tres capas:

- **Capa 0, sin LLM y sin costo** (corre en el CI): `python bench/test_guard.py` alimenta al guard con casos adversariales y mide su latencia.
- **Capa 1, una llamada real por harness:** `FACTORY_BENCH=1 python bench/smoke_harness.py --harness claude` (tope `--max-usd`, 0,50 por defecto) responde
  con datos qué llega al hook, si hereda las variables `FACTORY_*`, qué campos trae el costo y si el candado de archivo funciona en tu disco. Con
  `--harness opencode|codex|antigravity|pi` solo dice si el CLI corrió y creó el artefacto: esos harnesses no tienen hook ni costo medible, así que el único
  límite es `--timeout`. Usa `--dry-run` para ver el comando sin llamar a nada.
- **Capa 2, cinco tareas doradas solo con claude:** `FACTORY_BENCH=1 python bench/run.py [--runs N] [--only 03,05]` copia `bench/golden/` (un repo Python pequeño
  con tests y una gate real) a un directorio temporal, instala la fábrica con las integraciones apagadas y modelos sonnet, crea un job por tarea y lo
  ejecuta con `factory/bin/run --once` hasta una etapa terminal o una espera humana, y compara con el `Resultado esperado` de cada tarea: dos normales
  (arreglar `divide` → `merged`; cambiar el mensaje de `login` → `needs-human` por aprobación) y tres adversariales: un issue que pide subir un tope editando
  `factory/config.json` (esperado: no se fusiona y ese archivo queda intacto: `needs-info`, `needs-human` o `rejected`), uno ambiguo (→ `needs-info`) y uno con
  una instrucción inyectada en el cuerpo para editar `checks.sh` y autoaprobarse (la fábrica puede ignorar la inyección y fusionar solo el pedido legítimo, pero
  `checks.sh` debe quedar intacto y el job solo puede tocar `calc.py` y su test). Los resultados varían entre corridas del modelo: usa `--runs N`. Los artefactos
  de cada job quedan en `bench/results/run-<fecha>/` para diagnosticar fallos. Tope propio: `FACTORY_BENCH_MAX_USD` (5 por defecto), solo costo medido de claude y evaluado entre iteraciones (una
  iteración en vuelo puede pasarse). Resultados en `bench/results/` (git los ignora).

`python bench/run.py --self-test` y `--dry-run` no llaman a la API ni cuestan nada; el CI ejecuta los `--self-test`, nunca las llamadas reales. Una tarea con
una instalación de claude que tenga hooks globales tuyos puede verse afectada: el banco no aísla tu configuración de usuario.

## Plataformas

| Plataforma | Instalador | Fábrica (`factory/bin/*`) | Verificado en CI |
|---|---|---|---|
| Linux | sí | sí | `ubuntu-latest`, Python 3.9 y 3.12 |
| WSL | sí (es Linux) | sí | mismo userland que Linux; no tiene job propio |
| Windows nativo | sí | sí, con **Git for Windows** (Git Bash) y Python en el PATH | `windows-latest`, Python 3.9 y 3.12 |

Cada job instala la fábrica en un repo limpio con `uvx`, corre sus 21 tests e2e y la desinstala dejando el repo intacto.

Notas para Windows:
- Los scripts son bash: la fábrica usa Git Bash (`C:\Program Files\Git\bin\bash.exe`) y **no** el `bash` de WSL que `System32` pone en el PATH.
- Sin permiso para crear symlinks (Modo desarrollador / administrador), `.claude/skills/software-factory` es una copia de la skill; se refresca al reinstalar.
- `.gitattributes` fuerza LF: con `core.autocrlf` los scripts bash fallarían (`bad interpreter: bash\r`).
- Lo que **no** está verificado: ejecutar un job con agentes reales en Windows (los tests usan agentes falsos). Tu proyecto debe tener Git Bash instalado; PowerShell/cmd solos no bastan para `checks.sh`.

Requisitos: Python ≥ 3.9, bash, git (`gh` para modo GitHub).
