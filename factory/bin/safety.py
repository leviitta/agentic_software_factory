"""factory/bin/safety.py — valores por defecto del bloque `safety` y candado de archivo portable.

Lo importan job.py, run.py y guard.py desde el directorio del script. Solo biblioteca estándar.
Regla única (docs/designs/factory-trustworthy.md, "Bloque de configuración nuevo"):
  * Si el bloque `safety` existe en config.json, toda clave ausente toma el valor de DEFAULTS;
    solo un `null` explícito significa "sin tope".
  * Si el bloque no existe, `get()` devuelve None y la fábrica conserva el comportamiento anterior.
"""
import copy
import json
import os
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

_READ_GIT = [["git", "status", "*"], ["git", "diff", "*"], ["git", "log", "*"], ["git", "show", "*"]]

DEFAULTS = {
    "spawn_timeout_sec": 1800,
    "run_max_idle_sec": 7200,
    "stuck_minutes": 60,
    "budget": {"per_job_usd": 5, "per_day_usd": 25, "per_week_usd": 100, "unmeasured_usd_per_spawn": 1.0},
    "scrub_env": [],
    "quota_patterns": [r"you['’]ve hit your [\w-]+ limit"],  # regex (sin distinguir mayúsculas) del mensaje de límite de uso de Pro («You've hit your 5-hour limit · resets 3am»); vacía = sin detección
    "quota_reset_hours": 5,  # estimación de la espera hasta que la ventana de Pro se reinicia
    "quota_max_hits": 3,  # golpes de cuota de un job antes de pasarlo a una persona
    "guard": {"bash_allow": {
        "implementer": [["bash", "factory/checks.sh", "--fast"]] + _READ_GIT,
        "reviewer": _READ_GIT,
        "intake": [["git", "log", "*"], ["git", "show", "*"]],
        "spec-writer": [["git", "log", "*"], ["git", "show", "*"], ["git", "status", "*"]],
        "approver": [["git", "diff", "*"], ["git", "log", "*"], ["git", "show", "*"]],
    }},
}


def _merge(base, over):
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _merge(base[k], v)
        else:
            base[k] = v
    return base


def get(cfg):
    """El bloque `safety` completado con DEFAULTS, o None si la config no lo tiene."""
    block = cfg.get("safety") if isinstance(cfg, dict) else None
    if not isinstance(block, dict):
        return None
    return _merge(copy.deepcopy(DEFAULTS), block)


def _poll(attempt, timeout):
    deadline = time.time() + timeout
    while True:
        try:
            attempt()
            return
        except OSError:
            if time.time() >= deadline:
                raise TimeoutError(f"no se obtuvo el candado en {timeout} s")
            time.sleep(0.1)


@contextmanager
def file_lock(path, timeout=None):
    """Candado exclusivo de archivo (flock en Unix, msvcrt en Windows).

    timeout=None bloquea (en Windows LK_LOCK reintenta ~10 s y luego lanza OSError);
    con un número de segundos sondea sin bloquear y lanza TimeoutError al vencer.
    """
    fh = open(path, "a+")
    locked = False
    try:
        if os.name == "nt":
            import msvcrt
            fh.seek(0)
            if timeout is None:
                msvcrt.locking(fh.fileno(), msvcrt.LK_LOCK, 1)
            else:
                _poll(lambda: msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1), timeout)
        else:
            import fcntl
            if timeout is None:
                fcntl.flock(fh, fcntl.LOCK_EX)
            else:
                _poll(lambda: fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB), timeout)
        locked = True
        yield
    finally:
        try:
            if locked:
                if os.name == "nt":
                    import msvcrt
                    fh.seek(0)
                    msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(fh, fcntl.LOCK_UN)
        finally:
            fh.close()


# ----------------------------------------------------------------------------
# Libro de gasto central (factory/spend.jsonl) y ventanas de tiempo
# ----------------------------------------------------------------------------
def now_iso():
    """Mismo formato que now() de job.py: YYYY-MM-DDTHH:MM:SS+00:00 (Python 3.9 lo parsea con fromisoformat)."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def parse_at(value):
    """Acepta el formato de now() y el compacto %Y%m%dT%H%M%S de las líneas viejas de costs.jsonl (UTC)."""
    text = str(value)
    try:
        return datetime.strptime(text, "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc)
    except ValueError:
        pass
    try:
        d = datetime.fromisoformat(text)
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def window_start(now, scope):
    """Inicio de la ventana en UTC: 'day' a las 00:00; 'week' el lunes a las 00:00."""
    d = now.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    if scope == "week":
        d -= timedelta(days=d.weekday())
    return d


def append_spend(factory_dir, entry):
    """Agrega una línea a factory/spend.jsonl serializando con factory/spend.lock."""
    fd = Path(factory_dir)
    with file_lock(fd / "spend.lock"):
        with open(fd / "spend.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_spend(factory_dir, since=None):
    """Entradas del libro desde `since` (datetime UTC), en orden cronológico. Lee de atrás hacia adelante,
    ignora líneas truncadas y se detiene al salir de la ventana (el archivo es solo de agregado)."""
    p = Path(factory_dir) / "spend.jsonl"
    if not p.is_file():
        return []
    out = []
    for line in reversed(p.read_text(encoding="utf-8", errors="replace").splitlines()):
        try:
            e = json.loads(line)
        except ValueError:
            continue  # línea truncada por una escritura interrumpida
        if not isinstance(e, dict):
            continue
        t = parse_at(e.get("at"))
        if since is not None and t is not None and t < since:
            break
        out.append(e)
    return out[::-1]
