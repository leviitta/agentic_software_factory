# Agentic Software Factory

Fábrica de software agéntica para **Claude Code** y **OpenCode**: un issue entra, pasa por
intake → spec → implementadores → gate de checks → revisores → aprobador → merge, con estado,
reintentos, locks y rutas protegidas gestionados por scripts deterministas (Python stdlib), no por el LLM.

## Qué incluye

| Ruta | Qué es |
|---|---|
| `skills/software-factory/` | La skill (`SKILL.md`, `scripts/preflight.sh`, `references/`) que orquesta la fábrica |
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

**Windows:** el instalador funciona en PowerShell (sin permiso de symlinks deja una copia de la skill en `.claude/skills/`), pero la fábrica en sí (`job.py` usa `fcntl`, los scripts son bash) solo corre en Linux/macOS o **WSL**. Instálala y úsala desde WSL.

Requisitos: Python ≥ 3.9, bash, git (`gh` para modo GitHub).
