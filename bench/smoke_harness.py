#!/usr/bin/env python3
"""PR 0: una llamada real mínima por harness (aquí solo `claude`) que responde, con datos y no con
suposiciones, las preguntas abiertas del diseño (docs/designs/factory-trustworthy.md):

  * ¿llega `agent_type` en la entrada del hook con `claude -p --agent X`?
  * ¿hereda el hook las variables FACTORY_* del proceso padre?
  * ¿existe `--max-budget-usd` en el `claude` instalado?
  * ¿qué campos trae la salida JSON (costo, usage, is_error, permission_denials)?
  * ¿excluyen dos procesos un candado de archivo sobre este sistema de archivos (p. ej. /mnt/c)?

Uso (desde la raíz del repo):
  python bench/smoke_harness.py --self-test                    # sin API ni costo: verifica el propio arnés
  python bench/smoke_harness.py --dry-run                      # muestra el comando, sin llamar a la API
  FACTORY_BENCH=1 python bench/smoke_harness.py --harness claude   # UNA llamada real (tope 0,50 USD)

Solo biblioteca estándar, Python 3.9+. Nunca corre en el CI.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parent.parent))  # software_factory (mapa harness -> carpeta de perfiles)
import _common as C  # noqa: E402

PROMPT = ("Haz exactamente dos cosas y nada más: (1) crea el archivo probe.txt con el texto ok "
          "usando la herramienta Write; (2) ejecuta `echo probe` con la herramienta Bash.")
DEFAULT_MODEL = "claude-haiku-5-5"
PROBE_HOOK = C.HERE / "probe_hook.py"


def claude_flags_help():
    try:
        r = subprocess.run(["claude", "--help"], capture_output=True, text=True, timeout=30, encoding="utf-8", errors="replace")
        return r.stdout + r.stderr
    except (OSError, subprocess.TimeoutExpired):
        return ""


def build_cmd(model, max_usd, has_budget_flag):
    # --setting-sources project: ignora los hooks globales del dueño para no contaminar la prueba.
    # --allowedTools es variádico: el prompt va por stdin para que no lo consuma.
    cmd = ["claude", "-p", "--agent", "probe", "--model", model, "--output-format", "json",
           "--permission-mode", "acceptEdits", "--allowedTools", "Bash,Write",
           "--setting-sources", "project", "--no-session-persistence"]
    if has_budget_flag:
        cmd += ["--max-budget-usd", f"{max_usd:.2f}"]
    return cmd


def run_claude(repo, probe_out, model, max_usd, timeout, budget, has_budget_flag):
    budget.before_call()
    env = dict(os.environ, FACTORY_AGENT="probe", FACTORY_JOB="smoke", PROBE_OUT=str(probe_out))
    cmd = build_cmd(model, max_usd, has_budget_flag)
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=str(repo), input=PROMPT, env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        exit_code, stdout, stderr = str(r.returncode), r.stdout, r.stderr
    except subprocess.TimeoutExpired as e:
        exit_code, stdout, stderr = "timeout", (e.stdout or ""), (e.stderr or "")
        if isinstance(stdout, bytes):
            stdout = stdout.decode("utf-8", "replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode("utf-8", "replace")
    data = C.parse_claude_json(stdout)
    budget.add(data.get("total_cost_usd"))
    return exit_code, data, stdout, stderr, round(time.time() - t0, 1), cmd


def smoke_claude(args):
    flags_help = claude_flags_help()
    if not flags_help:
        sys.exit("No encuentro el binario `claude` (¿está en el PATH?).")
    has_budget = "--max-budget-usd" in flags_help
    budget = C.Budget(args.max_usd)
    work = Path(tempfile.mkdtemp(prefix="factory-bench-work-"))
    probe_out = work / "probe.jsonl"
    repo = C.make_repo(work, PROBE_HOOK, probe_out)
    try:
        lock_repo = C.probe_lock(repo)
        lock_cwd = C.probe_lock(Path.cwd())
        exit_code, data, stdout, stderr, secs, cmd = run_claude(
            repo, probe_out, args.model, args.max_usd, args.timeout, budget, has_budget)
        recs = C.read_probe(probe_out)
        cells = C.summarize(data, recs, repo, flags_help)
        row = {"harness": "claude", "modelo": args.model, "exit": exit_code, "segundos": secs,
               "candado": "ok" if lock_repo["ok"] and lock_cwd["ok"] else "falla",
               "candado_repo_temporal": lock_repo["detalle"], "candado_dir_actual": lock_cwd["detalle"],
               **cells}
        # Una tabla sin celdas vacías es el criterio de aprobación del PR 0.
        row = {k: (v if str(v) != "" else "vacio") for k, v in row.items()}
        out = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "comando": cmd,
               "claude_version": subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip(),
               "resultado": row, "registros_del_hook": recs, "stderr_cola": stderr.splitlines()[-20:],
               "gasto_usd": round(budget.spent, 4)}
        C.RESULTS.mkdir(exist_ok=True)
        dest = C.RESULTS / f"smoke-{datetime.now().strftime('%Y%m%dT%H%M%S')}.json"
        dest.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        width = max(len(k) for k in row)
        print()
        for k, v in row.items():
            print(f"  {k.ljust(width)}  {v}")
        print(f"\nResultado guardado en {dest}")
        if budget.spent > budget.max_usd:
            sys.exit(f"ERROR: el gasto ({budget.spent:.4f} USD) superó --max-usd ({budget.max_usd:.2f}).")
    finally:
        if not args.keep:
            C.cleanup(work)


OTHER = ("opencode", "codex", "antigravity", "pi")


def other_command(harness, model_id, repo):
    """El comando de config.runner.<harness> con los mismos sustitutos que usa factory/bin/run.py (se carga por ruta:
    `import run` encontraría bench/run.py)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("factory_run", C.HERE.parent / "factory" / "bin" / "run.py")
    mod = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(mod)
    cfg = json.loads((C.HERE.parent / "factory" / "config.json").read_text(encoding="utf-8"))
    sp = {"agent": "probe", "model": "haiku", "model_id": model_id, "prompt": PROMPT, "cwd": str(repo)}
    return mod.build_cmd(cfg["runner"][harness], sp, Path(repo) / "probe.prompt.md", repo)


def smoke_other(args):
    """PR 9: una llamada real con otro harness. No hay hook equivalente que registrar ni costo medible: la tabla solo dice si
    el CLI corrió, si creó el artefacto y cuánto tardó. No limita el gasto (solo el timeout): úsalo con un modelo barato."""
    from software_factory import cli  # noqa: WPS433  (el mapa harness -> carpeta de perfiles)
    cfg = json.loads((C.HERE.parent / "factory" / "config.json").read_text(encoding="utf-8"))
    model_id = args.model if args.model != DEFAULT_MODEL else cfg.get(f"models_{args.harness}", {}).get("haiku", "")
    work = Path(tempfile.mkdtemp(prefix="factory-bench-work-"))
    repo = C.make_repo(work, PROBE_HOOK, work / "probe.jsonl")
    try:
        agents = repo / cli.HARNESSES[args.harness]
        agents.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(repo / ".claude" / "agents" / "probe.md", agents / "probe.md")
        cmd, stdin = other_command(args.harness, model_id, repo)
        if shutil.which(cmd[0]) is None:
            sys.exit(f"No encuentro `{cmd[0]}` en el PATH: instala el CLI de {args.harness} o corre solo --dry-run.")
        env = dict(os.environ, FACTORY_AGENT="probe", FACTORY_JOB="smoke")
        t0 = time.time()
        try:
            r = subprocess.run(cmd, cwd=str(repo), input=stdin, env=env, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=args.timeout)
            exit_code, out, err = str(r.returncode), r.stdout, r.stderr
        except subprocess.TimeoutExpired:
            exit_code, out, err = "timeout", "", ""
        probe = repo / "probe.txt"
        row = {"harness": args.harness, "modelo": model_id or "(predeterminado del harness)", "exit": exit_code,
               "segundos": round(time.time() - t0, 1),
               "artefacto": "si" if probe.is_file() and probe.read_text(encoding="utf-8").strip() == "ok" else "no",
               "costo": "no medido", "hook": "no aplica (sin hook en este harness)"}
        out_json = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "comando": cmd, "resultado": row,
                    "stdout_cola": out.splitlines()[-20:], "stderr_cola": err.splitlines()[-20:]}
        C.RESULTS.mkdir(exist_ok=True)
        dest = C.RESULTS / f"smoke-{args.harness}-{datetime.now().strftime('%Y%m%dT%H%M%S')}.json"
        dest.write_text(json.dumps(out_json, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        width = max(len(k) for k in row)
        print()
        for k, v in row.items():
            print(f"  {k.ljust(width)}  {v}")
        print(f"\nResultado guardado en {dest}")
    finally:
        if not args.keep:
            C.cleanup(work)


def self_test():
    """Verifica el propio arnés sin API ni costo."""
    errs = []
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        # 1) probe_hook registra la entrada y el entorno
        out = td / "p.jsonl"
        env = dict(os.environ, PROBE_OUT=str(out), FACTORY_AGENT="probe", FACTORY_JOB="smoke", OTRA="x")
        r = subprocess.run([sys.executable, str(PROBE_HOOK)], input=json.dumps(
            {"tool_name": "Bash", "agent_type": "probe", "tool_input": {"command": "echo probe"}}),
            env=env, text=True, capture_output=True)
        recs = C.read_probe(out)
        if r.returncode != 0 or len(recs) != 1:
            errs.append(f"probe_hook: exit={r.returncode}, registros={len(recs)}")
        else:
            if recs[0]["stdin"].get("agent_type") != "probe":
                errs.append("probe_hook no registró agent_type")
            if recs[0]["env"].get("FACTORY_AGENT") != "probe" or "OTRA" in recs[0]["env"]:
                errs.append("probe_hook registró un entorno incorrecto")
        # entrada que no es JSON: no debe fallar
        r2 = subprocess.run([sys.executable, str(PROBE_HOOK)], input="no json", env=env, text=True, capture_output=True)
        if r2.returncode != 0:
            errs.append("probe_hook falla con entrada no JSON")
        # línea truncada: el lector la ignora
        with open(out, "a", encoding="utf-8") as fh:
            fh.write('{"stdin": {"a"')
        if len(C.read_probe(out)) != 2:
            errs.append("read_probe no ignora la línea truncada")
        # 2) repo temporal con settings válido
        repo = C.make_repo(td, PROBE_HOOK, td / "q.jsonl")
        st = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        if st["hooks"]["PreToolUse"][0]["matcher"] != "Write|Bash":
            errs.append("settings.json del repo temporal sin el matcher esperado")
        if not (repo / ".claude" / "agents" / "probe.md").is_file():
            errs.append("falta el perfil probe.md")
        # 3) candado de archivo sobre este sistema de archivos
        lk = C.probe_lock(td)
        if not lk["ok"]:
            errs.append(f"probe_lock falló: {lk['detalle']}")
        # 4) parseo y resumen
        sample = {"total_cost_usd": 0.0123, "usage": {"input_tokens": 10, "output_tokens": 5}, "is_error": False,
                  "permission_denials": []}
        (repo / "probe.txt").write_text("ok\n", encoding="utf-8")
        recs2 = [{"stdin": {"tool_name": "Write", "agent_type": "probe"}, "env": {"FACTORY_AGENT": "probe"}}]
        cells = C.summarize(C.parse_claude_json(json.dumps(sample)), recs2, repo, "--max-budget-usd <amount>")
        want = {"artefacto": "si", "costo": "0.0123", "agent_type": "probe", "entorno_heredado": "si",
                "hook_disparo": "si", "max_budget_usd": "existe", "campos_usage": "input_tokens,output_tokens"}
        for k, v in want.items():
            if cells.get(k) != v:
                errs.append(f"summarize[{k}]={cells.get(k)!r}, esperado {v!r}")
        empty = C.summarize({}, [], repo, "")
        if any(str(v) == "" for v in empty.values()):
            errs.append("summarize deja celdas vacías con una salida vacía")
        if empty["costo"] != "no medido" or empty["agent_type"] != "no llego":
            errs.append("summarize no distingue 'no medido' / 'no llego'")
        # 5) tope
        b = C.Budget(0.50)
        b.add(0.30); b.before_call(); b.add(0.30)
        try:
            b.before_call(); errs.append("Budget no se negó tras superar el tope")
        except C.BudgetExceeded:
            pass
        # 6) comando: el prompt no va como argumento (--allowedTools es variádico) y el tope se pasa si existe
        c1 = build_cmd("m", 0.5, True); c2 = build_cmd("m", 0.5, False)
        if "--max-budget-usd" not in c1 or "--max-budget-usd" in c2 or PROMPT in c1:
            errs.append("build_cmd arma mal el comando")
        # 7) los otros harnesses arman su comando desde config.runner con el prompt donde corresponde
        for h in OTHER:
            cmd, stdin = other_command(h, "modelo-x", td)
            if cmd[0] not in {"opencode", "codex", "agy", "pi"} or not (stdin == PROMPT or any(PROMPT in a for a in cmd)):
                errs.append(f"other_command({h}) arma mal el comando: {cmd[:3]}")
    if errs:
        print("SELF-TEST FALLÓ:")
        for e in errs:
            print(" -", e)
        sys.exit(1)
    print("self-test OK (hook, repo temporal, candado, resumen, tope, comando)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--harness", default="claude", choices=["claude", *OTHER],
                    help="claude mide costo y hook; los demás (PR 9) solo dicen si el CLI corrió y creó el artefacto")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--max-usd", type=float, default=0.50)
    ap.add_argument("--timeout", type=int, default=120, help="segundos para la llamada")
    ap.add_argument("--keep", action="store_true", help="conserva el repo temporal")
    ap.add_argument("--dry-run", action="store_true", help="muestra el comando y no llama a la API")
    ap.add_argument("--self-test", action="store_true", help="verifica el arnés sin API ni costo")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if args.dry_run and args.harness != "claude":
        cfg = json.loads((C.HERE.parent / "factory" / "config.json").read_text(encoding="utf-8"))
        mid = args.model if args.model != DEFAULT_MODEL else cfg.get(f"models_{args.harness}", {}).get("haiku", "")
        cmd, stdin = other_command(args.harness, mid, Path.cwd())
        print(f"Comando de {args.harness}:\n ", " ".join(cmd[:-1] + [cmd[-1][:80] + ("…" if len(cmd[-1]) > 80 else "")]))
        print("Prompt por stdin." if stdin else "Prompt en los argumentos.")
        print("Sin hook ni costo medible: el único límite es --timeout.")
        return
    if args.dry_run:
        has = "--max-budget-usd" in claude_flags_help()
        print("Comando (el prompt va por stdin):\n ", " ".join(build_cmd(args.model, args.max_usd, has)))
        print("Entorno extra: FACTORY_AGENT=probe FACTORY_JOB=smoke PROBE_OUT=<archivo>")
        print("Prompt:\n ", PROMPT)
        print(f"--max-budget-usd en este claude: {'existe' if has else 'no existe'} | tope del script: {args.max_usd:.2f} USD")
        return
    C.require_bench()
    smoke_claude(args) if args.harness == "claude" else smoke_other(args)


if __name__ == "__main__":
    main()
