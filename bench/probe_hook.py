#!/usr/bin/env python3
"""Hook PreToolUse de registro del PR 0.

No decide nada: agrega a $PROBE_OUT una línea JSON con la entrada que Claude Code le pasó y las
variables de entorno relevantes, y sale con 0. Sirve para responder, sin depender del guard:
  * ¿llega `agent_type` en la entrada del hook con `claude -p --agent X`?
  * ¿hereda el hook las variables FACTORY_* del proceso padre?
"""
import json
import os
import sys

for _s in (sys.stdin, sys.stdout, sys.stderr):  # Windows usa cp1252 por defecto
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")


def main():
    out = os.environ.get("PROBE_OUT")
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {"_error": "la entrada del hook no es JSON"}
    env = {k: v for k, v in os.environ.items() if k.startswith(("FACTORY_", "CLAUDE_", "PROBE_"))}
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"stdin": data, "env": env}, ensure_ascii=False) + "\n")
    sys.exit(0)


if __name__ == "__main__":
    main()
