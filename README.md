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

Instala en tu repo: `factory/`, `.agents/skills/software-factory/` (+ symlink en `.claude/skills/`),
`.claude/agents/` y/o `.opencode/agents/`, el hook guard en `.claude/settings.json` (merge, sin pisar lo tuyo)
y líneas en `.gitignore`.

## Configurar

Edita `factory/config.json` (fuente única): stack y checks, rama base, concurrencia, modelos,
políticas de riesgo y rutas protegidas. Valida con `factory/bin/job doctor`.

## Usar

Pide a tu agente: *"usa la skill software-factory para procesar este issue"*. El orquestador repite
`factory/bin/job tick-all` → lanza los subagentes que pide → espera → hasta `done`.
Modo desatendido: `factory/bin/run`.

Requisitos: Python ≥ 3.9, bash, git (`gh` para modo GitHub).
