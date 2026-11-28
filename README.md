# agentic_software_factory

Skill que incluye el *Skill Builder v4* (HTML offline) para generar una fábrica de software agéntica.

## Instalar como skill

```bash
# Claude Code
git clone https://github.com/leviitta/agentic_software_factory ~/.claude/skills/agentic-software-factory

# o genérico (~/.agents)
git clone https://github.com/leviitta/agentic_software_factory ~/.agents/skills/agentic-software-factory
```

Luego pide: "usa la skill agentic-software-factory". Ver `SKILL.md`.

## Regenerar la fábrica (sin navegador)

```bash
node scripts/generate.js agentic_software_factory_skill_builder_v4.html .   # escribe factory/, .claude/agents, .opencode/agents, .agents/skills
factory/bin/selftest                                                         # 19 tests e2e
```

Config por defecto del builder (`my-app`, github, dual). Para otra config, ajústala en la UI y exporta el .zip.
