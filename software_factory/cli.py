"""software-factory install|uninstall — instala la fábrica en un repo git y la deshace limpiamente.

Install es transaccional: cada ruta se respalda ANTES de tocarla y, si algo falla, todo se revierte.
Lo instalado queda en .factory-backup/manifest.json, que es lo que usa uninstall.
"""
import argparse
import contextlib
import filecmp
import hashlib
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
# harness -> destino de los perfiles de agente en el repo
HARNESSES = {"claude": ".claude/agents", "opencode": ".opencode/agents", "codex": ".codex/agents",
             "antigravity": ".agents/agents", "pi": ".pi/agents"}
GITIGNORE = ["factory/jobs/", "factory/spend.jsonl", "factory/spend.lock", "factory/canary.json", "factory/*.bak",
             ".factory-backup/", ".worktrees/", "graphify-out/"]  # canary.json lo crea el PR 4 (por adelantado)
BK = ".factory-backup"
MANIFEST = f"{BK}/manifest.json"
MERGED = {".gitignore", ".graphifyignore", ".claude/settings.json"}  # archivos del usuario donde solo añadimos


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def remove(p):
    if p.is_symlink() or p.is_file():
        p.unlink()
    elif p.is_dir():
        shutil.rmtree(p)


def restore(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir() and not src.is_symlink():
        shutil.copytree(src, dst)
    else:
        shutil.copy2(src, dst, follow_symlinks=False)


class Txn:
    """Diario de una corrida de install: permite deshacerla entera."""

    def __init__(self, root, stamp):
        self.root, self.bk = root, root / BK / stamp
        self.log = []   # (rel, "created" | "saved")
        self.dirs = []  # directorios creados (rutas relativas)

    def touch(self, rel):
        """Llamar ANTES de escribir/crear rel: respalda lo que había o anota que es nuevo."""
        p = self.root / rel
        d = p.parent
        new = []
        while not d.exists():
            new.append(d.relative_to(self.root).as_posix())
            d = d.parent
        p.parent.mkdir(parents=True, exist_ok=True)
        self.dirs += [x for x in new if not x.startswith(BK)]
        if p.is_symlink() or p.exists():
            restore(p, self.bk / rel)
            self.log.append((rel, "saved"))
        else:
            self.log.append((rel, "created"))

    def undo(self):
        for rel, kind in reversed(self.log):
            if kind == "adopted":
                continue  # ya estaba ahí antes de esta corrida
            remove(self.root / rel)
            if kind in ("saved", "replaced"):
                restore(self.bk / rel, self.root / rel)
        rmdirs(self.root, self.dirs)
        shutil.rmtree(self.bk, ignore_errors=True)
        try:
            (self.root / BK).rmdir()
        except OSError:
            pass


def rmdirs(root, rels):
    for rel in sorted(set(rels), key=lambda r: -len(Path(r).parts)):
        try:
            (root / rel).rmdir()
        except OSError:
            pass  # no vacío o ya no existe


def load_manifest(root):
    p = root / MANIFEST
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def git_root(dest):
    try:
        return Path(subprocess.check_output(
            ["git", "-C", dest, "rev-parse", "--show-toplevel"], text=True, stderr=subprocess.DEVNULL).strip())
    except (subprocess.CalledProcessError, FileNotFoundError):
        sys.exit("ERROR: DESTINO debe ser un repo git")


def _sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip().splitlines()[-1] if (r.stderr or r.stdout).strip() else f"exit {r.returncode}")
    return r.stdout


def ensure_deps(chosen, dry):
    """Dependencias de usuario (fuera del repo, no las deshace uninstall): CLI graphify, CLI headroom y plugin egm. Best-effort: avisa, no falla."""
    steps = []
    if not shutil.which("graphify"):  # doctor exige el comando con integrations.graphify.enabled
        tool = ["uv", "tool", "install", "graphifyy"] if shutil.which("uv") else ["pipx", "install", "graphifyy"]
        steps.append(("graphify (CLI)", [tool], "graphify"))
    if not shutil.which("headroom"):  # proxy + MCP headroom_retrieve que usan los agentes; el proxy lo arrancas tú
        tool = ["uv", "tool", "install", "headroom-ai"] if shutil.which("uv") else ["pipx", "install", "headroom-ai"]
        steps.append(("headroom (CLI + MCP)", [tool, ["headroom", "mcp", "install"]], "headroom"))
    if "claude" in chosen and shutil.which("claude"):  # egm es un plugin de Claude Code, no una skill suelta
        try:
            have = "egm@egm" in _sh(["claude", "plugin", "list"])
        except Exception:
            have = False
        if not have:
            steps.append(("plugin egm", [["claude", "plugin", "marketplace", "add", "google/elephant-goldfish-model"],
                                         ["claude", "plugin", "install", "egm@egm"]], None))
    elif "claude" in chosen:
        print("  ! claude no está en el PATH: instala el plugin a mano: /plugin marketplace add google/elephant-goldfish-model && /plugin install egm@egm")
    done = []
    for name, cmds, binary in steps:
        print(f"  {'(dry-run) ' if dry else ''}+ {name}: {' && '.join(' '.join(c) for c in cmds)}")
        if dry:
            continue
        try:
            for c in cmds:
                _sh(c)
            if binary and not shutil.which(binary):
                print(f"  ! {name} instalado, pero '{binary}' no está en el PATH (¿~/.local/bin?): añádelo a PATH")
            done.append(name)
        except Exception as e:  # sin red, sin permisos, tool ausente…
            print(f"  ! {name}: falló ({e}). Instálalo a mano; la fábrica sigue instalada.")
    return done


def _src_files(src):
    return sorted(p for p in src.rglob("*") if p.is_file() and p.suffix != ".pyc" and "__pycache__" not in p.parts)


def planned_paths(chosen):
    """Rutas (relativas al repo) que `install` va a escribir. Sin los archivos que solo edita (MERGED)."""
    fac = SRC / "factory"
    out = [f"factory/{f.relative_to(fac).as_posix()}" for f in _src_files(fac) if f.name != "graphifyignore"]
    skills = sorted(d.name for d in (SRC / "skills").iterdir() if d.is_dir())
    for sk in skills:
        out += [f".agents/skills/{sk}/{f.relative_to(SRC / 'skills' / sk).as_posix()}" for f in _src_files(SRC / "skills" / sk)]
    for h in chosen:
        out += [f"{HARNESSES[h]}/{f.relative_to(SRC / 'agents' / h).as_posix()}" for f in _src_files(SRC / "agents" / h)]
    if "claude" in chosen:
        out += [f".claude/skills/{sk}" for sk in skills]  # enlace (o copia): se revisa solo la ruta del enlace
    return out


def ignored_paths(root, paths):
    """Rutas que el .gitignore excluiría (`git check-ignore`: un archivo ya rastreado no cuenta). None si no se pudo comprobar."""
    try:
        r = subprocess.run(["git", "-C", str(root), "check-ignore", "--stdin", "-z"], input="\0".join(paths) + "\0",
                           capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode == 0:
        return [x for x in r.stdout.split("\0") if x]
    return [] if r.returncode == 1 else None


def check_gitignore(root, chosen, force):
    """Antes de escribir nada: el .gitignore del usuario no debe excluir archivos que instalamos."""
    paths = [p for p in planned_paths(chosen) if not (p == "factory/config.json" and (root / p).is_file())]  # ese lo conserva copy()
    bad = ignored_paths(root, paths)
    if bad is None:
        return print("AVISO: no se pudo comprobar si el .gitignore excluye archivos de la fábrica (git check-ignore falló); se omite.",
                     file=sys.stderr)
    if not bad:
        return
    lst = "\n".join(f"  {b}" for b in bad)
    if not force:
        sys.exit("ERROR: el .gitignore excluye archivos que instalaría la fábrica (no se versionarían, y sin factory/config.json "
                 f"ni el hook del guard la fábrica no protege nada):\n{lst}\nCorrige el .gitignore o usa --force para instalar igualmente.")
    print(f"AVISO: el .gitignore excluye estos archivos de la fábrica (se instalan igualmente por --force):\n{lst}", file=sys.stderr)


def install(root, chosen, dry, force=False):
    check_gitignore(root, chosen, force)
    tx = Txn(root, datetime.now().strftime("%Y%m%d-%H%M%S"))
    mf = root / MANIFEST
    old = mf.read_bytes() if mf.is_file() else None
    try:
        return _install(root, chosen, dry, tx)
    except BaseException:
        if not dry:
            if old is None:
                remove(mf)
            else:
                mf.write_bytes(old)
            tx.undo()
            print("ERROR: la instalación falló y se revirtió: el repo quedó como estaba.", file=sys.stderr)
        raise


def _install(root, chosen, dry, tx):
    added = {"gitignore": [], "graphifyignore": [], "settings": {"hook": False, "allow": []}}

    prev = load_manifest(root)

    def copy(src, rel):
        d = root / rel
        if d.is_file() and filecmp.cmp(src, d, shallow=False):
            if prev is None and not dry:  # sin manifiesto: restos de una instalación anterior idénticos a los nuestros
                tx.log.append((rel, "adopted"))
                tx.dirs += [x.as_posix() for x in Path(rel).parents if x.as_posix() != "."]  # uninstall los quita si quedan vacíos
            return print(f"  = {rel}")
        if rel == "factory/config.json" and d.is_file():
            return print(f"  = {rel} (existente, se conserva)")
        if prev is None and d.is_file() and d.read_bytes().replace(b"\r\n", b"\n") == src.read_bytes().replace(b"\r\n", b"\n"):
            if dry:
                return print(f"  ~ {rel} (resto de una instalación anterior con CRLF: se corrige a LF)")
            tx.touch(rel)  # respaldo solo para el rollback; no cuenta como archivo del usuario
            tx.log[-1] = (rel, "replaced")
            tx.dirs += [x.as_posix() for x in Path(rel).parents if x.as_posix() != "."]
            print(f"  ~ {rel} (resto de una instalación anterior con CRLF: se corrige a LF)")
            return shutil.copy2(src, d)
        if dry:
            return print(f"  ~ {rel} (se respaldaría)" if d.is_file() else f"  + {rel}")
        existed = d.is_file()
        tx.touch(rel)
        print(f"  ~ {rel} (respaldo en {tx.bk.relative_to(root)})" if existed else f"  + {rel}")
        shutil.copy2(src, d)

    def tree(src, prefix):
        for f in _src_files(src):
            copy(f, f"{prefix}/{f.relative_to(src).as_posix()}")

    def ensure_lines(rel, lines):  # solo añade al final las líneas que falten (bytes intactos, mismo fin de línea)
        p = root / rel
        raw = p.read_bytes().decode("utf-8") if p.is_file() else ""
        add = [l for l in dict.fromkeys(lines) if l and l not in raw.splitlines()]
        for l in add:
            print(f"  + {rel}: {l}")
        if add and not dry:
            tx.touch(rel)
            eol = "\r\n" if "\r\n" in raw else "\n"
            if raw and not raw.endswith("\n"):
                raw += eol
            p.write_bytes((raw + eol.join(add) + eol).encode("utf-8"))
        return add

    print(f"==> Software Factory → {root} (harness: {', '.join(chosen)})")
    new_cfg = not (root / "factory/config.json").is_file()
    fac = SRC / "factory"
    for f in (p for p in _src_files(fac) if p.name != "graphifyignore"):
        copy(f, f"factory/{f.relative_to(fac).as_posix()}")
    # .graphifyignore y .gitignore suelen ser del usuario: solo se añaden las líneas que falten
    added["graphifyignore"] = ensure_lines(".graphifyignore", (fac / "graphifyignore").read_text(encoding="utf-8").splitlines())
    skills = sorted(d.name for d in (SRC / "skills").iterdir() if d.is_dir())  # software-factory + las que usan los agentes
    for sk in skills:
        tree(SRC / "skills" / sk, f".agents/skills/{sk}")
    for h in chosen:
        tree(SRC / "agents" / h, HARNESSES[h])
    print("==> .gitignore")
    added["gitignore"] = ensure_lines(".gitignore", GITIGNORE)
    if dry:
        print("Dry-run: nada escrito.")
        return {"dry_run": True}

    if new_cfg:  # el runner usa config.harness; "dual" = Claude + OpenCode (ejecuta con Claude)
        cfgp = root / "factory/config.json"
        cfg = json.loads(cfgp.read_text(encoding="utf-8"))
        cfg["harness"] = "dual" if chosen == ["claude", "opencode"] else chosen[0]
        cfgp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"==> factory/config.json: harness = {cfg['harness']}")
    if "claude" in chosen:
        print("==> Claude Code: symlink de la skill + hook guard (merge en .claude/settings.json)")
        for sk in skills:
            rel = f".claude/skills/{sk}"
            link = root / rel
            try:
                if not (link.exists() or link.is_symlink()):
                    tx.touch(rel)
                    link.symlink_to(f"../../.agents/skills/{sk}", target_is_directory=True)
                    if not (link / "SKILL.md").is_file():  # el enlace existe pero no resuelve (p. ej. Windows): usar la copia
                        try:
                            link.unlink()
                        except OSError:
                            link.rmdir()
                        raise OSError
                elif not link.is_symlink():
                    raise OSError  # copia de una instalación anterior: refrescar
            except OSError:  # Windows sin privilegio de symlink, o con un enlace que no resuelve: copia
                ours = prev is not None and rel in prev["owned"]  # copia que ya instalamos: se refresca en el sitio, sin respaldo
                if not ours and not any(r == rel for r, _ in tx.log):
                    tx.touch(rel)
                shutil.copytree(root / f".agents/skills/{sk}", link, dirs_exist_ok=True)
                print(f"  (sin symlinks utilizables: {rel} es una copia; se refresca al reinstalar)")
        frag = json.loads((root / "factory/hooks/claude-settings.fragment.json").read_text(encoding="utf-8"))
        p = root / ".claude/settings.json"
        cur = json.loads(p.read_text(encoding="utf-8")) if p.is_file() and p.read_text(encoding="utf-8").strip() else {}
        hooks = cur.setdefault("hooks", {}).setdefault("PreToolUse", [])
        if not any("factory/bin/guard" in h.get("command", "") for e in hooks for h in e.get("hooks", [])):
            hooks.extend(frag["hooks"]["PreToolUse"])
            added["settings"]["hook"] = True
        allow = cur.setdefault("permissions", {}).setdefault("allow", [])
        new = [r for r in frag["permissions"]["allow"] if r not in allow]
        allow.extend(new)
        added["settings"]["allow"] = new
        if added["settings"]["hook"] or new:
            eol = "\r\n" if p.is_file() and b"\r\n" in p.read_bytes() else "\n"
            tx.touch(".claude/settings.json")
            p.write_bytes((json.dumps(cur, indent=2) + "\n").replace("\n", eol).encode("utf-8"))

    if not (root / "factory/jobs").exists():  # solo como directorio: uninstall nunca borra jobs sin --purge-jobs
        (root / "factory/jobs").mkdir()
        tx.dirs.append("factory/jobs")
    for f in [*(root / "factory/bin").iterdir(), root / "factory/checks.sh", root / "factory/tests/test_factory.py",
              *(root / ".agents/skills/software-factory/scripts").glob("*.sh")]:
        f.chmod(0o755)

    # manifiesto (lo último: si falla, también se revierte)
    m = prev or {"owned": {}, "dirs": [], "added": {"gitignore": [], "graphifyignore": [], "settings": {"hook": False, "allow": []}}}
    for rel, kind in tx.log:
        kind = "created" if kind in ("adopted", "replaced") else kind
        info = m["owned"].setdefault(rel, {"kind": "merged" if rel in MERGED else kind,
                                           "existed": kind == "saved", "backup": tx.bk.name if kind == "saved" else None})
        f = root / rel
        if f.is_file() and not f.is_symlink() and rel not in MERGED:
            info["sha"] = sha(f)
    m["dirs"] = sorted(set(m["dirs"]) | set(tx.dirs))
    a = m["added"]
    a["gitignore"] += [l for l in added["gitignore"] if l not in a["gitignore"]]
    a["graphifyignore"] += [l for l in added["graphifyignore"] if l not in a["graphifyignore"]]
    a["settings"]["hook"] = a["settings"]["hook"] or added["settings"]["hook"]
    a["settings"]["allow"] += [r for r in added["settings"]["allow"] if r not in a["settings"]["allow"]]
    for rel, kind in tx.log:  # los respaldos de "replaced" eran solo para el rollback
        if kind == "replaced":
            remove(tx.bk / rel)
    text = json.dumps(m, indent=2, ensure_ascii=False) + "\n"
    mf = root / MANIFEST
    if not (mf.is_file() and mf.read_text(encoding="utf-8") == text):
        mf.parent.mkdir(parents=True, exist_ok=True)
        mf.write_text(text, encoding="utf-8")

    add = " ".join(dict.fromkeys(["factory", ".agents", *(HARNESSES[h].split("/")[0] for h in chosen), ".graphifyignore", ".gitignore"]))
    steps = [("factory/bin/selftest", "tests e2e"),
             ("software-factory init --write", "detecta tu stack y rellena factory/config.json y factory/checks.sh"),
             ("factory/bin/job doctor", "valida entorno y configuración"),
             (f"git add {add} && git commit -m 'Add software factory'", "los worktrees necesitan factory/ commiteado")]
    print("Listo. Siguiente:")
    for n, (cmd, why) in enumerate(steps, 1):
        print(f"  {n}) {cmd}        # {why}")
    print("Para deshacerlo: software-factory uninstall")
    return {"dry_run": False, "changed": sorted({r for r, k in tx.log if k != "adopted"}),
            "next_steps": [{"run": c, "why": w} for c, w in steps]}


def uninstall(root, dry, force, purge_jobs):
    m = load_manifest(root)
    if not m:
        sys.exit("ERROR: no hay una instalación registrada (.factory-backup/manifest.json).")
    print(f"==> Desinstalando la fábrica de {root}" + (" (dry-run)" if dry else ""))
    kept = {}
    for rel, info in reversed(list(m["owned"].items())):
        p = root / rel
        if info["kind"] == "merged":
            continue
        if not (p.exists() or p.is_symlink()):
            if info["kind"] == "saved" and not dry:  # el usuario lo borró: devolver el original
                restore(root / BK / info["backup"] / rel, p)
                print(f"  ↺ {rel} (original restaurado)")
            continue
        if info.get("sha") and p.is_file() and sha(p) != info["sha"] and not force:
            print(f"  ! {rel} (modificado por ti: se conserva; usa --force para quitarlo)")
            kept[rel] = info
            continue
        print(f"  - {rel}" + (f" (restaura el original)" if info["kind"] == "saved" else ""))
        if dry:
            continue
        remove(p)
        if info["kind"] == "saved":
            restore(root / BK / info["backup"] / rel, p)
    a = m["added"]
    for rel, lines in ((".gitignore", a["gitignore"]), (".graphifyignore", a["graphifyignore"])):
        p = root / rel
        if not lines or not p.is_file():
            continue
        cur = p.read_bytes().decode("utf-8").splitlines(keepends=True)
        left = [l for l in cur if l.rstrip("\r\n") not in lines]
        print(f"  - {rel}: {len(cur) - len(left)} línea(s)")
        if not dry:
            finish_merged(m, rel, p, "".join(left) if left else None, root)
    sp = root / ".claude/settings.json"
    if sp.is_file() and (a["settings"]["hook"] or a["settings"]["allow"]):
        cur = json.loads(sp.read_text(encoding="utf-8") or "{}")
        pre = cur.get("hooks", {}).get("PreToolUse", [])
        if a["settings"]["hook"]:
            pre[:] = [e for e in pre if not any("factory/bin/guard" in h.get("command", "") for h in e.get("hooks", []))]
        allow = cur.get("permissions", {}).get("allow", [])
        allow[:] = [r for r in allow if r not in a["settings"]["allow"]]
        for parent, key in ((cur.get("hooks", {}), "PreToolUse"), (cur.get("permissions", {}), "allow")):
            if key in parent and not parent[key]:
                del parent[key]
        for key in ("hooks", "permissions"):
            if key in cur and not cur[key]:
                del cur[key]
        print("  - .claude/settings.json: hook guard y permisos de la fábrica")
        if not dry:
            eol = "\r\n" if b"\r\n" in sp.read_bytes() else "\n"
            finish_merged(m, ".claude/settings.json", sp, (json.dumps(cur, indent=2) + "\n").replace("\n", eol) if cur else None, root)
    jobs = root / "factory/jobs"
    if purge_jobs and jobs.is_dir():
        print("  - factory/jobs/ (--purge-jobs)")
        if not dry:
            shutil.rmtree(jobs)
    elif jobs.is_dir() and any(jobs.iterdir()):
        print("  ! factory/jobs/ tiene jobs: se conserva (usa --purge-jobs para borrarlo)")
    runtime = [root / "factory" / n for n in ("spend.jsonl", "spend.lock", "canary.json")] + sorted((root / "factory").glob("*.bak"))
    if purge_jobs:  # libro de gasto, canario y copias .bak: estado de ejecución, no instalado por nosotros
        for f in runtime:
            if f.is_file():
                print(f"  - {f.relative_to(root).as_posix()} (--purge-jobs)")
                if not dry:
                    f.unlink()
    if dry:
        print("Dry-run: nada cambió.")
        return {"dry_run": True, "kept": sorted(kept)}
    for pc in (root / "factory").rglob("__pycache__"):  # lo genera Python al ejecutar la fábrica
        shutil.rmtree(pc, ignore_errors=True)
    rmdirs(root, m["dirs"])
    if kept:
        m["owned"] = kept
        m["dirs"] = [d for d in m["dirs"] if (root / d).exists()]
        (root / MANIFEST).write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Listo, salvo {len(kept)} archivo(s) modificados por ti (el manifiesto los conserva).")
        return {"dry_run": False, "kept": sorted(kept)}
    for b in {i["backup"] for i in m["owned"].values() if i.get("backup")}:
        shutil.rmtree(root / BK / b, ignore_errors=True)
    remove(root / MANIFEST)
    try:
        (root / BK).rmdir()
    except OSError:
        print(f"  (queda {BK}/ con respaldos de corridas anteriores: bórralo si ya no los necesitas)")
    print("Listo: el repo volvió a su estado anterior.")
    return {"dry_run": False, "kept": []}


def finish_merged(m, rel, path, text, root):
    """Escribe el contenido sin lo nuestro; si el archivo lo creamos nosotros y quedó vacío, lo borra."""
    info = m["owned"].get(rel, {})
    if text is None and not info.get("existed", True):
        path.unlink()
        return
    bk = root / BK / (info.get("backup") or "-") / rel
    norm = lambda t: t.replace("\r\n", "\n").rstrip("\n")  # noqa: E731
    if text is not None and bk.is_file() and norm(text) == norm(bk.read_bytes().decode("utf-8")):
        shutil.copy2(bk, path)  # solo quedó lo original: devolverlo byte a byte
    else:
        path.write_bytes((text or "").encode("utf-8"))


def _diff(name, old, new):
    import difflib
    return "".join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), f"a/{name}", f"b/{name}"))


def init(root, write):
    from . import detect
    cfgp = root / "factory/config.json"
    if not cfgp.is_file():
        sys.exit("ERROR: la fábrica no está instalada aquí. Ejecuta primero: software-factory install")
    d = detect.detect(root)
    checks = detect.render_checks(d)
    old_cfg = cfgp.read_text(encoding="utf-8")
    bundled = json.loads((SRC / "factory/config.json").read_text(encoding="utf-8"))
    cfg = detect.apply_config(json.loads(old_cfg), d, root=root, defaults=bundled)
    new_cfg = json.dumps(cfg, indent=2, ensure_ascii=False) + "\n"
    checksp = root / "factory/checks.sh"
    old_checks = checksp.read_text(encoding="utf-8") if checksp.is_file() else ""
    warnings = detect.derive_surfaces(root, d["stack"])["warnings"]
    print(f"Stack: {d['stack']} | proyecto: {d['project']} | modo: {d['mode']} | base: {d['base_branch']}")
    print(f"bootstrap: {d['bootstrap'] or '(ninguno)'}")
    print("superficies: " + ", ".join(f"{n} ({' '.join(sp['paths'])})" for n, sp in cfg["surfaces"].items()))
    if d["stack"] == "unknown":
        print("AVISO: stack no reconocido (busco pyproject.toml/requirements.txt, package.json, go.mod, Cargo.toml). "
              "factory/checks.sh queda como plantilla y la gate estacionará los jobs hasta que lo completes; policy.autonomy queda en supervised.")
    for w in warnings:
        print(f"AVISO: {w}")
    print(_diff("factory/config.json", old_cfg, new_cfg) or "(factory/config.json: sin cambios)")
    print(_diff("factory/checks.sh", old_checks, checks) or "(factory/checks.sh: sin cambios)")
    if write:
        for f in (cfgp, checksp):
            if f.is_file():
                shutil.copyfile(f, f.with_name(f.name + ".bak"))
        cfgp.write_bytes(new_cfg.encode("utf-8"))
        checksp.write_bytes(checks.encode("utf-8"))
        print("Escrito factory/config.json y factory/checks.sh (copias en *.bak). Siguiente: factory/bin/job doctor")
    else:
        print("(vista previa; añade --write para aplicar)")
    return {"written": write, "detected": {k: v for k, v in d.items() if k != "holdout"}, "checks_sh": checks,
            "surfaces": cfg["surfaces"], "warnings": warnings,
            "next_steps": [{"run": "factory/bin/job doctor", "why": "valida entorno y configuración"}]}


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):  # Windows redirigido usa cp1252 y revienta con "→"/acentos
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="software-factory")
    sub = ap.add_subparsers(dest="cmd", required=True)
    ins = sub.add_parser("install", help="instala la fábrica en un repo git (revierte todo si algo falla)")
    ins.add_argument("dest", nargs="?", default=".")
    ins.add_argument("--harness", default="dual", metavar="LISTA",
                     help="coma-separado entre claude,opencode,codex,antigravity,pi; 'dual'=claude,opencode; 'all'=todos")
    ins.add_argument("--dry-run", action="store_true")
    ins.add_argument("--json", action="store_true", help="resumen en JSON por stdout (el log va a stderr); para agentes")
    ins.add_argument("--force", action="store_true", help="instala aunque el .gitignore excluya archivos de la fábrica (aviso en vez de error)")
    ins.add_argument("--no-deps", action="store_true", help="no instala el CLI graphify ni el plugin egm (CI, entornos sin red)")
    ini = sub.add_parser("init", help="detecta el stack del repo y configura factory/config.json y checks.sh")
    ini.add_argument("dest", nargs="?", default=".")
    ini.add_argument("--write", action="store_true", help="aplica los cambios (sin esto solo muestra la propuesta)")
    ini.add_argument("--json", action="store_true", help="resumen en JSON por stdout; para agentes")
    un = sub.add_parser("uninstall", help="deshace la instalación y restaura los archivos originales")
    un.add_argument("dest", nargs="?", default=".")
    un.add_argument("--dry-run", action="store_true")
    un.add_argument("--json", action="store_true", help="resumen en JSON por stdout (el log va a stderr); para agentes")
    un.add_argument("--force", action="store_true", help="quita también los archivos que modificaste")
    un.add_argument("--purge-jobs", action="store_true", help="borra factory/jobs/ (historial de jobs)")
    a = ap.parse_args(argv)
    if not a.json:
        _run(a)
        return  # el script de consola hace sys.exit(main()): no devolver nada (código 0)
    try:  # modo agente: stdout solo lleva el JSON final; el log humano va a stderr
        with contextlib.redirect_stdout(sys.stderr):
            res = _run(a)
        print(json.dumps({"ok": True, "action": a.cmd, **res}, ensure_ascii=False))
    except SystemExit as e:
        if isinstance(e.code, str):
            print(json.dumps({"ok": False, "action": a.cmd, "error": e.code.removeprefix("ERROR: ")}, ensure_ascii=False))
            sys.exit(1)
        raise


def _run(a):
    root = git_root(a.dest)
    if a.cmd == "init":
        return init(root, a.write)
    if a.cmd == "uninstall":
        return uninstall(root, a.dry_run, a.force, a.purge_jobs)
    chosen = {"dual": "claude,opencode", "all": ",".join(HARNESSES)}.get(a.harness, a.harness).split(",")
    if not chosen or any(h not in HARNESSES for h in chosen):
        sys.exit(f"ERROR: --harness inválido '{a.harness}'. Usa: {', '.join(HARNESSES)}, dual, all")
    chosen = [h for h in HARNESSES if h in chosen]  # orden estable
    res = install(root, chosen, a.dry_run, a.force)
    if not a.no_deps:
        print("==> Dependencias de usuario (fuera del repo)")
        res["deps_installed"] = ensure_deps(chosen, a.dry_run)
    if not a.dry_run:
        print("==> IMPORTANTE: relanza tu agente a través de Headroom (arranca el proxy solo; sin esto `factory/bin/job doctor` marca ERROR):")
        print("      headroom wrap claude --memory --code-graph --serena-instructions agents --permission-mode auto --model opusplan")
        print("    con otro harness: headroom wrap <codex|opencode|…> (los flags --permission-mode y --model son de claude)")
    return res


if __name__ == "__main__":
    main()
