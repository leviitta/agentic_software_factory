#!/usr/bin/env python3
"""Pruebas del instalador: install/uninstall exactos y rollback ante fallos.  python3 tests/test_installer.py"""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from software_factory import cli  # noqa: E402

USER_GITIGNORE = "node_modules/\nfactory/jobs/\n"            # ya trae una de nuestras líneas
USER_GRAPHIFY = "mi-carpeta/\n"
USER_SETTINGS = {"permissions": {"allow": ["Bash(ls:*)"]}, "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
    {"type": "command", "command": "echo mio"}]}]}}


def snapshot(root):
    """Estado completo del repo (sin .git): archivos con contenido, symlinks y directorios."""
    out = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if rel.parts[0] == ".git":
            continue
        if p.is_symlink():
            out[str(rel)] = ("link", str(p.readlink()))
        elif p.is_dir():
            out[str(rel)] = ("dir",)
        else:
            out[str(rel)] = ("file", p.read_bytes())
    return out


def run(*args):
    if args[0] == "install" and "--no-deps" not in args:
        args += ("--no-deps",)  # los tests nunca instalan nada en la máquina
    with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
        cli.main(list(args))
    return out.getvalue()


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = Path(self._t.name).resolve()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)

    def tearDown(self):
        self._t.cleanup()

    def seed(self):  # repo con archivos del usuario que la instalación toca
        (self.root / ".gitignore").write_text(USER_GITIGNORE)
        (self.root / ".graphifyignore").write_text(USER_GRAPHIFY)
        (self.root / ".claude").mkdir()
        (self.root / ".claude/settings.json").write_text(json.dumps(USER_SETTINGS, indent=2) + "\n")
        (self.root / ".claude/agents").mkdir()
        (self.root / ".claude/agents/intake.md").write_text("MI AGENTE\n")  # colisión con uno nuestro
        (self.root / "src").mkdir()
        (self.root / "src/app.py").write_text("print('hola')\n")

    def install_err(self, *args):
        """Instala y devuelve lo escrito a stderr (el helper run() lo descarta)."""
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            cli.main(["install", str(self.root), "--harness", "claude", "--no-deps", *args])
        return err.getvalue()

    def refuses(self, *args):
        with self.assertRaises(SystemExit) as cm:
            run("install", str(self.root), "--harness", "claude", *args)
        return str(cm.exception.code)

    def test_install_refuses_before_writing_when_gitignore_excludes_installed_files(self):
        (self.root / ".gitignore").write_text("*.json\n*.md\n")
        before = snapshot(self.root)
        msg = self.refuses()
        self.assertEqual(snapshot(self.root), before, "no debe escribir nada")
        for rel in ("factory/config.json", ".claude/agents/intake.md"):
            self.assertIn(rel, msg)
        self.assertIn("--force", msg)

    def test_dry_run_also_refuses(self):
        (self.root / ".gitignore").write_text("*.json\n")
        self.assertIn("factory/config.json", self.refuses("--dry-run"))

    def test_force_installs_anyway_and_warns(self):
        (self.root / ".gitignore").write_text("*.json\n*.md\n")
        err = self.install_err("--force")
        self.assertTrue((self.root / "factory/bin/job.py").is_file())
        self.assertIn("factory/config.json", err)

    def test_tracked_files_are_not_counted_as_excluded(self):
        (self.root / "factory/bin").mkdir(parents=True)
        (self.root / "factory/bin/job.py").write_text("# viejo\n")
        (self.root / ".gitignore").write_text("factory/bin/job.py\n")
        subprocess.run(["git", "-C", str(self.root), "add", "-f", "factory/bin/job.py"], check=True)
        run("install", str(self.root), "--harness", "claude")  # no debe rechazar: ya está versionado
        self.assertTrue((self.root / "factory/bin/job.py").is_file())

    def test_an_uncheckable_gitignore_warns_and_skips(self):
        (self.root / ".gitignore").write_text("*.json\n")
        real = subprocess.run

        def fake(cmd, *a, **k):
            if "check-ignore" in cmd:
                return subprocess.CompletedProcess(cmd, 128, "", "fatal")
            return real(cmd, *a, **k)
        with mock.patch.object(cli.subprocess, "run", fake):
            err = self.install_err()
        self.assertIn("no se pudo comprobar", err)
        self.assertTrue((self.root / "factory/bin/job.py").is_file())

    def test_roundtrip_restores_exact_state(self):
        self.seed()
        before = snapshot(self.root)
        run("install", str(self.root), "--harness", "claude,codex")
        self.assertTrue((self.root / "factory/bin/job.py").is_file())
        self.assertNotEqual(snapshot(self.root), before)
        (self.root / "factory/bin/__pycache__").mkdir()  # lo que deja ejecutar la fábrica
        (self.root / "factory/bin/__pycache__/job.pyc").write_bytes(b"x")
        run("uninstall", str(self.root))
        self.assertEqual(snapshot(self.root), before)

    def test_installs_every_skill_agents_declare(self):
        run("install", str(self.root), "--harness", "claude")
        for sk in ("software-factory", "graphify", "karpathy-guidelines", "ponytail", "caveman"):
            self.assertTrue((self.root / f".agents/skills/{sk}/SKILL.md").is_file(), sk)
            self.assertTrue((self.root / f".claude/skills/{sk}/SKILL.md").is_file(), sk)  # symlink o copia

    def test_ensure_deps_installs_graphify_and_egm_once(self):
        calls = []

        def fake(cmd):
            calls.append(cmd)
            return "" if cmd[:3] == ["claude", "plugin", "list"] else "ok"
        which = lambda n: None if n in ("graphify", "headroom") else "/bin/" + n  # noqa: E731
        with mock.patch.object(cli, "_sh", fake), mock.patch.object(cli.shutil, "which", which), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.ensure_deps(["claude"], False), ["graphify (CLI)", "headroom (CLI + MCP)", "plugin egm"])
            self.assertEqual(cli.ensure_deps(["claude"], True), [])  # dry-run: no ejecuta
        self.assertIn(["uv", "tool", "install", "graphifyy"], calls)
        self.assertIn(["claude", "plugin", "install", "egm@egm"], calls)
        self.assertIn(["headroom", "mcp", "install"], calls)
        with mock.patch.object(cli, "_sh", lambda c: "egm@egm" if c[:3] == ["claude", "plugin", "list"] else 1 / 0), \
                mock.patch.object(cli.shutil, "which", lambda n: "/bin/" + n), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.ensure_deps(["claude"], False), [])  # ya instalado: no ejecuta nada

    def test_ensure_deps_failure_does_not_raise(self):
        with mock.patch.object(cli, "_sh", side_effect=RuntimeError("sin red")), \
                mock.patch.object(cli.shutil, "which", lambda n: None if n in ("graphify", "headroom") else "/bin/" + n), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.ensure_deps(["claude"], False), [])

    def test_crlf_and_lf_files_keep_their_bytes(self):
        crlf = "# mio\r\nnode_modules/\r\nsin-salto"  # CRLF y sin salto final
        (self.root / ".gitignore").write_bytes(crlf.encode())
        (self.root / ".graphifyignore").write_bytes(b"a/\nb/\n")
        before = snapshot(self.root)
        run("install", str(self.root), "--harness", "claude")
        gi = (self.root / ".gitignore").read_bytes()
        self.assertTrue(gi.startswith(crlf.encode() + b"\r\n"), "las líneas originales no se tocan")
        self.assertNotIn(b"\n", gi.replace(b"\r\n", b""), "lo añadido usa el mismo fin de línea")
        self.assertTrue((self.root / ".graphifyignore").read_bytes().startswith(b"a/\nb/\n"))
        run("uninstall", str(self.root))
        after = snapshot(self.root)
        self.assertEqual(after, before)  # byte a byte, también sin salto de línea final

    def test_old_crlf_leftovers_are_fixed_and_removed(self):
        run("install", str(self.root), "--harness", "claude")
        (self.root / cli.MANIFEST).unlink()
        for f in (self.root / "factory/bin").glob("*"):  # como los dejó una instalación hecha desde Windows
            f.write_bytes(f.read_bytes().replace(b"\n", b"\r\n"))
        run("install", str(self.root), "--harness", "claude")
        self.assertNotIn(b"\r\n", (self.root / "factory/bin/guard").read_bytes())
        run("uninstall", str(self.root))
        self.assertFalse((self.root / "factory/bin").exists())

    def test_repo_forces_lf(self):
        ga = (Path(cli.__file__).resolve().parent.parent / ".gitattributes").read_text()
        self.assertIn("eol=lf", ga)

    def test_final_git_add_hint_lists_only_installed_paths(self):
        out = run("install", str(self.root), "--harness", "claude")
        hint = next(l for l in out.splitlines() if "git add" in l)
        paths = hint.split("git add ")[1].split(" && ")[0].split()
        self.assertEqual(paths, ["factory", ".agents", ".claude", ".graphifyignore", ".gitignore"])
        for p in paths:
            self.assertTrue((self.root / p).exists(), p)  # git add no fallará por rutas inexistentes

    def test_init_detects_stack_and_writes(self):
        with self.assertRaises(SystemExit):  # sin fábrica instalada
            run("init", str(self.root))
        run("install", str(self.root), "--harness", "claude")
        (self.root / "package.json").write_text('{"scripts":{"lint":"x","test":"y","test:e2e":"z"}}')
        (self.root / "pnpm-lock.yaml").write_text("")
        cfg0 = (self.root / "factory/config.json").read_bytes()
        out = run("init", str(self.root))
        self.assertIn("pnpm lint", out)
        self.assertEqual((self.root / "factory/config.json").read_bytes(), cfg0)  # sin --write no toca nada
        run("init", str(self.root), "--write")
        cfg = json.loads((self.root / "factory/config.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["commands"]["bootstrap"], "pnpm install --frozen-lockfile")
        self.assertEqual(cfg["commands"]["holdout"], "")
        sh = (self.root / "factory/checks.sh").read_text(encoding="utf-8")
        self.assertIn("pnpm test", sh)
        self.assertIn('if [[ "$MODE" == "--full" ]]', sh)  # e2e solo en --full
        if os.name != "nt":  # en Windows "bash" suele ser el de WSL, no Git Bash
            self.assertEqual(subprocess.run(["bash", "-n", str(self.root / "factory/checks.sh")]).returncode, 0)
        run("uninstall", str(self.root), "--force", "--purge-jobs")  # init no rompe la desinstalación (los .bak son estado de ejecución)
        self.assertFalse((self.root / "factory").exists())

    def test_json_mode_for_agents(self):
        def call(*args):
            out, err = io.StringIO(), io.StringIO()
            code = 0
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                try:
                    cli.main(list(args))
                except SystemExit as e:
                    code = e.code
            return code, out.getvalue(), err.getvalue()

        code, out, err = call("install", str(self.root), "--harness", "claude", "--json")
        res = json.loads(out)  # stdout = exactamente un JSON
        self.assertEqual((code, res["ok"], res["action"]), (0, True, "install"))
        self.assertIn("factory/bin/job.py", res["changed"])
        self.assertEqual(res["next_steps"][0]["run"], "factory/bin/selftest")
        self.assertIn("Listo", err)  # el log humano va a stderr
        code, out, _ = call("install", str(self.root), "--harness", "foo", "--json")
        self.assertEqual((code, json.loads(out)["ok"]), (1, False))
        self.assertIn("harness inválido", json.loads(out)["error"])
        code, out, _ = call("uninstall", str(self.root), "--json")
        self.assertEqual((code, json.loads(out)), (0, {"ok": True, "action": "uninstall", "dry_run": False, "kept": []}))
        code, out, _ = call("uninstall", str(self.root), "--json")  # ya no hay nada registrado
        self.assertEqual((code, json.loads(out)["ok"]), (1, False))

    def test_console_script_exit_code_is_zero(self):  # el entry point hace sys.exit(main())
        code = "import sys; from software_factory.cli import main; sys.exit(main(sys.argv[1:]))"
        root = Path(cli.__file__).resolve().parent.parent
        for extra in ([], ["--json"]):
            r = subprocess.run([sys.executable, "-c", code, "install", str(self.root), "--harness", "claude", *extra],
                               cwd=root, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr[-300:])
            subprocess.run([sys.executable, "-c", code, "uninstall", str(self.root)], cwd=root, check=True, capture_output=True)

    def test_settings_json_crlf_roundtrip(self):
        (self.root / ".claude").mkdir()
        body = json.dumps(USER_SETTINGS, indent=2).replace("\n", "\r\n") + "\r\n"
        (self.root / ".claude/settings.json").write_bytes(body.encode())
        before = snapshot(self.root)
        run("install", str(self.root), "--harness", "claude")
        self.assertNotIn(b"\n", (self.root / ".claude/settings.json").read_bytes().replace(b"\r\n", b""))
        run("uninstall", str(self.root))
        self.assertEqual(snapshot(self.root), before)

    def test_checks_template_and_generator_share_the_fstep_block(self):
        from software_factory import detect
        text = (Path(__file__).resolve().parent.parent / "factory" / "checks.sh").read_text(encoding="utf-8")
        block = text[text.index("# --- fstep (begin)"):text.index("# --- fstep (end)") + len("# --- fstep (end)")]
        self.assertEqual(block, detect.FSTEP_SH, "factory/checks.sh y detect.FSTEP_SH deben ser el mismo código")
        self.assertEqual(text.count("FACTORY-TEMPLATE-UNCONFIGURED"), 1, "la plantilla del paquete lleva el marcador una sola vez")

    def test_render_checks_emits_fstep_splits_compound_commands_and_runs(self):
        from software_factory import detect
        d = {"stack": "python", "fast": [("Lint & format", "echo uno && echo dos"),
                                         ("Unit", "echo '3 passed'")], "full_only": [("Integration", "echo '2 passed'")]}
        text = detect.render_checks(d)
        self.assertIn('fstep lint "Lint & format (1/2)" echo uno', text)
        self.assertIn('fstep lint "Lint & format (2/2)" echo dos', text)
        self.assertIn('if [[ "$MODE" == "--full" ]]', text)
        self.assertNotIn(detect.TEMPLATE_MARK, text, "con pasos reales no queda el marcador de plantilla")
        go = detect.render_checks({**d, "fast": [("Lint", 'test -z "$(gofmt -l .)" && go vet ./...')], "full_only": []})
        self.assertIn("bash -c 'test -z \"$(gofmt -l .)\"'", go, "un tramo con comillas o $( ) va dentro de bash -c")
        empty = detect.render_checks({"stack": "unknown", "fast": [], "full_only": []})
        self.assertIn(detect.TEMPLATE_MARK, empty)
        self.assertIn("no checks configured", empty)
        if os.name == "nt" or not shutil.which("bash"):
            return  # en Windows 'bash' del PATH suele ser el de WSL
        for t in (text, go, empty):
            f = self.root / "checks.sh"
            f.write_bytes(t.encode("utf-8"))
            self.assertEqual(subprocess.run(["bash", "-n", str(f)]).returncode, 0)
        f = self.root / "checks.sh"
        f.write_bytes(text.encode("utf-8"))
        rep = self.root / "report.tsv"
        r = subprocess.run(["bash", str(f), "--full"], env=dict(os.environ, FACTORY_CHECKS_REPORT=str(rep)), capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        rows = [x.split("\t") for x in rep.read_text(encoding="utf-8").splitlines()]
        self.assertIn(["test", "Unit", "0", "3"], rows)
        self.assertIn(["test", "Integration", "0", "2"], rows)
        rep.write_text("", encoding="utf-8")
        r = subprocess.run(["bash", str(f), "--fast"], env=dict(os.environ, FACTORY_CHECKS_REPORT=str(rep)), capture_output=True, text=True)
        self.assertNotIn(["test", "Integration", "0", "2"], [x.split("\t") for x in rep.read_text(encoding="utf-8").splitlines()], "--fast omite la integración")

    def test_runtime_files_are_ignored_and_purged_only_with_flag(self):
        run("install", str(self.root), "--harness", "claude")
        ignore = (self.root / ".gitignore").read_text(encoding="utf-8").splitlines()
        for line in ("factory/spend.jsonl", "factory/spend.lock", "factory/canary.json", "factory/*.bak"):
            self.assertIn(line, ignore)
        fdir = self.root / "factory"
        for name in ("spend.jsonl", "spend.lock", "canary.json", "config.json.bak"):
            (fdir / name).write_text("x", encoding="utf-8")
        run("uninstall", str(self.root))
        self.assertTrue((fdir / "spend.jsonl").exists(), "sin --purge-jobs se conserva el libro de gasto")
        run("install", str(self.root), "--harness", "claude")  # el uninstall anterior borró el manifiesto
        run("uninstall", str(self.root), "--purge-jobs")
        for name in ("spend.jsonl", "spend.lock", "canary.json", "config.json.bak"):
            self.assertFalse((fdir / name).exists(), f"--purge-jobs debe borrar {name}")

    def test_reinstall_keeps_user_git_permission(self):
        """Una instalación nunca quita permisos del usuario, aunque el fragmento ya no autorice Bash(git:*)."""
        (self.root / ".claude").mkdir()
        mine = {"permissions": {"allow": ["Bash(git:*)", "Bash(ls:*)"]}}
        (self.root / ".claude/settings.json").write_text(json.dumps(mine, indent=2) + "\n", encoding="utf-8")
        run("install", str(self.root), "--harness", "claude")
        allow = json.loads((self.root / ".claude/settings.json").read_text(encoding="utf-8"))["permissions"]["allow"]
        self.assertIn("Bash(git:*)", allow)
        self.assertIn("Bash(ls:*)", allow)
        self.assertIn("Bash(git status:*)", allow)
        run("install", str(self.root), "--harness", "claude")  # reinstalar no duplica ni quita nada
        again = json.loads((self.root / ".claude/settings.json").read_text(encoding="utf-8"))["permissions"]["allow"]
        self.assertEqual(sorted(again), sorted(allow))

    def test_roundtrip_empty_repo(self):
        before = snapshot(self.root)
        run("install", str(self.root), "--harness", "all")
        run("uninstall", str(self.root))
        self.assertEqual(snapshot(self.root), before)

    def test_failure_midway_rolls_back(self):
        self.seed()
        before = snapshot(self.root)
        calls = {"n": 0}
        real = cli.Txn.touch

        def flaky(tx, rel):
            calls["n"] += 1
            if calls["n"] == 40:  # a mitad de la copia de archivos
                raise RuntimeError("boom")
            return real(tx, rel)

        with mock.patch.object(cli.Txn, "touch", flaky), self.assertRaises(RuntimeError):
            run("install", str(self.root), "--harness", "all")
        self.assertGreaterEqual(calls["n"], 40)
        self.assertEqual(snapshot(self.root), before)

    def test_failure_at_end_rolls_back(self):  # p. ej. falla al escribir settings.json
        self.seed()
        before = snapshot(self.root)
        with mock.patch.object(cli.shutil, "copytree", side_effect=RuntimeError("boom")), \
                mock.patch.object(Path, "symlink_to", side_effect=OSError("sin privilegio")), \
                self.assertRaises(RuntimeError):
            run("install", str(self.root), "--harness", "claude")
        self.assertEqual(snapshot(self.root), before)

    def test_reinstall_is_idempotent_and_still_uninstalls(self):
        self.seed()
        before = snapshot(self.root)
        run("install", str(self.root), "--harness", "claude")
        once = snapshot(self.root)
        run("install", str(self.root), "--harness", "claude")
        self.assertEqual(snapshot(self.root), once)
        run("uninstall", str(self.root))
        self.assertEqual(snapshot(self.root), before)

    def test_adopts_leftovers_of_old_install_without_manifest(self):
        run("install", str(self.root), "--harness", "claude")
        (self.root / cli.MANIFEST).unlink()  # como una instalación hecha con la versión anterior
        run("install", str(self.root), "--harness", "claude")
        run("uninstall", str(self.root))
        self.assertFalse((self.root / "factory/bin").exists())
        self.assertFalse((self.root / ".claude/agents").exists())

    def test_user_edits_are_kept_unless_force(self):
        run("install", str(self.root), "--harness", "claude")
        cfg = self.root / "factory/config.json"
        cfg.write_text(cfg.read_text() + "\n")  # el usuario editó su config
        run("uninstall", str(self.root))
        self.assertTrue(cfg.is_file(), "no debe borrar lo que editó el usuario")
        self.assertFalse((self.root / "factory/bin/job.py").exists())
        run("uninstall", str(self.root), "--force")
        self.assertFalse((self.root / "factory").exists())

    def test_jobs_are_kept_unless_purge(self):
        run("install", str(self.root), "--harness", "claude")
        job = self.root / "factory/jobs/001/job.json"
        job.parent.mkdir(parents=True)
        job.write_text("{}")
        run("uninstall", str(self.root))
        self.assertTrue(job.is_file())
        self.assertFalse((self.root / "factory/bin").exists())
        run("install", str(self.root), "--harness", "claude")  # con jobs previos
        run("uninstall", str(self.root), "--purge-jobs")
        self.assertEqual(list((self.root / "factory").rglob("*")), [])  # factory/ ya existía: solo queda vacío

    def test_dry_run_changes_nothing(self):
        self.seed()
        before = snapshot(self.root)
        run("install", str(self.root), "--dry-run")
        self.assertEqual(snapshot(self.root), before)
        run("install", str(self.root))
        after = snapshot(self.root)
        run("uninstall", str(self.root), "--dry-run")
        self.assertEqual(snapshot(self.root), after)

    def test_uninstall_without_install_fails(self):
        with self.assertRaises(SystemExit):
            run("uninstall", str(self.root))


class InitTests(unittest.TestCase):
    """`init` universal: stack desconocido, superficies derivadas, workspaces, .bak y vista previa."""

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = Path(self._t.name).resolve()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)

    def tearDown(self):
        self._t.cleanup()

    def files(self, mapping):
        for rel, text in mapping.items():
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        subprocess.run(["git", "-C", str(self.root), "add", *mapping], check=True)

    def cfg(self):
        return json.loads((self.root / "factory/config.json").read_text(encoding="utf-8"))

    def install(self):
        run("install", str(self.root), "--harness", "claude")

    def test_unknown_stack_does_not_fail_and_leaves_a_template_checks_sh(self):
        self.install()
        self.files({"notes.txt": "nada de código\n"})
        out = run("init", str(self.root), "--write")
        self.assertIn("stack no reconocido", out)
        sh = (self.root / "factory/checks.sh").read_text(encoding="utf-8")
        self.assertIn("no checks configured", sh)
        self.assertIn("FACTORY-TEMPLATE-UNCONFIGURED", sh)
        self.assertEqual(self.cfg()["policy"]["autonomy"], "supervised")

    def test_preview_prints_a_diff_and_write_keeps_bak_copies(self):
        self.install()
        self.files({"app/main.py": "x = 1\n"})
        before_cfg = (self.root / "factory/config.json").read_bytes()
        before_checks = (self.root / "factory/checks.sh").read_bytes()
        out = run("init", str(self.root))
        self.assertIn("--- a/factory/config.json", out)
        self.assertIn("+++ b/factory/checks.sh", out)
        self.assertEqual((self.root / "factory/config.json").read_bytes(), before_cfg)
        run("init", str(self.root), "--write")
        self.assertEqual((self.root / "factory/config.json.bak").read_bytes(), before_cfg)
        self.assertEqual((self.root / "factory/checks.sh.bak").read_bytes(), before_checks)
        self.assertTrue((self.root / "factory/config.json").read_text(encoding="utf-8").splitlines()[1].startswith('  "'),
                        "config.json con sangría de 2 espacios, no minificado")

    def test_surfaces_come_from_the_real_directories(self):
        self.install()
        self.files({"pyproject.toml": "[project]\nname='x'\n", "app/main.py": "x = 1\n", "app/auth/login.py": "y = 2\n",
                    "billing/charge.py": "z = 3\n", "tests/test_main.py": "def test_a(): pass\n", "docs/readme.md": "hola\n"})
        run("init", str(self.root), "--write")
        cfg = self.cfg()
        s = cfg["surfaces"]
        self.assertEqual(s["app"]["paths"], ["app/", "billing/"])
        self.assertEqual(s["tests"]["paths"], ["tests/"])
        self.assertEqual(s["auth"]["paths"], ["app/auth/"])
        self.assertEqual(s["payments"]["paths"], ["billing/"])
        self.assertNotIn("ui", s, "las superficies de la plantilla que no coinciden con nada se quitan")
        impl = cfg["agents"]["implementers"]
        self.assertEqual(impl["backend-implementer"]["paths"], ["app/", "app/auth/", "billing/"])
        self.assertEqual(impl["qa-test-implementer"]["paths"], ["tests/"])
        for n in ("auth", "payments"):  # los nombres que policy.* ya referencia
            self.assertIn(n, cfg["policy"]["human_approval"]["surfaces"])
            self.assertIn(n, cfg["policy"]["surface_risk_floor"])

    def test_without_code_directories_the_app_surface_is_the_whole_repo(self):
        self.install()
        self.files({"pyproject.toml": "[project]\nname='x'\n", "script.py": "x = 1\n"})
        run("init", str(self.root), "--write")
        self.assertEqual(self.cfg()["surfaces"]["app"]["paths"], ["*"])

    def test_a_surface_that_already_matches_is_kept(self):
        self.install()
        self.files({"app/main.py": "x = 1\n", "src/api/mine.py": "y = 2\n"})
        run("init", str(self.root), "--write")
        s = self.cfg()["surfaces"]
        self.assertIn("backend", s, "src/api/ coincide con archivos rastreados: se conserva")
        self.assertEqual(s["backend"]["paths"][0], "src/api/")
        self.assertEqual(s["app"]["paths"], ["app/", "src/"])

    def test_workspaces_become_surfaces_and_unknown_formats_warn(self):
        self.install()
        self.files({"package.json": json.dumps({"workspaces": ["packages/*"]}), "packages/a/index.js": "1\n", "packages/b/index.js": "2\n",
                    "pnpm-workspace.yaml": "packages:\n  - 'apps/*'\n  - \"tools/cli\"  # comentario\n", "apps/web/x.ts": "3\n",
                    "tools/cli/y.ts": "4\n", "go.work": "go 1.21\nuse (\n\t./svc/one\n\t./svc/two\n)\nuse ./svc/three\n",
                    "svc/one/a.go": "a\n", "svc/two/b.go": "b\n", "svc/three/c.go": "c\n",
                    "Cargo.toml": '[workspace]\nmembers = [\n  "crates/x",\n  "crates/y",\n]\n', "crates/x/lib.rs": "x\n", "crates/y/lib.rs": "y\n"})
        from software_factory import detect
        der = detect.derive_surfaces(self.root, "node")
        names = set(der["surfaces"])
        for n in ("packages-a", "packages-b", "apps-web", "tools-cli", "svc-one", "svc-two", "svc-three", "crates-x", "crates-y"):
            self.assertIn(n, names)
        self.assertEqual(der["warnings"], [])
        self.files({"pnpm-workspace.yaml": "otra cosa: 1\n"})
        self.assertTrue(any("pnpm-workspace.yaml" in w for w in detect.derive_surfaces(self.root, "node")["warnings"]))

    def test_init_adds_safety_autonomy_and_transitions_to_an_old_config(self):
        self.install()
        cfgp = self.root / "factory/config.json"
        old = self.cfg()
        old.pop("safety")
        old["policy"].pop("autonomy")
        old["state_machine"]["transitions"]["needs-human"] = ["build"]
        cfgp.write_text(json.dumps(old), encoding="utf-8")
        self.files({"app/main.py": "x = 1\n"})
        run("init", str(self.root), "--write")
        cfg = self.cfg()
        self.assertEqual(cfg["policy"]["autonomy"], "supervised")
        self.assertEqual(cfg["safety"]["spawn_timeout_sec"], 1800)
        for dest in ("intake", "spec", "gate", "review", "approve"):
            self.assertIn(dest, cfg["state_machine"]["transitions"]["needs-human"])

    def test_mode_github_needs_a_github_remote_and_gh_auth(self):
        from software_factory import detect
        subprocess.run(["git", "-C", str(self.root), "remote", "add", "origin", "https://github.com/o/r.git"], check=True)
        with mock.patch.object(detect, "_gh_ok", return_value=False):
            self.assertEqual(detect._git_info(self.root)["mode"], "local")
        with mock.patch.object(detect, "_gh_ok", return_value=True):
            self.assertEqual(detect._git_info(self.root)["mode"], "github")

    def test_bak_copies_survive_uninstall_and_go_with_purge_jobs(self):
        self.install()
        self.files({"app/main.py": "x = 1\n"})
        run("init", str(self.root), "--write")
        run("uninstall", str(self.root), "--force")
        self.assertTrue((self.root / "factory/config.json.bak").is_file(), "sin --purge-jobs se conservan")
        run("install", str(self.root), "--harness", "claude")
        run("uninstall", str(self.root), "--force", "--purge-jobs")
        self.assertEqual(list((self.root / "factory").rglob("*")), [], "factory/ ya existía (por los .bak): queda vacío")


class BenchTests(unittest.TestCase):
    """El banco (bench/) vive fuera del paquete: ni el wheel ni `install` lo llevan."""

    ROOT = Path(__file__).resolve().parent.parent

    def test_wheel_excludes_bench(self):
        if not shutil.which("uv"):
            self.skipTest("uv no está instalado: no se puede construir el wheel")
        with tempfile.TemporaryDirectory() as out:
            r = subprocess.run(["uv", "build", "--wheel", "--out-dir", out, str(self.ROOT)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            import zipfile
            names = zipfile.ZipFile(next(Path(out).glob("*.whl"))).namelist()
        self.assertTrue(names)
        self.assertEqual([n for n in names if "bench" in n.split("/") or "golden" in n.split("/")], [])
        self.assertIn("software_factory/data/factory/bin/job.py", names)

    def test_install_does_not_copy_bench(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t).resolve()
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            run("install", str(root), "--harness", "claude")
            self.assertFalse((root / "bench").exists())
            self.assertEqual([p for p in root.rglob("golden_app")], [])

    def test_golden_checks_sh_is_what_init_would_generate(self):
        from software_factory import detect
        want = detect.render_checks({"stack": "python", "fast": [("Tests", "python3 -m pytest -q --tb=short")], "full_only": []})
        got = (self.ROOT / "bench" / "golden" / "checks.sh").read_bytes().decode("utf-8")
        self.assertEqual(got.replace("\r\n", "\n"), want)
        self.assertNotIn(detect.TEMPLATE_MARK, got)


if __name__ == "__main__":
    unittest.main(verbosity=2)
