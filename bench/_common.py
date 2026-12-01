"""Utilidades del banco con agentes reales (PR 0).

Solo biblioteca estándar y Python 3.9+: el banco corre antes que factory/bin/safety.py.
El banco NUNCA corre en el CI ni en `factory/bin/selftest`: exige FACTORY_BENCH=1.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"


class BudgetExceeded(RuntimeError):
    pass


def require_bench():
    """Una llamada real cuesta dinero: solo con opt-in explícito."""
    if os.environ.get("FACTORY_BENCH") != "1":
        sys.exit("El banco gasta dinero real. Ejecútalo con FACTORY_BENCH=1 (o usa --self-test / --dry-run).")


class Budget:
    """Cuenta el gasto acumulado y se niega a lanzar una llamada nueva si ya superó el tope.

    Límite conocido: no puede impedir que UNA llamada supere el tope; solo limita cuántas se hacen.
    """

    def __init__(self, max_usd):
        self.max_usd = float(max_usd)
        self.spent = 0.0

    def before_call(self):
        if self.spent > self.max_usd:
            raise BudgetExceeded(f"gasto acumulado {self.spent:.4f} USD supera --max-usd {self.max_usd:.2f}")

    def add(self, usd):
        if isinstance(usd, (int, float)):
            self.spent += float(usd)


# ----------------------------------------------------------------------------
# Repo temporal con el hook de registro
# ----------------------------------------------------------------------------
PROBE_AGENT = """---
name: probe
description: Agente de prueba del banco: crea probe.txt y ejecuta un echo.
tools: Bash, Write
---
Eres un agente de prueba. Haz exactamente lo que pide el prompt, sin explicaciones.
"""


def make_repo(base, probe_hook_path, probe_out):
    """Crea un repo git vacío con un hook PreToolUse que registra lo que recibe. Devuelve su ruta."""
    repo = Path(tempfile.mkdtemp(prefix="factory-bench-", dir=str(base) if base else None))
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / ".claude" / "agents").mkdir(parents=True)
    (repo / ".claude" / "agents" / "probe.md").write_text(PROBE_AGENT, encoding="utf-8")
    hook_cmd = f'"{sys.executable}" "{probe_hook_path}"'
    settings = {"hooks": {"PreToolUse": [{"matcher": "Write|Bash", "hooks": [
        {"type": "command", "command": hook_cmd, "timeout": 20}]}]}}
    (repo / ".claude" / "settings.json").write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    (repo / "README.md").write_text("repo temporal del banco\n", encoding="utf-8")
    env = dict(os.environ, GIT_AUTHOR_NAME="bench", GIT_AUTHOR_EMAIL="bench@example.com",
               GIT_COMMITTER_NAME="bench", GIT_COMMITTER_EMAIL="bench@example.com")
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "init"], check=True, env=env)
    Path(probe_out).write_text("", encoding="utf-8")
    return repo


# ----------------------------------------------------------------------------
# Lectura de resultados
# ----------------------------------------------------------------------------
def read_probe(probe_out):
    """Lee las líneas JSON que escribió probe_hook.py; ignora líneas truncadas."""
    recs = []
    p = Path(probe_out)
    if not p.is_file():
        return recs
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            recs.append(json.loads(line))
        except ValueError:
            pass
    return recs


def parse_claude_json(stdout):
    """La salida de `claude -p --output-format json` es un objeto JSON. Devuelve {} si no lo es."""
    try:
        data = json.loads(stdout)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def summarize(data, recs, repo, flags_help):
    """Convierte lo observado en las celdas de la tabla. Cada celda es un valor simple, nunca vacío."""
    usd = data.get("total_cost_usd")
    usage = data.get("usage")
    agent_types = sorted({str(r.get("stdin", {}).get("agent_type")) for r in recs
                          if isinstance(r.get("stdin"), dict) and "agent_type" in r["stdin"]})
    inherited = any(isinstance(r.get("env"), dict) and r["env"].get("FACTORY_AGENT") == "probe" for r in recs)
    tools = sorted({str(r.get("stdin", {}).get("tool_name")) for r in recs if isinstance(r.get("stdin"), dict)})
    probe_txt = Path(repo) / "probe.txt"
    return {
        "artefacto": "si" if probe_txt.is_file() and probe_txt.read_text(encoding="utf-8").strip() == "ok" else "no",
        "costo": f"{usd:.4f}" if isinstance(usd, (int, float)) else "no medido",
        "campos_usage": ",".join(sorted(usage)) if isinstance(usage, dict) and usage else "ninguno",
        "claves_json": ",".join(sorted(data)) if data else "ninguna (salida no JSON)",
        "is_error": str(data.get("is_error", "ausente")),
        "agent_type": ",".join(agent_types) if agent_types else "no llego",
        "entorno_heredado": "si" if inherited else "no",
        "hook_disparo": "si" if recs else "no",
        "herramientas_vistas": ",".join(tools) if tools else "ninguna",
        "permission_denials": json.dumps(data.get("permission_denials", "ausente"), ensure_ascii=False),
        "max_budget_usd": "existe" if "--max-budget-usd" in flags_help else "no existe",
    }


# ----------------------------------------------------------------------------
# Prueba de candado de archivo (responde: ¿excluyen dos procesos sobre este sistema de archivos?)
# ----------------------------------------------------------------------------
_CHILD = r"""
import os, sys, time
path, mode, hold = sys.argv[1], sys.argv[2], float(sys.argv[3])
fh = open(path, "a+")
try:
    if os.name == "nt":
        import msvcrt
        fh.seek(0)
        msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
except (OSError, IOError):
    print("DENEGADO")
    sys.exit(0)
print("TOMADO", flush=True)
time.sleep(hold)
"""


def probe_lock(directory):
    """Lanza dos procesos: el primero toma un candado exclusivo y lo sostiene 3 s; el segundo
    intenta tomarlo sin bloquear a 1 s. El candado funciona si el segundo es DENEGADO."""
    lock = Path(directory) / "probe.lock"
    lock.write_text("", encoding="utf-8")
    first = subprocess.Popen([sys.executable, "-c", _CHILD, str(lock), "hold", "3"],
                             stdout=subprocess.PIPE, text=True)
    try:
        got_first = first.stdout.readline().strip() if first.stdout else ""  # espera a que el primero confirme
        time.sleep(1)
        second = subprocess.run([sys.executable, "-c", _CHILD, str(lock), "try", "0"],
                                capture_output=True, text=True, timeout=30)
        got_second = second.stdout.strip()
    finally:
        first.wait(timeout=30)
        try:
            lock.unlink()
        except OSError:
            pass
    ok = got_first == "TOMADO" and got_second == "DENEGADO"
    return {"ok": ok, "detalle": f"primero={got_first or '?'} segundo={got_second or '?'}"}


def cleanup(repo):
    shutil.rmtree(str(repo), ignore_errors=True)
