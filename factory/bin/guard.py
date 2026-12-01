#!/usr/bin/env python3
"""factory/bin/guard — hook PreToolUse de Claude Code (Agentic Software Factory v4).

Convierte allowed_paths en una regla aplicada, no solo en una instrucción:
  * Nadie (ni el orquestador) escribe archivos de estado: job.json, gate.json, checks.md, build.md...
  * Cada subagente solo escribe su propio artefacto en factory/jobs/<id>/.
  * Dentro de un worktree: revisores, intake, spec-writer y approver no escriben nada;
    un implementador solo escribe dentro de los allowed_paths de SU tarea actual.
  * Nadie toca rutas protegidas dentro de un worktree.
Exit 2 bloquea la herramienta y Claude recibe el motivo por stderr.

Dos modos (docs/designs/factory-trustworthy.md, sección 5):
  * Sin bloque `safety` en factory/config.json: el guard de siempre (arriba). Fuera de la fábrica
    (tu trabajo normal en el checkout principal) no interviene.
  * Con bloque `safety`: además, para los AGENTES DE LA FÁBRICA (los que lanza run.py, identificados por
    la variable FACTORY_AGENT o por agent_type):
      - falla cerrado: JSON inválido, config ilegible o cualquier excepción interna terminan en exit 2;
      - Write/Edit se deniega por defecto fuera de su artefacto y de los allowed_paths de su tarea,
        incluido el checkout principal;
      - Bash solo admite los comandos de safety.guard.bash_allow para su rol (lista de permitidos);
      - cada denegación queda en factory/jobs/<id>/guard.log.
    No es un sandbox: un comando permitido (p. ej. bash factory/checks.sh --fast) ejecuta código del repo.
"""
import json
import os
import re
import shlex
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True  # no dejar factory/bin/__pycache__ (ensuciaría el checkout principal)
import safety  # noqa: E402

for _s in (sys.stdin, sys.stdout, sys.stderr):  # Windows usa cp1252 por defecto
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

SCRIPT_OWNED = {"job.json", "gate.json", "checks.md", "checks.log", "build.md",
                "merge-checks.md", "merge-checks.log", "human-approval.md",
                "needs-human.md", "issue.md", "tasks-errors.md", "active-locks.json", "merge.md",
                "errors.log", "review.md", "guard.log", "costs.jsonl"}
STATE_RE = re.compile(r"(job|gate)\.json|checks\.md|build\.md|active-locks\.json")
WRITE_CMD_RE = re.compile(r"(>|\btee\b|\bsed\s+-i|\bmv\b|\bcp\b|\brm\b|\btruncate\b|python3?\s+-c)")
SPECIAL_ROLES = ("intake", "spec-writer", "approver")

# Opciones de git permitidas por verbo; cualquier otra opción (incluidas abreviaturas y formas
# pegadas como --outp= o -ofile) se deniega. Los argumentos que no empiezan por "-" pasan por la regla de rutas.
GIT_OPTS = {
    "status": {"-s", "--short", "-b", "--branch", "--porcelain", "--"},
    "diff": {"--stat", "--name-only", "--name-status", "--cached", "--staged", "--no-color", "--"},
    "log": {"--oneline", "--stat", "--name-only", "--no-color", "--"},
    "show": {"--stat", "--name-only", "--no-color", "--"},
}
LOG_N = re.compile(r"^-n\d+$")
DRIVE = re.compile(r"^[A-Za-z]:[\\/]")

_LOG = {}  # contexto para guard.log: se llena cuando ya se sabe el job y el rol


def deny(msg):
    print(f"factory guard: {msg}", file=sys.stderr)
    _write_log(msg)
    sys.exit(2)


def _write_log(msg):
    jd = _LOG.get("jobdir")
    if not jd:
        return
    try:
        line = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "job": _LOG.get("job"),
                "agent": _LOG.get("agent"), "role": _LOG.get("role"), "tool": _LOG.get("tool"),
                "rule": msg, "input": str(_LOG.get("input", ""))[:300]}
        with open(Path(jd) / "guard.log", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(line, ensure_ascii=False) + "\n")
    except OSError:
        pass  # el log nunca debe cambiar la decisión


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


# ----------------------------------------------------------------------------
# Bash: lista de permitidos por rol
# ----------------------------------------------------------------------------
def shell_issue(raw):
    """Devuelve el motivo si el comando usa algo que no se analiza (operadores, sustituciones...)."""
    if "\n" in raw or "\r" in raw:
        return "salto de línea o heredoc"
    q, i = None, 0
    while i < len(raw):
        c = raw[i]
        if q == "'":
            if c == "'":
                q = None
        elif q == '"':
            if c == '"':
                q = None
            elif c == "\\":
                i += 1
            elif c == "`":
                return "sustitución de comandos (`)"
            elif c == "$":
                return "expansión de variables o comandos ($)"
        else:
            if c == "\\":
                i += 1
            elif c in "'\"":
                q = c
            elif c in ";&|<>()`":
                return f"operador de shell '{c}'"
            elif c == "$":
                return "expansión de variables o comandos ($)"
        i += 1
    return "comillas sin cerrar" if q else None


def match_allow(tokens, patterns):
    """Un permiso es un argv exacto; un '*' final admite argumentos extra (que luego revisa arg_issue)."""
    for pat in patterns:
        if pat and pat[-1] == "*":
            fixed = pat[:-1]
            if tokens[:len(fixed)] == fixed:
                return pat, tokens[len(fixed):]
        elif tokens == pat:
            return pat, []
    return None, None


def arg_issue(arg, verb, bases, cwd):
    if arg.startswith("-"):
        if arg in GIT_OPTS.get(verb, ()) or (verb == "log" and LOG_N.match(arg)):
            return None
        return f"opción no permitida para git {verb}: {arg}"
    if arg.startswith("~") or "$" in arg:
        return f"ruta con ~ o $: {arg}"
    drive = bool(DRIVE.match(arg))
    if drive and os.name != "nt":
        return f"ruta absoluta de Windows: {arg}"
    if os.path.isabs(arg) or drive or ".." in re.split(r"[\\/]", arg):
        real = Path(os.path.realpath(arg if (os.path.isabs(arg) or drive) else os.path.join(cwd, arg)))
        if not any(real == b or b in real.parents for b in bases):
            return f"ruta fuera del worktree y de la carpeta del job: {arg}"
    return None


def bash_issue(raw, role, sf, bases, cwd):
    """None si el comando está permitido para el rol; si no, el motivo (con los patrones permitidos)."""
    pats = (sf.get("guard", {}).get("bash_allow", {}) or {}).get(role, [])
    shown = "; ".join(" ".join(p) for p in pats) or "ninguno"
    why = shell_issue(raw)
    if why:
        return f"{why}; permitido para {role}: {shown}"
    try:
        tokens = shlex.split(raw, posix=True)
    except ValueError as e:
        return f"comando no analizable ({e}); permitido para {role}: {shown}"
    if not tokens:
        return f"comando vacío; permitido para {role}: {shown}"
    pat, rest = match_allow(tokens, pats)
    if pat is None:
        return f"comando fuera de la lista de permitidos; permitido para {role}: {shown}"
    verb = tokens[1] if tokens[0] == "git" and len(tokens) > 1 else ""
    for a in rest:
        why = arg_issue(a, verb, bases, cwd)
        if why:
            return f"{why}; permitido para {role}: {shown}"
    return None


# ----------------------------------------------------------------------------
def main():
    try:
        _main()
    except SystemExit:
        raise
    except Exception as e:  # falla cerrado solo para agentes de la fábrica
        if os.environ.get("FACTORY_AGENT"):
            deny(f"error interno del guard ({type(e).__name__}: {e}); se bloquea por seguridad")
        sys.exit(0)


def _main():
    env_agent = os.environ.get("FACTORY_AGENT", "")
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, dict):
            raise ValueError("la entrada no es un objeto JSON")
    except Exception:
        if env_agent:
            deny("la entrada del hook no es JSON válido")
        sys.exit(0)
    tool = data.get("tool_name", "")
    tin = data.get("tool_input") or {}
    agent_type = data.get("agent_type") or ""
    cwd = data.get("cwd") or os.getcwd()
    repo = repo_root(cwd)
    if not repo:
        if env_agent:
            deny("no se encontró el repositorio de la fábrica")
        sys.exit(0)
    cfg_path = repo / "factory" / "config.json"
    if not cfg_path.is_file():
        sys.exit(0)
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        sf = safety.get(cfg)
    except Exception:
        if env_agent:
            deny("la config de la fábrica es ilegible; rol desconocido, se deniega todo")
        raise
    strict = sf is not None
    jobs_dir = (repo / "factory" / "jobs").resolve()
    impls = set(cfg["agents"]["implementers"])
    reviewers = {v["agent"]: k for k, v in cfg["agents"]["reviewers"].items()}
    readonly_in_wt = {"intake", "spec-writer", "approver", *reviewers}
    factory_agents = impls | readonly_in_wt

    # Identidad. Sin bloque safety rige solo agent_type (comportamiento de siempre).
    # Con bloque safety, también FACTORY_AGENT (lo fija run.py) y CLAUDE_CODE_AGENT (lo fija Claude Code).
    if strict:
        agent = agent_type or env_agent or os.environ.get("CLAUDE_CODE_AGENT", "")
        is_factory = bool(env_agent) or agent in factory_agents
    else:
        agent, is_factory = agent_type, False
    role = None
    if agent in impls:
        role = "implementer"
    elif agent in reviewers:
        role = "reviewer"
    elif agent in SPECIAL_ROLES:
        role = agent
    fid = os.environ.get("FACTORY_JOB", "")
    job_dir = (jobs_dir / fid) if fid else None
    _LOG.update({"jobdir": job_dir if (job_dir and job_dir.is_dir()) else None, "job": fid or None,
                 "agent": agent or None, "role": role, "tool": tool,
                 "input": tin.get("command") if tool == "Bash" else (tin.get("file_path") or tin.get("path"))})
    if strict and is_factory and role is None:
        deny(f"agente desconocido para la fábrica ({agent or 'sin nombre'}): rol desconocido, se deniega todo")

    if tool == "Bash":
        cmd = tin.get("command", "")
        if STATE_RE.search(cmd) and WRITE_CMD_RE.search(cmd) and "factory/bin/job" not in cmd:
            deny("no se editan archivos de estado de la fábrica desde Bash; usa factory/bin/job")
        if strict and is_factory:
            bases = [Path(os.path.realpath(cwd))]
            if job_dir:
                job = json.loads((job_dir / "job.json").read_text(encoding="utf-8"))
                if job.get("worktree"):
                    bases = [Path(os.path.realpath(job["worktree"]))]
                bases.append(Path(os.path.realpath(job_dir)))
            why = bash_issue(cmd, role, sf, bases, cwd)
            if why:
                deny(why)
        sys.exit(0)

    path = tin.get("file_path") or tin.get("notebook_path") or tin.get("path")
    if not path:
        if strict and is_factory:
            deny("la herramienta no trae una ruta que comprobar")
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
        if strict and is_factory and fid and job.get("id") != fid:
            deny(f"{p} está en el worktree de otro job ({job.get('id')}), no en el tuyo ({fid})")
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
    if strict and is_factory:  # ni carpeta de jobs ni worktree de un job: p. ej. el checkout principal
        deny(f"{path} está fuera del artefacto y del worktree del agente (el checkout principal no se escribe)")
    sys.exit(0)


if __name__ == "__main__":
    main()
