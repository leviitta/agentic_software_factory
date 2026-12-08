#!/usr/bin/env python3
"""Cuenta las denegaciones del guard por job, rol y regla: la «medida de proceso» de docs/designs/fabrica-uso-real-riesgo-bajo.md.

Unidad: una línea de guard.log con rol `reviewer` (agentes reviewer-*) o `approver`; cada línea cuenta, también las repetidas.
Meta del diseño: ≤ 1 en total por job (suma de reviewer-* y approver). Un job sin guard.log tiene 0 denegaciones, por eso los jobs
se enumeran por job.json y no solo por guard.log. Las denegaciones de otros roles se informan aparte.

Uso (desde la raíz del repo):
  python bench/denials.py                        # la última bench/results/run-*
  python bench/denials.py RUTA [RUTA ...]        # carpetas con jobs (o archivos guard.log)
  python bench/denials.py --json                 # resumen y filas en JSON
Sin LLM y sin costo. Solo biblioteca estándar, Python 3.9+.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
TARGET_ROLES = ("reviewer", "approver")
GOAL = 1  # denegaciones en total por job


def latest_run(results=RESULTS):
    runs = sorted(p for p in Path(results).glob("run-*") if p.is_dir()) if Path(results).is_dir() else []
    return runs[-1] if runs else None


def _read(log):
    """Entradas de un guard.log y cantidad de líneas ilegibles."""
    entries, bad = [], 0
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            e = json.loads(line)
        except ValueError:
            bad += 1
            continue
        if isinstance(e, dict):
            entries.append(e)
        else:
            bad += 1
    return entries, bad


def collect(paths):
    """Una fila por job: {job, reviewer, approver, target, other, by: Counter[(agente, regla)], bad_lines}."""
    rows = []
    for root in map(Path, paths):
        base = root if root.is_dir() else root.parent
        dirs = {p.parent for p in base.rglob("job.json")} | {p.parent for p in base.rglob("guard.log")} if root.is_dir() else {base}
        for d in sorted(dirs):
            log = d / "guard.log"
            entries, bad = _read(log) if log.is_file() else ([], 0)
            row = {"job": d.relative_to(base).as_posix() if d != base else d.name, "reviewer": 0, "approver": 0, "other": 0,
                   "by": Counter(), "bad_lines": bad}
            for e in entries:
                role = e.get("role")
                if role in TARGET_ROLES:
                    row[role] += 1
                    row["by"][(str(e.get("agent")), str(e.get("rule")))] += 1
                else:
                    row["other"] += 1
            row["target"] = row["reviewer"] + row["approver"]
            rows.append(row)
    return rows


def summarize(rows):
    return {"jobs": len(rows), "target_total": sum(r["target"] for r in rows), "other_total": sum(r["other"] for r in rows),
            "jobs_over_goal": sum(1 for r in rows if r["target"] > GOAL), "goal": GOAL,
            "bad_lines": sum(r["bad_lines"] for r in rows)}


def render(rows):
    s = summarize(rows)
    out = [f"{'job':<46} {'reviewer':>8} {'approver':>8} {'total':>6} {'otros':>6}"]
    out += [f"{r['job']:<46} {r['reviewer']:>8} {r['approver']:>8} {r['target']:>6} {r['other']:>6}" for r in rows]
    by = Counter()
    for r in rows:
        by.update(r["by"])
    if by:
        out += ["", "Por agente y regla (reviewer-* y approver):"]
        out += [f"  {n:>3}  {agent:<16} {rule[:150]}" for (agent, rule), n in by.most_common()]
    out += ["", f"{s['target_total']} denegación(es) de reviewer-*/approver en {s['jobs']} job(s); "
                f"{s['jobs_over_goal']} de {s['jobs']} superan la meta de ≤ {GOAL} en total por job; otros roles: {s['other_total']}."]
    if s["bad_lines"]:
        out.append(f"AVISO: {s['bad_lines']} línea(s) de guard.log ilegibles, no contadas.")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("paths", nargs="*", help="carpetas con jobs o archivos guard.log (por defecto, la última bench/results/run-*)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    paths = a.paths or [p for p in [latest_run()] if p]
    if not paths:
        sys.exit("ERROR: no hay bench/results/run-*; pasa una ruta.")
    rows = collect(paths)
    if not rows:
        sys.exit("ERROR: no se encontró ningún job (job.json) ni guard.log en: " + ", ".join(map(str, paths)))
    if a.json:
        print(json.dumps({"summary": summarize(rows), "jobs": [{**r, "by": [{"agent": k[0], "rule": k[1], "n": n} for k, n in r["by"].items()]}
                                                              for r in rows]}, ensure_ascii=False, indent=2))
    else:
        print(render(rows))


if __name__ == "__main__":
    main()
