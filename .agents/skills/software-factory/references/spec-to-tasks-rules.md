# Reglas: spec.md → tasks.json

`factory/bin/job` valida tasks.json antes del build y lo devuelve con `tasks-errors.md` si algo falla.

```json
{"tasks": [{"id": "T1", "title": "...", "owner_profile": "backend-implementer",
            "depends_on": [], "allowed_paths": ["src/api/x.py"], "verification_cmd": "..."}]}
```

## Perfiles y rutas permitidas
- `backend-implementer`: `src/api/`, `src/services/`, `src/domain/`, `src/auth/`, `src/billing/`, `src/payments/`
- `data-ml-implementer`: `migrations/`, `src/db/`, `src/models/`, `src/pipelines/`
- `interface-implementer`: `src/ui/`, `templates/`, `src/cli/`
- `infra-devops-implementer`: `Dockerfile`, `docker-compose.yml`, `.github/workflows/`, `infra/`
- `qa-test-implementer`: `tests/`

## Reglas
1. Cada allowed_path debe caber dentro de las rutas del perfil dueño (obligatorio).
2. Tareas de la misma oleada (mismas dependencias resueltas) no pueden solapar rutas.
3. Rutas protegidas prohibidas: `factory/`, `.claude/`, `.opencode/`, `.agents/`, `CLAUDE.md`, `AGENTS.md`.
4. Sin ciclos en depends_on. Secuencia típica: datos → tests de contrato → backend/UI/infra.
5. Las tareas se ejecutan una a la vez en el worktree del job; el paralelismo real es entre jobs, protegido por locks de rutas.
