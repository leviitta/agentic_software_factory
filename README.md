# agentic_software_factory

Skill para montar una **fábrica de software agéntica** (agentes, orquestador, máquina de estados, guard hooks, tests) en *tu* repo, para Claude Code y/o OpenCode.

Este repo NO contiene una fábrica ya generada: contiene el generador. Cada persona genera la suya en su proyecto.

## Instalar la skill

```bash
# Claude Code (global)
git clone https://github.com/leviitta/agentic_software_factory ~/.claude/skills/agentic-software-factory

# OpenCode / otros agentes (~/.agents)
git clone https://github.com/leviitta/agentic_software_factory ~/.agents/skills/agentic-software-factory
```

Luego, en tu proyecto, dile al agente: *"usa la skill agentic-software-factory para montar la fábrica"*.

## Uso manual (sin agente)

```bash
cd mi-proyecto
node ~/.claude/skills/agentic-software-factory/scripts/generate.js .   # config por defecto
factory/bin/selftest                                                    # 19 tests e2e
```

Para una configuración propia (stack, agentes, modelos, políticas) abre
`agentic_software_factory_skill_builder_v4.html` en el navegador (100 % offline) y exporta el `.zip` o `install-factory.sh`.

Requisitos: Node ≥ 18 (generador), Python ≥ 3.9, bash, git.
