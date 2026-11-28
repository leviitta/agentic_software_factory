#!/usr/bin/env python3
"""Deriva los perfiles de Codex, Antigravity y Pi desde agents/claude/*.md (fuente única).

  python3 scripts/gen_agents.py          # reescribe agents/{codex,antigravity,pi}
  python3 scripts/gen_agents.py --check  # falla si algo está desactualizado (CI)
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Únicos nombres de herramienta de Antigravity confirmados en su documentación.
AG_READ = ["view_file", "grep_search", "run_command"]
AG_EDIT = ["replace_file_content"]


def parse(path):
    m = re.match(r"---\n(.*?)\n---\n(.*)", path.read_text(encoding="utf-8"), re.S)
    fm = {}
    for line in m.group(1).splitlines():
        if re.match(r"^[a-zA-Z]+:", line):
            k, v = line.split(":", 1)
            fm[k] = v.split("#")[0].strip()
    desc = re.search(r"description:\s*>\s*\n((?:\s+.*\n?)+)", m.group(1))
    if desc:
        fm["description"] = " ".join(desc.group(1).split())
    return fm, m.group(2).lstrip("\n")


def toml_str(s):
    return "'''\n" + s + "'''" if "'''" not in s else '"""\n' + s.replace("\\", "\\\\").replace('"""', '\\"\\"\\"') + '"""'


def render(fm, body):
    n, d = fm["name"], fm["description"]
    editor = "Edit" not in fm.get("disallowedTools", "")
    tools = "\n".join(f"  - {t}" for t in AG_READ + (AG_EDIT if editor else []))
    return {
        f"codex/{n}.toml": f'name = "{n}"\ndescription = {json.dumps(d, ensure_ascii=False)}\ndeveloper_instructions = {toml_str(body)}\n',
        f"antigravity/{n}.md": f"---\nname: {n}\ndescription: {json.dumps(d, ensure_ascii=False)}\nsubagent: true\nmainAgent: true\ntools:\n{tools}\n---\n\n{body}",
        f"pi/{n}.md": body,
    }


def main():
    out = {}
    for f in sorted((ROOT / "agents" / "claude").glob("*.md")):
        out.update(render(*parse(f)))
    stale = []
    for rel, text in out.items():
        p = ROOT / "agents" / rel
        if p.is_file() and p.read_text(encoding="utf-8") == text:
            continue
        stale.append(rel)
        if "--check" not in sys.argv:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
    if "--check" in sys.argv and stale:
        sys.exit("desactualizados (corre scripts/gen_agents.py): " + ", ".join(stale))
    print(f"{len(out)} perfiles, {len(stale)} escritos")


if __name__ == "__main__":
    main()
