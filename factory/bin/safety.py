"""factory/bin/safety.py — valores por defecto del bloque `safety` y candado de archivo portable.

Lo importan job.py, run.py y guard.py desde el directorio del script. Solo biblioteca estándar.
Regla única (docs/designs/factory-trustworthy.md, "Bloque de configuración nuevo"):
  * Si el bloque `safety` existe en config.json, toda clave ausente toma el valor de DEFAULTS;
    solo un `null` explícito significa "sin tope".
  * Si el bloque no existe, `get()` devuelve None y la fábrica conserva el comportamiento anterior.
"""
import copy
import os
import time
from contextlib import contextmanager

_READ_GIT = [["git", "status", "*"], ["git", "diff", "*"], ["git", "log", "*"], ["git", "show", "*"]]

DEFAULTS = {
    "spawn_timeout_sec": 1800,
    "run_max_idle_sec": 7200,
    "stuck_minutes": 60,
    "budget": {"per_job_usd": 5, "per_day_usd": 25, "per_week_usd": 100, "unmeasured_usd_per_spawn": 1.0},
    "scrub_env": [],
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
