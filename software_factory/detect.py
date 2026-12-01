"""`software-factory init`: detecta el stack del repo y propone config.json + checks.sh."""
import json
import re
import shlex
import subprocess
from pathlib import Path


def _git(root, *a):
    r = subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, encoding="utf-8")
    return r.stdout.strip() if r.returncode == 0 else ""


def _read(p):
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _git_info(root):
    url = _git(root, "remote", "get-url", "origin")
    base = _git(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").removeprefix("origin/")
    base = base or _git(root, "branch", "--show-current") or "main"
    return {"base_branch": base, "remote": "origin", "mode": "github" if "github.com" in url else "local"}


def _python(root):
    py = _read(root / "pyproject.toml")
    req = py + _read(root / "requirements.txt") + _read(root / "requirements-dev.txt")
    uv = (root / "uv.lock").exists() or "[tool.uv" in py
    poetry = (root / "poetry.lock").exists() or "[tool.poetry" in py
    run = "uv run " if uv else "poetry run " if poetry else ""
    boot = "uv sync --frozen" if (root / "uv.lock").exists() else "uv sync" if uv else \
        "poetry install" if poetry else "pip install -r requirements.txt" if (root / "requirements.txt").exists() else ""
    has = lambda t: re.search(rf"\b{t}\b", req) is not None  # noqa: E731
    pt = f"{run}pytest"
    full = [("Unit", f"{pt} tests/unit -q --tb=short") if (root / "tests/unit").is_dir() else ("Tests", f"{pt} -q --tb=short")]
    steps = []
    if has("ruff"):
        steps.append(("Lint & format", f"{run}ruff check . && {run}ruff format --check ."))
    if has("pyright"):
        steps.append(("Typecheck", f"{run}pyright"))
    elif has("mypy"):
        steps.append(("Typecheck", f"{run}mypy ."))
    steps += full if has("pytest") or (root / "tests").is_dir() else []
    integ = [("Integration", f"{pt} tests/integration -q --tb=short")] if (root / "tests/integration").is_dir() else []
    return {"stack": "python", "bootstrap": boot, "fast": steps, "full_only": integ,
            "holdout": f'{pt} "$HOLDOUT_DIR" -q --tb=short'}


def _node(root):
    pkg = json.loads(_read(root / "package.json") or "{}")
    sc = pkg.get("scripts", {})
    pm, ci = next(((m, c) for f, m, c in (("pnpm-lock.yaml", "pnpm", "pnpm install --frozen-lockfile"),
                                          ("yarn.lock", "yarn", "yarn install --frozen-lockfile"),
                                          ("package-lock.json", "npm", "npm ci")) if (root / f).exists()),
                  ("npm", "npm install"))
    run = "npm run" if pm == "npm" else pm
    pick = lambda *names: next((n for n in names if n in sc), None)  # noqa: E731
    steps = [(label, f"{run} {n}") for label, n in
             (("Lint", pick("lint")), ("Typecheck", pick("typecheck", "type-check", "tsc")), ("Unit", pick("test:unit", "test")))
             if n]
    integ = [("Integration", f"{run} {n}") for n in [pick("test:integration", "test:e2e")] if n]
    return {"stack": "node", "bootstrap": ci, "fast": steps, "full_only": integ, "holdout": ""}


def _go(root):
    return {"stack": "go", "bootstrap": "go mod download",
            "fast": [("Lint", 'test -z "$(gofmt -l .)" && go vet ./...'), ("Unit", "go test ./...")],
            "full_only": [], "holdout": ""}


def _rust(root):
    return {"stack": "rust", "bootstrap": "cargo fetch",
            "fast": [("Lint", "cargo fmt --check && cargo clippy -- -D warnings"), ("Unit", "cargo test")],
            "full_only": [], "holdout": ""}


def detect(root):
    root = Path(root)
    for marker, fn in (("package.json", _node), ("go.mod", _go), ("Cargo.toml", _rust)):
        if (root / marker).exists():
            stack = fn(root)
            break
    else:
        stack = _python(root) if any((root / f).exists() for f in ("pyproject.toml", "requirements.txt", "setup.py")) else None
    if stack is None:
        return None
    return {**stack, "project": re.sub(r"[^\w.-]+", "-", root.name), **_git_info(root)}


FSTEP_SH = r'''# --- fstep (begin): ejecuta un paso y lo reporta en $FACTORY_CHECKS_REPORT (docs/designs/factory-trustworthy.md, sección 3)
FALLO=0
_sum_passed() { awk '{ while (match($0, /[0-9]+ passed/)) { s += substr($0, RSTART, RLENGTH - 7); f = 1; $0 = substr($0, RSTART + RLENGTH) } } END { if (f) print s + 0 }'; }
contar_tests() {  # tipo comando archivo: imprime el conteo de tests ejecutados, o "unknown" si no se puede leer
  local tipo=$1 cmd=$2 f=$3 n=""
  if [ "$tipo" != test ]; then echo unknown; return 0; fi
  if [ "$cmd" = go ]; then grep -c '"Action":"pass".*"Test":' "$f" || true; return 0; fi
  n=$({ grep -E '^Tests:' "$f" || true; } | _sum_passed)  # jest y vitest
  if [ -z "$n" ]; then n=$({ grep -E 'test result: ok\.' "$f" || true; } | _sum_passed); fi  # cargo test
  if [ -z "$n" ]; then n=$(_sum_passed < "$f"); fi  # pytest
  echo "${n:-unknown}"
}
fstep() {  # fstep <lint|typecheck|test> <etiqueta> <comando...>
  local tipo=$1 etiqueta=$2; shift 2
  local salida codigo conteo; salida=$(mktemp)
  if [ "$tipo" = test ] && [ "${1:-}" = go ]; then set -- "$@" -json; fi
  set +e; "$@" 2>&1 | tee "$salida"; codigo=${PIPESTATUS[0]}; set -e
  conteo=$(contar_tests "$tipo" "${1:-}" "$salida")
  if [ -n "${FACTORY_CHECKS_REPORT:-}" ]; then
    printf '%s\t%s\t%s\t%s\n' "$tipo" "$etiqueta" "$codigo" "$conteo" >> "$FACTORY_CHECKS_REPORT"
  fi
  rm -f "$salida"
  if [ "$codigo" -ne 0 ]; then
    if [ "${FACTORY_CANARY:-}" = 1 ]; then FALLO=1; else return "$codigo"; fi
  fi
}
# --- fstep (end)'''
TEMPLATE_MARK = "# FACTORY-TEMPLATE-UNCONFIGURED"
LABEL_TYPE = {"Lint & format": "lint", "Lint": "lint", "Typecheck": "typecheck",
              "Unit": "test", "Tests": "test", "Integration": "test"}


def _split_and(cmd):
    """Divide un comando compuesto por ` && ` de primer nivel (fuera de comillas y de $( ))."""
    parts, cur, q, depth, i = [], "", None, 0, 0
    while i < len(cmd):
        c = cmd[i]
        if q:
            q = None if c == q else q
        elif c in "'\"":
            q = c
        elif cmd.startswith("$(", i):
            depth += 1
        elif c == ")" and depth:
            depth -= 1
        elif cmd.startswith(" && ", i) and depth == 0:
            parts.append(cur)
            cur, i = "", i + 4
            continue
        cur += c
        i += 1
    parts.append(cur)
    return [x.strip() for x in parts if x.strip()]


def _fstep_lines(label, cmd):
    tipo = LABEL_TYPE.get(label, "test")
    parts = _split_and(cmd)
    out = []
    for i, part in enumerate(parts, 1):
        lab = label if len(parts) == 1 else f"{label} ({i}/{len(parts)})"
        arg = "bash -c " + shlex.quote(part) if any(ch in part for ch in "$\"'`><|;&()") else part
        out.append(f'fstep {tipo} "{lab}" {arg}')
    return out


def render_checks(d):
    steps = d["fast"] + d["full_only"]
    n = len(steps)
    head = ["#!/usr/bin/env bash",
            "# factory/checks.sh — generado por `software-factory init` (stack: %s); edítalo con tus comandos reales." % d["stack"],
            "# Lo ejecuta factory/bin/job en el gate, SIEMPRE desde el checkout principal.",
            "#   --full  todo (gate)      --fast  sin integración (verificación local del implementador)",
            "# Cada paso va con fstep <lint|typecheck|test> <etiqueta> <comando>: así la gate sabe qué se verificó.",
            "set -euo pipefail", 'MODE="${1:---full}"', "", FSTEP_SH, ""]
    if not steps:
        return "\n".join(head + [TEMPLATE_MARK, 'echo "no checks configured: edita factory/checks.sh con los comandos de tu proyecto" >&2', "exit 1"]) + "\n"
    out = list(head)
    for i, (label, cmd) in enumerate(steps, 1):
        lines = [f'echo "[{i}/{n}] {label}"'] + _fstep_lines(label, cmd)
        if (label, cmd) in d["full_only"]:
            out.append('if [[ "$MODE" == "--full" ]]; then\n  ' + "\n  ".join(lines) + "\nfi")
        else:
            out.extend(lines)
    out.append('if [ "$FALLO" = 1 ]; then exit 1; fi')
    out.append('echo "checks.sh ($MODE): ALL GREEN"')
    return "\n".join(out) + "\n"


def apply_config(cfg, d):
    cfg.update(project=d["project"], mode=d["mode"], base_branch=d["base_branch"], remote=d["remote"])
    cfg["commands"].update(bootstrap=d["bootstrap"], holdout=d["holdout"])
    return cfg
