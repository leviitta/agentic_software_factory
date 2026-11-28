#!/usr/bin/env python3
"""factory/bin/guard — hook PreToolUse de Claude Code (Agentic Software Factory v4).

Convierte allowed_paths en una regla aplicada, no solo en una instrucción:
  * Nadie (ni el orquestador) escribe archivos de estado: job.json, gate.json, checks.md, build.md...
  * Cada subagente solo escribe su propio artefacto en factory/jobs/<id>/.
  * Dentro de un worktree: revisores, intake, spec-writer y approver no escriben nada;
    un implementador solo escribe dentro de los allowed_paths de SU tarea actual.
  * Nadie toca rutas protegidas dentro de un worktree.
Exit 2 bloquea la herramienta y Claude recibe el motivo por stderr.
Fuera de la fábrica (tu trabajo normal en el checkout principal) no interviene.
Bash no se puede acotar del todo: el gate (alcance del diff) y el chequeo de integridad
de la revisión son la red de seguridad final.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

for _s in (sys.stdin, sys.stdout, sys.stderr):  # Windows usa cp1252 por defecto
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

SCRIPT_OWNED = {"job.json", "gate.json", "checks.md", "checks.log", "build.md",
                "merge-checks.md", "merge-checks.log", "human-approval.md",
                "needs-human.md", "issue.md", "tasks-errors.md", "active-locks.json", "merge.md"}
STATE_RE = re.compile(r"(job|gate)\.json|checks\.md|build\.md|active-locks\.json")
WRITE_CMD_RE = re.compile(r"(>|\btee\b|\bsed\s+-i|\bmv\b|\bcp\b|\brm\b|\btruncate\b|python3?\s+-c)")


def deny(msg):
    print(f"factory guard: {msg}", file=sys.stderr)
    sys.exit(2)


def norm(p):
    p = str(p or "").strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p.rstrip("/")


def under(rel, pattern):
    rel, pattern = norm(rel), norm(pattern)
    if not rel or not pattern:
        return False
    if any(c in pattern for c in "*?["):
        import fnmatch
        return fnmatch.fnmatch(rel, pattern) or fnmatch.fnmatch(rel, pattern + "/*")
    return rel == pattern or rel.startswith(pattern + "/")


def repo_root(cwd):
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    try:
        common = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout.strip()
        return Path(common).resolve().parent
    except Exception:
        return Path(env).resolve() if env else None


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    tool = data.get("tool_name", "")
    tin = data.get("tool_input") or {}
    agent = data.get("agent_type") or ""
    cwd = data.get("cwd") or os.getcwd()
    repo = repo_root(cwd)
    if not repo:
        sys.exit(0)
    cfg_path = repo / "factory" / "config.json"
    if not cfg_path.is_file():
        sys.exit(0)
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    jobs_dir = (repo / "factory" / "jobs").resolve()
    impls = set(cfg["agents"]["implementers"])
    reviewers = {v["agent"]: k for k, v in cfg["agents"]["reviewers"].items()}
    readonly_in_wt = {"intake", "spec-writer", "approver", *reviewers}
    factory_agents = impls | readonly_in_wt

    if tool == "Bash":
        cmd = tin.get("command", "")
        if STATE_RE.search(cmd) and WRITE_CMD_RE.search(cmd) and "factory/bin/job" not in cmd:
            deny("no se editan archivos de estado de la fábrica desde Bash; usa factory/bin/job")
        sys.exit(0)

    path = tin.get("file_path") or tin.get("notebook_path") or tin.get("path")
    if not path:
        sys.exit(0)
    p = Path(path)
    if not p.is_absolute():
        p = Path(cwd) / p
    p = p.resolve()

    # 1) Carpeta de jobs (artefactos)
    if p == jobs_dir or jobs_dir in p.parents:
        rel = p.relative_to(jobs_dir).parts
        name = p.name
        if name in SCRIPT_OWNED or name.endswith(".lock") or name.endswith(".tmp"):
            deny(f"{name} lo escribe solo factory/bin/job")
        if agent in factory_agents and len(rel) >= 2:
            inner = "/".join(rel[1:])
            allowed = []
            if agent == "intake":
                allowed = [r"intake\.md"]
            elif agent == "spec-writer":
                allowed = [r"spec\.md", r"tasks\.json"]
            elif agent == "approver":
                allowed = [r"attempt-\d+/decision\.md"]
            elif agent in reviewers:
                allowed = [rf"attempt-\d+/review-{re.escape(reviewers[agent])}\.md"]
            elif agent in impls:
                allowed = [r"attempt-\d+/task-[\w.-]+\.md"]
            if not any(re.fullmatch(a, inner) for a in allowed):
                deny(f"{agent} solo puede escribir su artefacto en factory/jobs/<id>/ ({', '.join(allowed)}), no {inner}")
        sys.exit(0)

    # 2) Worktrees de jobs
    for jj in jobs_dir.glob("*/job.json"):
        try:
            job = json.loads(jj.read_text(encoding="utf-8"))
        except Exception:
            continue
        wt = Path(job.get("worktree") or "/nonexistent").resolve()
        if p != wt and wt not in p.parents:
            continue
        rel = str(p.relative_to(wt))
        if any(under(rel, q) for q in cfg.get("protected_paths", [])):
            deny(f"{rel} es una ruta protegida de la fábrica")
        if agent in readonly_in_wt:
            deny(f"{agent} tiene el worktree en solo lectura")
        if agent in impls:
            tid = job.get("current_task")
            tasks_file = jj.parent / "tasks.json"
            tasks = []
            if tasks_file.is_file():
                data_t = json.loads(tasks_file.read_text(encoding="utf-8"))
                tasks = data_t.get("tasks", data_t) if isinstance(data_t, dict) else data_t
            task = next((t for t in tasks if t.get("id") == tid), None)
            if not task:
                deny(f"{job['id']} no tiene una tarea activa para {agent}")
            if task.get("owner_profile") != agent:
                deny(f"la tarea activa {tid} pertenece a {task.get('owner_profile')}, no a {agent}")
            if not any(under(rel, q) for q in task.get("allowed_paths", [])):
                deny(f"{rel} está fuera de los allowed_paths de {tid}: {', '.join(task.get('allowed_paths', []))}")
        sys.exit(0)
    sys.exit(0)


if __name__ == "__main__":
    main()
