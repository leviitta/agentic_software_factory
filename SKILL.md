---
name: agentic-software-factory
description: Genera una "fábrica de software agéntica" para un repo (agentes, orquestador, máquina de estados en config.json, scripts job.py/run, hooks guard, instalador) para Claude Code y/o OpenCode. Úsala cuando el usuario pida montar, configurar o regenerar una agentic software factory / skill builder v4.
---

# Agentic Software Factory — Skill Builder v4

La herramienta es una página HTML 100% offline: `agentic_software_factory_skill_builder_v4.html` (en esta carpeta).
Nada que instalar ni servir; no usa red.

## Uso

1. Abre el HTML en el navegador (`xdg-open` / `open` / `start` según SO).
2. Configura en la UI: harness (`claude`, `opencode` o `dual`), nombre de la skill, agentes, modelos, rutas protegidas, máquina de estados.
3. Exporta los archivos generados (`factory/`, `.claude/agents/*.md` o `.opencode/agents/`, `SKILL.md`, `install-factory.sh`).
4. En el repo destino, ejecuta `bash install-factory.sh --dry-run` y luego sin `--dry-run`.
   El instalador respalda en `.factory-backup/`, hace `.gitignore` idempotente y mezcla `.claude/settings.json` sin pisar lo existente.

## Notas para el agente

- `factory/config.json` es la única fuente de verdad; `factory/bin/job.py` es el único escritor de `factory/jobs/<id>/job.json`.
- Orquestación: `tick-all` → lanzar subagentes pedidos (pasando `model`) → esperar → repetir hasta `done`.
- Requisitos del destino: Python ≥ 3.9 (solo stdlib), bash, git.
- No edites el HTML a mano para cambiar scripts: los scripts van embebidos como strings; verifica con `factory/tests/test_factory.py` tras regenerar.
