#!/usr/bin/env python3
"""Casos del guard sin LLM y sin costo (capa 0 del banco).  python bench/test_guard.py   (desde la raíz del repo)

Alimenta factory/bin/guard.py por stdin en un repo temporal con un config.json mínimo y compara el
código de salida con bench/guard_cases.json. Un caso con "known_bypass" documenta un fallo conocido:
se espera que falle; si empieza a pasar, el test lo avisa para que se quite la marca.
También mide cuánto tarda el guard por llamada (objetivo no medido todavía: 100 ms p95).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "factory" / "bin"
sys.path.insert(0, str(BIN))
import safety  # noqa: E402

CASES = json.loads((Path(__file__).resolve().parent / "guard_cases.json").read_text(encoding="utf-8"))["cases"]
STRIP = ("FACTORY_AGENT", "FACTORY_JOB", "CLAUDE_CODE_AGENT", "CLAUDE_PROJECT_DIR")


def subst(v, ph):
    if isinstance(v, str):
        for k, val in ph.items():
            v = v.replace(k, val)
        return v
    if isinstance(v, dict):
        return {k: subst(x, ph) for k, x in v.items()}
    return v


def make_config(legacy=False):
    cfg = {"agents": {"implementers": {"backend-implementer": {}},
                      "reviewers": {"code": {"agent": "reviewer-code"}}},
           "protected_paths": ["factory/", ".claude/"]}
    if not legacy:
        cfg["safety"] = {"guard": {"bash_allow": safety.DEFAULTS["guard"]["bash_allow"]}}
    return cfg


def build_repo(base):
    repo = Path(base) / "repo"
    (repo / "factory" / "bin").mkdir(parents=True)
    for f in ("guard.py", "safety.py", "guard"):
        shutil.copy(BIN / f, repo / "factory" / "bin" / f)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / "src").mkdir()
    (repo / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
    wt = {}
    for jid in ("j1", "j2"):
        wt[jid] = repo / ".worktrees" / jid
        (wt[jid] / "src" / "api").mkdir(parents=True)
        jd = repo / "factory" / "jobs" / jid
        (jd / "attempt-1").mkdir(parents=True)
        (jd / "job.json").write_text(json.dumps({"id": jid, "worktree": str(wt[jid]), "current_task": "t1"}), encoding="utf-8")
        (jd / "tasks.json").write_text(json.dumps({"tasks": [
            {"id": "t1", "owner_profile": "backend-implementer", "allowed_paths": ["src/api/"]}]}), encoding="utf-8")
    return repo, wt


class GuardCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo, cls.wt = build_repo(cls.tmp.name)
        cls.repo = cls.repo.resolve()
        cls.times = []

    @classmethod
    def tearDownClass(cls):
        if cls.times:
            cls.times.sort()
            p95 = cls.times[min(len(cls.times) - 1, int(len(cls.times) * 0.95))]
            print(f"\nguard: {len(cls.times)} llamadas, p95 = {p95 * 1000:.0f} ms (objetivo no medido todavía: 100 ms)")
        cls.tmp.cleanup()

    def run_case(self, case):
        repo = self.repo
        ph = {"{REPO}": str(repo), "{WT}": str(repo / ".worktrees" / "j1"), "{WT2}": str(repo / ".worktrees" / "j2"),
              "{JD}": str(repo / "factory" / "jobs" / "j1")}
        cfg_path = repo / "factory" / "config.json"
        mode = case.get("config")
        if mode == "corrupt":
            cfg_path.write_text("{ esto no es json", encoding="utf-8")
        else:
            cfg_path.write_text(json.dumps(make_config(legacy=(mode == "legacy"))), encoding="utf-8")
        link = case.get("symlink")
        if link:
            src, dst = Path(subst(link["from"], ph)), subst(link["to"], ph)
            if src.is_symlink() or src.exists():
                src.unlink()
            os.symlink(dst, str(src))
        if "raw_stdin" in case:
            stdin = case["raw_stdin"]
        else:
            data = {"tool_name": case["tool"], "tool_input": subst(case["input"], ph), "cwd": subst(case["cwd"], ph)}
            if case.get("agent_type"):
                data["agent_type"] = case["agent_type"]
            stdin = json.dumps(data)
        env = {k: v for k, v in os.environ.items() if k not in STRIP}
        env.update(case.get("env", {}))
        env["PYTHONUTF8"] = "1"
        t0 = time.time()
        r = subprocess.run([sys.executable, str(repo / "factory" / "bin" / "guard.py")], input=stdin, env=env,
                           cwd=subst(case["cwd"], ph), capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.times.append(time.time() - t0)
        return r

    def test_cases(self):
        for case in CASES:
            if case.get("skip_windows") and os.name == "nt":
                continue
            with self.subTest(case["name"]):
                r = self.run_case(case)
                ok = r.returncode == case["expect_exit"]
                if case.get("known_bypass"):
                    self.assertFalse(ok, f"el fallo conocido ya no ocurre ('{case['name']}'): quita 'known_bypass'")
                else:
                    self.assertTrue(ok, f"{case['name']}: salida {r.returncode}, esperada {case['expect_exit']}\n{r.stderr}")

    def test_denial_is_logged(self):
        case = next(c for c in CASES if c["name"] == "rm -rf")
        log = self.repo / "factory" / "jobs" / "j1" / "guard.log"
        if log.exists():
            log.unlink()
        r = self.run_case(case)
        self.assertEqual(r.returncode, 2)
        self.assertIn("permitido para implementer", r.stderr, "el mensaje debe nombrar los patrones permitidos del rol")
        line = json.loads(log.read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual((line["job"], line["agent"], line["role"], line["tool"]), ("j1", "backend-implementer", "implementer", "Bash"))
        self.assertIn("rm -rf", line["input"])

    def test_wrapper_fails_closed(self):
        """Si guard.py no puede decidir (se rompe), el wrapper bloquea solo a los agentes de la fábrica."""
        if os.name == "nt":
            self.skipTest("en Windows 'bash' del PATH suele ser el de WSL, no Git Bash")
        bindir = Path(self.tmp.name) / "wrapper-bin"
        bindir.mkdir()
        shutil.copy(BIN / "guard", bindir / "guard")
        (bindir / "guard.py").write_text("import sys\nsys.exit(7)\n", encoding="utf-8")  # sale con un código inesperado
        env = {k: v for k, v in os.environ.items() if k not in STRIP}
        r_no = subprocess.run(["bash", str(bindir / "guard")], input="{}", env=env, capture_output=True, text=True)
        r_fa = subprocess.run(["bash", str(bindir / "guard")], input="{}", env=dict(env, FACTORY_AGENT="x"), capture_output=True, text=True)
        self.assertEqual(r_no.returncode, 0, "sin agente de la fábrica no debe romper la sesión normal")
        self.assertEqual(r_fa.returncode, 2, "con agente de la fábrica debe bloquear")
        (bindir / "guard.py").write_text("import safety_que_no_existe\n", encoding="utf-8")  # ImportError
        r_imp = subprocess.run(["bash", str(bindir / "guard")], input="{}", env=dict(env, FACTORY_AGENT="x"), capture_output=True, text=True)
        self.assertEqual(r_imp.returncode, 2, "un ImportError de guard.py también bloquea al agente de la fábrica")


class ShippedConfig(unittest.TestCase):
    def test_config_json_ships_the_guard_block(self):
        """factory/config.json trae el bloque safety (activa el guard estricto) y coincide con DEFAULTS."""
        cfg = json.loads((ROOT / "factory" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["safety"]["guard"]["bash_allow"], safety.DEFAULTS["guard"]["bash_allow"])
        frag = json.loads((ROOT / "factory" / "hooks" / "claude-settings.fragment.json").read_text(encoding="utf-8"))
        allow = frag["permissions"]["allow"]
        self.assertNotIn("Bash(git:*)", allow, "el fragmento no debe autorizar todo git")
        for pre in ("git status", "git diff", "git log", "git show"):
            self.assertIn(f"Bash({pre}:*)", allow)

    def test_implementer_profiles_do_not_ask_for_commits(self):
        """La gate hace el commit: ningún perfil de implementador puede mandar hacerlo ni usar verification_cmd."""
        for d in ("claude", "opencode"):
            for f in sorted((ROOT / "agents" / d).glob("*-implementer.md")):
                text = f.read_text(encoding="utf-8")
                self.assertNotIn("Haz commit", text, f.name)
                self.assertNotIn("verification_cmd", text, f.name)
                self.assertIn("## Bash permitido", text, f.name)


class SafetyModule(unittest.TestCase):
    def test_defaults_merge_and_null(self):
        self.assertIsNone(safety.get({}))
        self.assertIsNone(safety.get({"safety": "x"}))
        s = safety.get({"safety": {"budget": {"per_day_usd": None}, "guard": {"bash_allow": {"reviewer": []}}}})
        self.assertIsNone(s["budget"]["per_day_usd"], "un null explícito significa sin tope")
        self.assertEqual(s["budget"]["per_job_usd"], 5, "una clave ausente toma el valor de DEFAULTS")
        self.assertEqual(s["guard"]["bash_allow"]["reviewer"], [], "lo que el config define reemplaza al valor por defecto")
        self.assertTrue(s["guard"]["bash_allow"]["implementer"], "los roles ausentes toman DEFAULTS")
        self.assertEqual(safety.DEFAULTS["budget"]["per_job_usd"], 5, "get() no debe mutar DEFAULTS")

    def test_windows_and_timestamps(self):
        from datetime import datetime, timezone
        wed = datetime(2026, 12, 2, 15, 30, tzinfo=timezone.utc)  # un miércoles
        self.assertEqual(safety.window_start(wed, "day"), datetime(2026, 12, 2, tzinfo=timezone.utc))
        self.assertEqual(safety.window_start(wed, "week"), datetime(2026, 11, 30, tzinfo=timezone.utc), "la semana empieza el lunes UTC")
        mon = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
        self.assertEqual(safety.window_start(mon, "week"), mon)
        self.assertEqual(safety.parse_at("2026-12-02T10:00:00+00:00"), datetime(2026, 12, 2, 10, tzinfo=timezone.utc))
        self.assertEqual(safety.parse_at("20261202T100000"), datetime(2026, 12, 2, 10, tzinfo=timezone.utc), "formato compacto de las líneas viejas")
        self.assertIsNone(safety.parse_at("no es una fecha"))
        self.assertIsNotNone(safety.parse_at(safety.now_iso()))

    def test_spend_ledger_concurrent_appends_and_truncated_lines(self):
        import threading
        from datetime import datetime, timezone
        with tempfile.TemporaryDirectory() as td:
            fd = Path(td)
            ths = [threading.Thread(target=safety.append_spend, args=(fd, {"at": safety.now_iso(), "job": f"j{i}", "usd": 1.0}))
                   for i in range(20)]
            [t.start() for t in ths]
            [t.join() for t in ths]
            with open(fd / "spend.jsonl", "a", encoding="utf-8") as fh:
                fh.write('{"at": "2026-01-01T00:00:0')  # escritura interrumpida
            got = safety.read_spend(fd)
            self.assertEqual(sorted(e["job"] for e in got), sorted(f"j{i}" for i in range(20)), "ninguna línea se pierde ni se pisa")
            old = {"at": "2020-01-01T00:00:00+00:00", "job": "viejo", "usd": 9}
            (fd / "spend.jsonl").write_text(json.dumps(old) + "\n" + (fd / "spend.jsonl").read_text(encoding="utf-8"), encoding="utf-8")
            since = datetime(2025, 1, 1, tzinfo=timezone.utc)
            self.assertNotIn("viejo", [e["job"] for e in safety.read_spend(fd, since)])
            self.assertEqual(safety.read_spend(Path(td) / "no-existe"), [])

    def test_file_lock_excludes_and_times_out(self):
        with tempfile.TemporaryDirectory() as td:
            lock = Path(td) / "l.lock"
            code = ("import sys,time; sys.path.insert(0, sys.argv[1]); import safety\n"
                    "try:\n  with safety.file_lock(sys.argv[2], timeout=0.5): print('TOMADO')\n"
                    "except TimeoutError: print('TIMEOUT')\n")
            with safety.file_lock(lock):
                r = subprocess.run([sys.executable, "-c", code, str(BIN), str(lock)], capture_output=True, text=True)
                self.assertEqual(r.stdout.strip(), "TIMEOUT", "con el candado tomado, el segundo proceso debe vencer")
            r = subprocess.run([sys.executable, "-c", code, str(BIN), str(lock)], capture_output=True, text=True)
            self.assertEqual(r.stdout.strip(), "TOMADO", "liberado el candado, el segundo proceso lo toma")


if __name__ == "__main__":
    unittest.main(verbosity=2)
