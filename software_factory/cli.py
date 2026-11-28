"""software-factory install — copia la fábrica al repo git del usuario (port de install.sh)."""
import argparse
import filecmp
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

_pkg = Path(__file__).parent
# wheel: datos en software_factory/data/ ; checkout de desarrollo: raíz del repo
SRC = _pkg / "data" if (_pkg / "data").is_dir() else _pkg.parent
# harness -> (perfiles de agente en el paquete, destino en el repo)
HARNESSES = {"claude": ".claude/agents", "opencode": ".opencode/agents", "codex": ".codex/agents",
             "antigravity": ".agents/agents", "pi": ".pi/agents"}
GITIGNORE = ["factory/jobs/", ".factory-backup/", ".worktrees/", "graphify-out/"]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="software-factory")
    sub = ap.add_subparsers(dest="cmd", required=True)
    ins = sub.add_parser("install", help="instala la fábrica en un repo git")
    ins.add_argument("dest", nargs="?", default=".")
    ins.add_argument("--harness", default="dual", metavar="LISTA",
                     help="coma-separado entre claude,opencode,codex,antigravity,pi; 'dual'=claude,opencode; 'all'=todos")
    ins.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    chosen = {"dual": "claude,opencode", "all": ",".join(HARNESSES)}.get(a.harness, a.harness).split(",")
    if not chosen or any(h not in HARNESSES for h in chosen):
        sys.exit(f"ERROR: --harness inválido '{a.harness}'. Usa: {', '.join(HARNESSES)}, dual, all")
    chosen = [h for h in HARNESSES if h in chosen]  # orden estable

    try:
        root = Path(subprocess.check_output(
            ["git", "-C", a.dest, "rev-parse", "--show-toplevel"], text=True, stderr=subprocess.DEVNULL).strip())
    except (subprocess.CalledProcessError, FileNotFoundError):
        sys.exit("ERROR: DESTINO debe ser un repo git")
    backup = root / ".factory-backup" / datetime.now().strftime("%Y%m%d-%H%M%S")
    dry = a.dry_run

    def copy(src: Path, rel: str):
        d = root / rel
        if d.is_file() and filecmp.cmp(src, d, shallow=False):
            return print(f"  = {rel}")
        if rel == "factory/config.json" and d.is_file():
            return print(f"  = {rel} (existente, se conserva)")
        if dry:
            return print(f"  ~ {rel} (se respaldaría)" if d.is_file() else f"  + {rel}")
        if d.is_file():
            (backup / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(d, backup / rel)
            print(f"  ~ {rel} (respaldo en {backup.relative_to(root)})")
        else:
            print(f"  + {rel}")
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, d)

    def tree(src: Path, prefix: str):
        for f in sorted(p for p in src.rglob("*") if p.is_file() and p.suffix != ".pyc" and "__pycache__" not in p.parts):
            copy(f, f"{prefix}/{f.relative_to(src).as_posix()}")

    print(f"==> Software Factory → {root} (harness: {', '.join(chosen)})")
    new_cfg = not (root / "factory/config.json").is_file()
    fac = SRC / "factory"
    for f in sorted(p for p in fac.rglob("*") if p.is_file() and p.suffix != ".pyc"
                    and "__pycache__" not in p.parts and p.name != "graphifyignore"):
        copy(f, f"factory/{f.relative_to(fac).as_posix()}")
    # .graphifyignore suele ser del usuario: solo se añaden las líneas que falten
    gfi = root / ".graphifyignore"
    cur = gfi.read_text(encoding="utf-8").splitlines() if gfi.is_file() else []
    add = [l for l in (fac / "graphifyignore").read_text(encoding="utf-8").splitlines() if l and l not in cur]
    print(f"  {'~' if cur else '+'} .graphifyignore ({len(add)} línea(s) nuevas)" if add else "  = .graphifyignore")
    if add and not dry:
        gfi.write_text("\n".join(cur + add) + "\n", encoding="utf-8")
    tree(SRC / "skills" / "software-factory", ".agents/skills/software-factory")
    for h in chosen:
        tree(SRC / "agents" / h, HARNESSES[h])

    print("==> .gitignore")
    gi = root / ".gitignore"
    have = gi.read_text().splitlines() if gi.is_file() else []
    for line in GITIGNORE:
        if line not in have:
            print(f"  + .gitignore: {line}")
            have.append(line)
    if dry:
        return print("Dry-run: nada escrito.")
    gi.write_text("\n".join(have) + "\n")

    if new_cfg:  # el runner usa config.harness; "dual" = Claude + OpenCode (ejecuta con Claude)
        cfgp = root / "factory/config.json"
        cfg = json.loads(cfgp.read_text(encoding="utf-8"))
        cfg["harness"] = "dual" if chosen == ["claude", "opencode"] else chosen[0]
        cfgp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"==> factory/config.json: harness = {cfg['harness']}")
    if "claude" in chosen:
        print("==> Claude Code: symlink de la skill + hook guard (merge en .claude/settings.json)")
        link = root / ".claude/skills/software-factory"
        link.parent.mkdir(parents=True, exist_ok=True)
        try:
            if not (link.exists() or link.is_symlink()):
                link.symlink_to("../../.agents/skills/software-factory")
            elif not link.is_symlink():
                raise OSError  # copia de una instalación anterior: refrescar
        except OSError:  # Windows sin privilegio de symlink: copia
            shutil.copytree(root / ".agents/skills/software-factory", link, dirs_exist_ok=True)
            print("  (sin permiso para symlinks: .claude/skills/software-factory es una copia; se refresca al reinstalar)")
        frag = json.loads((root / "factory/hooks/claude-settings.fragment.json").read_text())
        p = root / ".claude/settings.json"
        cur = json.loads(p.read_text()) if p.is_file() and p.read_text().strip() else {}
        hooks = cur.setdefault("hooks", {}).setdefault("PreToolUse", [])
        if not any("factory/bin/guard" in h.get("command", "") for e in hooks for h in e.get("hooks", [])):
            hooks.extend(frag["hooks"]["PreToolUse"])
        allow = cur.setdefault("permissions", {}).setdefault("allow", [])
        allow.extend(r for r in frag["permissions"]["allow"] if r not in allow)
        p.write_text(json.dumps(cur, indent=2) + "\n")

    (root / "factory/jobs").mkdir(exist_ok=True)
    for f in [*(root / "factory/bin").iterdir(), root / "factory/checks.sh", root / "factory/tests/test_factory.py",
              *(root / ".agents/skills/software-factory/scripts").glob("*.sh")]:
        f.chmod(0o755)
    if os.name == "nt":
        print("AVISO: factory/bin/job.py usa fcntl y los scripts son bash: en Windows ejecútala desde WSL (o Git Bash no basta por fcntl).")
    print("""Listo. Siguiente:
  1) factory/bin/selftest        # 19 tests e2e
  2) editar factory/config.json  # stack, checks, base branch, modelos, políticas
  3) factory/bin/job doctor
  4) git add factory .agents .claude .opencode .codex .pi .graphifyignore .gitignore && git commit -m 'Add software factory'""")


if __name__ == "__main__":
    main()
