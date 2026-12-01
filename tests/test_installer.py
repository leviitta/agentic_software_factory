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
        with self.assertRaises(SystemExit):  # stack desconocido
            run("init", str(self.root))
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
        run("uninstall", str(self.root), "--force")  # init no rompe la desinstalación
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
            f.write_text(t, encoding="utf-8", newline="\n")
            self.assertEqual(subprocess.run(["bash", "-n", str(f)]).returncode, 0)
        f = self.root / "checks.sh"
        f.write_text(text, encoding="utf-8", newline="\n")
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
