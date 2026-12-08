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
import re
import shlex
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

BIN = Path(__file__).resolve().parent
sys.path.insert(0, str(BIN))
sys.dont_write_bytecode = True  # no dejar factory/bin/__pycache__ (ensuciaría el checkout principal)
import safety  # noqa: E402

HEARTBEAT_SEC = 60
_WRITE = threading.Lock()  # los hilos de lanzamiento escriben costs.jsonl y spend.jsonl
_BAD_QUOTA = set()  # regex de safety.quota_patterns inválidos ya avisados (se usa fuera de _WRITE, que no es reentrante)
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


def kill_tree(proc):
    """Mata al agente y a todos sus descendientes (un agente lanza procesos propios)."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        else:
            os.killpg(proc.pid, signal.SIGKILL)  # start_new_session=True: el grupo del agente tiene pgid == pid
    except (OSError, ProcessLookupError):
        proc.kill()


def run_agent(cmd, cwd, stdin, env, timeout):
    """Ejecuta el agente. Devuelve (exit, stdout, stderr); exit es "timeout" si venció y se mató el árbol.
    Nota: start_new_session hace que el grupo del agente ignore Ctrl-C en run.py."""
    kw = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    proc = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                            errors="replace", env=env, **kw)
    try:
        out, err = proc.communicate(input=stdin, timeout=timeout)
        return proc.returncode, out, err
    except subprocess.TimeoutExpired:
        kill_tree(proc)
        try:
            out, err = proc.communicate(timeout=10)  # recoge la salida parcial para el log
        except subprocess.TimeoutExpired:
            proc.kill()
            out, err = "", ""
        return "timeout", out or "", err or ""


def quota_hit(text, patterns):
    """True si algún regex de safety.quota_patterns coincide (sin distinguir mayúsculas). Un regex inválido se
    ignora y se avisa una sola vez."""
    for p in patterns or []:
        try:
            if re.search(p, text, re.IGNORECASE):
                return True
        except re.error as e:
            if p not in _BAD_QUOTA:
                _BAD_QUOTA.add(p)
                print(f"  aviso: safety.quota_patterns tiene un regex inválido {p!r}: {e}", file=sys.stderr)
    return False


def launch(sp, template, root, dry, sf=None):
    """sf es el bloque `safety` completado (safety.get) o None: sin él, comportamiento de siempre
    (sin timeout, sin costo estimado y sin libro central)."""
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
    for name in (sf or {}).get("scrub_env") or []:  # p. ej. GH_TOKEN: que un test del repo no pueda hacer push autenticado
        env.pop(name, None)
    code, out, err = run_agent(cmd, sp["cwd"], stdin, env, (sf or {}).get("spawn_timeout_sec"))
    (logs / f"{sp['agent']}-a{sp['attempt']}-{stamp}.log").write_text(out + "\n--- stderr ---\n" + err, encoding="utf-8")
    data = {}
    try:
        d = json.loads(out)
        data = d if isinstance(d, dict) else {}
    except ValueError:
        pass
    # límite de uso de Pro: solo con patrones configurados, un spawn fallido y sin timeout (un timeout no es la cuota)
    quota = bool(sf and sf.get("quota_patterns") and code != "timeout" and (code != 0 or data.get("is_error"))
                 and quota_hit(out + "\n" + err, sf["quota_patterns"]))
    usd = data.get("total_cost_usd")
    measured = isinstance(usd, (int, float)) and not isinstance(usd, bool) and code != "timeout"
    estimated = False
    if quota:
        usd, measured = 0.0, False  # un golpe de cuota no gasta: sin USD estimado, para no disparar el tope antes de quota_max_hits
    elif not measured:
        usd = None
        est = ((sf or {}).get("budget") or {}).get("unmeasured_usd_per_spawn")
        if sf and isinstance(est, (int, float)) and not isinstance(est, bool):
            usd, estimated = float(est), True  # estimación fija configurable: nunca "gratis"
    line = {"at": safety.now_iso(), "stage": sp.get("stage"), "agent": sp["agent"], "model": sp["model_id"],
            "attempt": sp["attempt"], "exit": code, "seconds": round(time.time() - t0, 1), "usd": usd,
            "measured": measured, "estimated": estimated, "usage": data.get("usage"),
            "is_error": data.get("is_error"), "stderr_tail": err.splitlines()[-20:]}
    with _WRITE:  # orden fijo: primero costs.jsonl (fuente del tope por job), después spend.jsonl (día y semana)
        with open(jd / "costs.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(line, ensure_ascii=False) + "\n")
        if sf:
            safety.append_spend(root / "factory", {**line, "job": sp["job"]})
    cost = "" if usd is None else (f" ~${usd:.2f} (estimado)" if estimated else f" ${usd:.3f}")
    print(f"  {sp['job']} · {sp['agent']} ({sp['model']}) exit={code}{cost}")
    if quota:  # fuera de _WRITE: quota-hit toma el candado de la fábrica y no debe bloquear a los demás hilos
        try:
            key = Path(sp["output"]).relative_to(jd).as_posix()
        except ValueError:
            key = sp["output"]
        r = subprocess.run([sys.executable, str(BIN / "job.py"), "quota-hit", sp["job"], "--output", key], cwd=str(root),
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(f"  {sp['job']} · límite de uso de Pro: " + (r.stdout.strip() or r.stderr.strip() or f"quota-hit salió con {r.returncode}"))


def wait_all(running):
    """Espera a todos los hilos e imprime un latido por cada spawn en vuelo cada HEARTBEAT_SEC."""
    beat = time.time() + HEARTBEAT_SEC
    while any(t.is_alive() for t, _, _ in running):
        for t, _, _ in running:
            if t.is_alive():
                t.join(timeout=1)
                break
        if time.time() >= beat:
            for t, sp, t0 in running:
                if t.is_alive():
                    print(f"  … {sp['job']} · {sp['agent']} lleva {int((time.time() - t0) // 60)} min")
            beat += HEARTBEAT_SEC


def main(argv):
    once, dry = "--once" in argv, "--dry-run" in argv
    root = repo()
    cfg = json.loads((root / "factory" / "config.json").read_text(encoding="utf-8"))
    sf = safety.get(cfg)  # None si la config no tiene bloque `safety`: comportamiento de siempre
    if cfg.get("policy", {}).get("autonomy") == "autonomous":  # solo arranca si doctor valida las precondiciones
        chk = subprocess.run([sys.executable, str(BIN / "job.py"), "doctor", "--check", "autonomy"],
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        if chk.returncode != 0:
            sys.exit("policy.autonomy=autonomous no se cumple; run.py no arranca:\n" + (chk.stdout + chk.stderr).strip())
    harness = cfg.get("harness", "claude")
    template = cfg["runner"].get(harness) or cfg["runner"]["claude"]  # "dual" ejecuta con Claude
    last_wait = {}
    quota_noted = False
    last_progress = time.time()
    idle_max = (sf or {}).get("run_max_idle_sec")
    while True:
        out = tick_all()
        for line in out.get("log", []):
            print(line)
        if out.get("log") or out.get("spawn"):
            last_progress = time.time()
        if out.get("quota_wait"):  # la ventana de Pro dura más que run_max_idle_sec: no rendirse mientras se espera
            if not quota_noted:
                print("  esperando el reinicio de la ventana de Pro (`factory/bin/job why <id>` da la hora estimada)")
                quota_noted = True
            last_progress = time.time()
        else:
            quota_noted = False
        waiting = {w["job"]: w.get("reason") for w in out.get("waiting", [])}
        for job, why in waiting.items():  # explica la espera solo cuando cambia
            if last_wait.get(job) != why:
                print(f"  esperando: {job}: {why}")
        last_wait = waiting
        spawns = out.get("spawn", [])
        if spawns:
            running = []
            for sp in spawns:
                t = threading.Thread(target=launch, args=(sp, template, root, dry, sf))
                running.append((t, sp, time.time()))
                t.start()
            wait_all(running)  # WAIT FOR ALL
        if out.get("done") or once or dry:
            break
        if not spawns:
            if idle_max and time.time() - last_progress > idle_max:
                print(f"run.py se rinde: {int(time.time() - last_progress)} s sin actividad de ningún job "
                      f"(safety.run_max_idle_sec={idle_max}). Mira `factory/bin/job status --stuck` y `factory/bin/job why <id>`.", file=sys.stderr)
                sys.exit(2)
            time.sleep(5)  # solo hay esperas (locks/slots): no quemar CPU
    subprocess.run([sys.executable, str(BIN / "job.py"), "summary"])


if __name__ == "__main__":
    main(sys.argv[1:])
