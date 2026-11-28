---
name: agentic-software-factory
description: Genera e instala en el repo del usuario una "fábrica de software agéntica" (agentes, orquestador, máquina de estados en config.json, job.py/run, guard hooks, tests) para Claude Code y/o OpenCode. Úsala cuando pidan montar, configurar o regenerar una agentic software factory / skill builder v4.
---

# Agentic Software Factory

Esta skill contiene el generador; la fábrica se crea en el repo DEL USUARIO (cwd), nunca dentro de la carpeta de la skill.

## Pasos

1. Confirma que cwd es el repo destino (git, con commit inicial).
2. Config por defecto: `node <ruta-de-esta-skill>/scripts/generate.js .`
   Config personalizada: pide al usuario abrir `agentic_software_factory_skill_builder_v4.html` (offline) y exportar `install-factory.sh`; luego `bash install-factory.sh --dry-run` y sin `--dry-run`.
3. Verifica: `factory/bin/selftest` debe dar `OK` (19 tests).
4. Genera `.claude/agents/`, `.opencode/agents/`, `factory/`, `.agents/skills/software-factory/`. No toques el HTML para cambiar scripts.

## Notas

- `factory/config.json` es la fuente única; `factory/bin/job.py` es el único escritor de `factory/jobs/<id>/job.json`.
- Orquestación: `tick-all` → lanzar subagentes pedidos (pasando `model`) → esperar → repetir hasta `done`.
- Requisitos: Node ≥ 18, Python ≥ 3.9 (stdlib), bash, git.
- Añade `factory/jobs/` y `.worktrees/` al `.gitignore` del destino si no están.
