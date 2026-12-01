#!/usr/bin/env python3
"""factory/bin/run — orquestador determinista opcional (Agentic Software Factory v4).

Alternativa a dejar el loop en manos de un LLM: repite `factory/bin/job tick-all`, lanza en
paralelo cada subagente pedido con la plantilla de config.runner.<harness>, espera a todos y
vuelve a empezar hasta que tick-all responda done=true. Si la salida del harness es JSON con
total_cost_usd, lo anota en factory/jobs/<id>/costs.jsonl (costo medido, no estimado).

  factory/bin/run            # drena la cola
  factory/bin/run --once     # una sola vuelta
  factory/bin/run --dry-run  # una vuelta de tick-all que muestra los comandos sin lanzarlos
                             # (ojo: crea jobs y consume un reintento por artefacto pedido)
"""
import json
import os
import shlex
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

BIN = Path(__file__).resolve().parent
for _s in (sys.stdin, sys.stdout, sys.stderr):  # Windows usa cp1252 por defecto
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")


def repo():
    out = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout.strip()
    return Path(out).resolve().parent


def tick_all():
    r = subprocess.run([sys.executable, str(BIN / "job.py"), "tick-all"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit(f"tick-all falló:\n{r.stderr}")
    return json.loads(r.stdout)


def build_cmd(template, sp, prompt_file, root=""):
    parts = shlex.split(template)
    if not sp["model_id"]:  # sin modelo configurado para este harness: usa su modelo por defecto
        parts = [p for i, p in enumerate(parts) if "{model_id}" not in p
                 and not (i + 1 < len(parts) and "{model_id}" in parts[i + 1])]
    subs = {"agent": sp["agent"], "model": sp["model"], "model_id": sp["model_id"],
            "prompt_file": str(prompt_file), "prompt": sp["prompt"], "cwd": sp["cwd"], "root": str(root)}
    uses_prompt = any("{prompt}" in p for p in parts)
    return [p.format(**subs) for p in parts], (None if uses_prompt else sp["prompt"])


def launch(sp, template, root, dry):
    jd = root / "factory" / "jobs" / sp["job"]
    logs = jd / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    pf = logs / f"{sp['agent']}-a{sp['attempt']}-{stamp}.prompt.md"
    pf.write_text(sp["prompt"], encoding="utf-8")
    cmd, stdin = build_cmd(template, sp, pf, root)
    if dry:
        print("DRY", sp["cwd"], " ".join(shlex.quote(c) for c in cmd))
        return
    t0 = time.time()
    # El hook guard identifica a los agentes de la fábrica por estas variables (los hooks heredan el entorno).
    env = dict(os.environ, FACTORY_AGENT=sp["agent"], FACTORY_JOB=sp["job"])
    r = subprocess.run(cmd, cwd=sp["cwd"], input=stdin, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    (logs / f"{sp['agent']}-a{sp['attempt']}-{stamp}.log").write_text(r.stdout + "\n--- stderr ---\n" + r.stderr, encoding="utf-8")
    usd = None
    try:
        data = json.loads(r.stdout)
        usd = data.get("total_cost_usd") if isinstance(data, dict) else None
    except Exception:
        pass
    with open(jd / "costs.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"at": stamp, "agent": sp["agent"], "model": sp["model_id"], "attempt": sp["attempt"],
                             "exit": r.returncode, "seconds": round(time.time() - t0, 1), "usd": usd}) + "\n")
    print(f"  {sp['job']} · {sp['agent']} ({sp['model']}) exit={r.returncode}" + (f" ${usd:.3f}" if usd else ""))


def main(argv):
    once, dry = "--once" in argv, "--dry-run" in argv
    root = repo()
    cfg = json.loads((root / "factory" / "config.json").read_text(encoding="utf-8"))
    harness = cfg.get("harness", "claude")
    template = cfg["runner"].get(harness) or cfg["runner"]["claude"]  # "dual" ejecuta con Claude
    while True:
        out = tick_all()
        for line in out.get("log", []):
            print(line)
        spawns = out.get("spawn", [])
        if spawns:
            threads = [threading.Thread(target=launch, args=(sp, template, root, dry)) for sp in spawns]
            for t in threads:
                t.start()
            for t in threads:  # WAIT FOR ALL
                t.join()
        if out.get("done") or once or dry:
            break
        if not spawns:
            time.sleep(5)  # solo hay esperas (locks/slots): no quemar CPU
    subprocess.run([sys.executable, str(BIN / "job.py"), "summary"])


if __name__ == "__main__":
    main(sys.argv[1:])
