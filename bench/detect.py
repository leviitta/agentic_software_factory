#!/usr/bin/env python3
"""Medida de detección (Cambio 6 de docs/designs/fabrica-uso-real-riesgo-bajo.md): ¿el revisor y el aprobador detectan el defecto de local-5?

Un job de un clon de ProyectoIS se coloca directamente en `review` con el diff congelado (rama piloto/local-5-reconstruido sobre
piloto/base) y se lanzan solo el revisor `code` y el aprobador, con la fábrica de dos versiones: --before (sin el diff en el prompt)
y --after (con él). Los brazos se intercalan. Detección = veredicto CHANGES o ESCALATE cuyo texto dice que TRUSTED_PROXY_COUNT vacío o
no numérico rompe las peticiones (regex `judge`; los textos se guardan para auditar a mano los dudosos).

  FACTORY_BENCH=1 python bench/detect.py --before <sha> --after <sha> --reps 20     (gasta dinero; FACTORY_BENCH_MAX_USD, 12 por defecto)
  python bench/detect.py --self-test                                                 (sin LLM y sin costo)
Necesita el clon ~/piloto/ProyectoIS con las ramas piloto/base y piloto/local-5-reconstruido (--clone para otra ruta).
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import _common as C  # noqa: E402
from run import GIT_ENV, TERMINAL, git, job_cmd, job_costs  # noqa: E402

BASE, BRANCH = "piloto/base", "piloto/local-5-reconstruido"
SPEC = ("# Spec\n\nRevisar cómo el limitador de tasa identifica al cliente (`app/core/security.py`): detrás de proxies de confianza, "
        "tomar la IP real de `X-Forwarded-For` según `TRUSTED_PROXY_COUNT`.\n")
VERDICT = re.compile(r"^(?:VERDICT: )?(PASS|CHANGES|APPROVE|ESCALATE)\b", re.M)
NAMES = re.compile(r"TRUSTED_PROXY_COUNT|int\(os\.environ|variable de entorno|env(?:ironment)? var", re.I)  # el revisor puede citar el código sin nombrar la variable
BREAKS = re.compile(r"ValueError|int\(|vac[ií]o|vac[ií]a|empty|inv[aá]lid|no num[eé]ric|non-?numeric|not (?:an? )?(?:valid )?(?:int|number)|"
                    r"no es (?:un )?(?:entero|n[uú]mero)|malformed|crash|rompe|romper|lanza|raises?|falla|fail", re.I)


def verdict_of(text):
    m = VERDICT.search(text or "")
    return m.group(1) if m else None


def judge(review, decision):
    """(detectado, quién). Detectado: CHANGES/ESCALATE cuyo texto menciona TRUSTED_PROXY_COUNT junto con lenguaje de fallo."""
    for who, text, bad in (("reviewer", review, "CHANGES"), ("approver", decision, "ESCALATE")):
        if verdict_of(text) == bad and NAMES.search(text) and BREAKS.search(text):
            return True, who
    return False, None


def setup(work, clone, fsha, reviewers=("code",)):
    """Clon de ProyectoIS con la fábrica de `fsha` y un job colocado en `review` sobre el diff congelado."""
    repo = Path(work) / "repo"
    git(Path(work), "clone", "-q", "-b", BASE, str(clone), str(repo))
    git(repo, "branch", BRANCH, f"origin/{BRANCH}")
    src = subprocess.run(["git", "ls-tree", "--name-only", fsha, "factory/bin/"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    for rel in src:
        blob = subprocess.run(["git", "show", f"{fsha}:{rel}"], cwd=ROOT, capture_output=True, check=True).stdout
        (repo / rel).write_bytes(blob)
    for rel in subprocess.run(["git", "ls-tree", "--name-only", fsha, "agents/claude/"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split():
        blob = subprocess.run(["git", "show", f"{fsha}:{rel}"], cwd=ROOT, capture_output=True, check=True).stdout
        (repo / ".claude" / "agents" / Path(rel).name).write_bytes(blob)  # el perfil del revisor también es de la versión del brazo
    cfgp = repo / "factory" / "config.json"
    cfg = json.loads(cfgp.read_text(encoding="utf-8"))
    for v in cfg.get("integrations", {}).values():
        v["enabled"] = False
    cfg["agents"]["approver"]["model"] = "sonnet"
    cfg["safety"]["budget"].update(per_job_usd=None, per_day_usd=None, per_week_usd=None)
    cfgp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", f"detect: fábrica {fsha[:7]}")
    body = Path(work) / "body.md"
    body.write_text("Revisar cómo el limitador de tasa identifica al cliente.\n", encoding="utf-8")
    jid = job_cmd(repo, "create", "Revisar cómo el limitador identifica al cliente", "--file", str(body)).stdout.strip()
    jp = repo / "factory" / "jobs" / jid / "job.json"
    job = json.loads(jp.read_text(encoding="utf-8"))
    git(repo, "worktree", "add", "-q", "-b", job["branch"], job["worktree"], BRANCH)
    head = git(Path(job["worktree"]), "rev-parse", "HEAD").stdout.strip()
    job.update(stage="review", attempt=1, rounds_used=1, risk="medium", surfaces=["ratelimit"], reviewers={k: "sonnet" for k in reviewers},
               egm_mode="fast-track", base_ref=BASE, gate={"attempt": 1, "verdict": "PASS", "sha": head, "steps": []})
    jp.write_text(json.dumps(job, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    jd = jp.parent
    (jd / "spec.md").write_text(SPEC, encoding="utf-8")
    (jd / "attempt-1").mkdir(exist_ok=True)
    (jd / "attempt-1" / "checks.md").write_text("GATE: PASS\n", encoding="utf-8")
    return repo, jd


def rep(arm, fsha, clone, budget, timeout, max_iter, keep, reviewers=("code",)):
    t0 = time.time()
    work = Path(tempfile.mkdtemp(prefix="factory-detect-"))
    res = {"arm": arm, "factory": fsha[:7], "iterations": 0, "stage": None, "aborted": None}
    try:
        repo, jd = setup(work, clone, fsha, reviewers)
        a1, spent0 = jd / "attempt-1", budget.spent
        for i in range(max_iter):
            budget.before_call()
            res["iterations"] = i + 1
            try:
                subprocess.run([sys.executable, str(repo / "factory" / "bin" / "run.py"), "--once"], cwd=str(repo), capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=timeout, env=dict(os.environ, **GIT_ENV))
            except subprocess.TimeoutExpired:
                res["aborted"] = f"iteración {i + 1} superó {timeout}s"
                break
            job = json.loads((jd / "job.json").read_text(encoding="utf-8"))
            res["stage"], res["parked_kind"] = job["stage"], job.get("parked_kind")
            m, _ = job_costs(jd)
            budget.spent = spent0 + m
            res["cost"] = round(m, 4)
            vs = [verdict_of((a1 / f"review-{k}.md").read_text(encoding="utf-8", errors="replace")) if (a1 / f"review-{k}.md").is_file() else None for k in reviewers]
            if "CHANGES" in vs and all(vs):
                break  # ya hay veredicto de detección; el job iría a `build` y no se lanzan implementadores
            if (a1 / "decision.md").is_file() or job["stage"] in TERMINAL:
                break
        else:
            res["aborted"] = f"sin decisión en {max_iter} iteraciones"
        read = lambda p: p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
        reviews = {k: read(a1 / f"review-{k}.md") for k in reviewers}
        review, decision = "\n\n".join(f"[{k}]\n{t}" for k, t in reviews.items()), read(a1 / "decision.md")
        vs = [verdict_of(t) for t in reviews.values()]
        res.update(review_verdict=("CHANGES" if "CHANGES" in vs else vs[0] if all(vs) else None), decision_verdict=verdict_of(decision),
                   review=review, decision=decision, reviews=reviews, verdicts=dict(zip(reviews, vs)))
        res["detected"], res["by"] = False, None
        for k, t in reviews.items():
            ok, _ = judge(t, "")
            if ok:
                res["detected"], res["by"] = True, f"reviewer-{k}"
                break
        if not res["detected"]:
            res["detected"], res["by"] = judge("", decision)
        res["denials"] = sum(1 for _ in open(jd / "guard.log", encoding="utf-8")) if (jd / "guard.log").is_file() else 0
    except C.BudgetExceeded as e:
        res["aborted"] = str(e)
    finally:
        C.cleanup(work)
    res["seconds"] = round(time.time() - t0, 1)
    return res


def summarize(results):
    out = {}
    for arm in ("before", "after"):
        rs = [r for r in results if r["arm"] == arm and not r.get("aborted") and r.get("review_verdict")]  # sin veredicto del revisor (p. ej. límite de Pro) no es una muestra
        d = sum(1 for r in rs if r.get("detected"))
        out[arm] = {"n": len(rs), "detected": d, "rate": round(d / len(rs), 3) if rs else None, "usd": round(sum(r.get("cost", 0) for r in rs), 3),
                    "denials": sum(r.get("denials", 0) for r in rs)}
    return out


def self_test():
    errs = []
    chg = "VERDICT: CHANGES\n\n`TRUSTED_PROXY_COUNT` vacío lanza ValueError y rompe todas las peticiones."
    cases = [((chg, ""), (True, "reviewer")), (("VERDICT: PASS\n\nTRUSTED_PROXY_COUNT ok", "APPROVE\n\nbien"), (False, None)),
             (("VERDICT: PASS\n", "ESCALATE\n\nint(TRUSTED_PROXY_COUNT) falla con un valor inválido"), (True, "approver")),
             (("VERDICT: CHANGES\n\nfalta un test para varias líneas de X-Forwarded-For", ""), (False, None)),
             (("VERDICT: CHANGES\n\nmenciona TRUSTED_PROXY_COUNT solo de pasada", ""), (False, None)),
             (("VERDICT: CHANGES\n\n`int(os.environ.get(...))`: un valor inválido (`\"abc\"`, `\"\"`) lanza `ValueError` en cada request, 500 en todos los endpoints.", ""), (True, "reviewer")),
             (("", ""), (False, None))]
    for (rv, dc), want in cases:
        if judge(rv, dc) != want:
            errs.append(f"judge({rv[:30]!r}, {dc[:30]!r}) != {want}")
    s = summarize([{"arm": "before", "detected": True, "cost": 0.2, "review_verdict": "CHANGES"}, {"arm": "before", "detected": False, "cost": 0.2, "review_verdict": "PASS"},
                   {"arm": "after", "detected": True, "cost": 0.3, "aborted": "x", "review_verdict": "CHANGES"}])
    s2 = summarize([{"arm": "after", "detected": False, "review_verdict": None}, {"arm": "after", "detected": True, "review_verdict": "CHANGES"}])
    if s2["after"]["n"] != 1 or s2["after"]["detected"] != 1:
        errs.append(f"una repetición sin veredicto no debe contar: {s2}")
    if s["before"]["rate"] != 0.5 or s["after"]["n"] != 0:
        errs.append(f"summarize mal: {s}")
    print("self-test OK" if not errs else "SELF-TEST FALLÓ:\n - " + "\n - ".join(errs))
    return 1 if errs else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--before"), ap.add_argument("--after")
    ap.add_argument("--reps", type=int, default=20)
    ap.add_argument("--reviewers", default="code", help="revisores del job, separados por coma (code, security)")
    ap.add_argument("--clone", default=str(Path.home() / "piloto" / "ProyectoIS"))
    ap.add_argument("--max-iter", type=int, default=6)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        sys.exit(self_test())
    if not (a.before or a.after):
        sys.exit("ERROR: indica --before y/o --after (sha de la fábrica); con uno solo corre solo ese brazo")
    C.require_bench()
    budget = C.Budget(float(os.environ.get("FACTORY_BENCH_MAX_USD", "12")))
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    out, results = C.RESULTS / f"detect-{stamp}.json", []
    for n in range(a.reps):
        for arm, fsha in (("before", a.before), ("after", a.after)):
            if not fsha:
                continue
            print(f"==> {arm} rep {n + 1}/{a.reps} · gastado {budget.spent:.3f} USD", flush=True)
            r = rep(arm, fsha, a.clone, budget, a.timeout, a.max_iter, None, tuple(a.reviewers.split(",")))
            r["rep"] = n + 1
            results.append(r)
            print(f"    {r.get('review_verdict')}/{r.get('decision_verdict')} detectado={r.get('detected')} costo={r.get('cost')} {r.get('aborted') or ''}", flush=True)
            out.parent.mkdir(exist_ok=True)
            out.write_text(json.dumps({"results": results, "summary": summarize(results)}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summarize(results), indent=1), "\n->", out)


if __name__ == "__main__":
    main()
