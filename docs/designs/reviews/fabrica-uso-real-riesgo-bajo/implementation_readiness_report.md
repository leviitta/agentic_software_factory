# Implementation Readiness Report, Round 2 (Stage 9)

**Target:** `docs/designs/fabrica-uso-real-riesgo-bajo.md` (audit lines 338..436; 1..337 context only)
**Previous round:** `implementation_readiness_report_round1.md` (IR-01..IR-22)

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `egm-implementation-readiness` | completed |
| `egm-codebase-details` | completed |
| `egm-style` | completed |

No retries needed. All three ran as separate fresh-context subagents.

## Verdict

No Blockers. 12 Major, 14 Nit. All round-1 Blockers (IR-01, IR-02) are closed. Nearly every file:line, function name, config key and test claim in the rewritten plan matches the code (job.py, cli.py, safety.py, config.json, guard_cases.json, bench/run.py, test_factory.py). The inline-copy replacement by `merge_base(job, ref=None)` holds, because `diff_id(job, ref)` at job.py:1628 still passes an explicit ref. Review-step ordering (compute before `if missing`, job.py:1478) is feasible, and `park_human` sets `parked_from` correctly. The test config floors are valid (`compute_route` uses `floors.get(s, "low")`). Items 9 and 10 state "bloqueado hasta recrear el clon" clearly; the knock-on effect is IR2-08.

Not verified: `bench/test_guard.py` was not opened by the readiness reviewer. The style reviewer did not check source line references.

## Major

### IR2-01 (Major) - Case "destino sin git" is unreachable; error exit shape unspecified
- Persona: implementation-readiness (R2-01, R2-10), codebase-details (M3)
- Lines: 219, 365, 389. Code: cli.py:102-107, 491-503.
- `_run` calls `git_root(dest)` first, and that does `sys.exit("ERROR: DESTINO debe ser un repo git")` before `install()` runs. The test case cannot be written. The plan also does not say how the installer aborts. With `--json`, `main` turns only a `SystemExit` carrying a string into `{"ok": false, "error": ...}`.
- Fix: delete the case and the sentence. Replace it with an explicit rule for `git check-ignore --stdin` exiting with a code other than 0 or 1 (128) or a missing git binary: warn and skip, or error, and name how the test forces it (mock `subprocess.run`). Specify `sys.exit("ERROR: ...\n<lista de archivos>")`. State whether `factory/config.json`, which `copy` keeps when present (cli.py:181-182), is in `planned_paths`. The `root` parameter of `planned_paths(root, chosen)` looks unneeded.

### IR2-02 (Major) - Bench floor claim is not verifiable with `self_test`
- Persona: implementation-readiness (R2-02), codebase-details (N6)
- Lines: 424 (item 12). Code: bench/run.py:108-110, 278-311.
- "Se comprueba con `self_test`" is wrong. `self_test` checks task parsing and the judge only, and no job runs through `human_required`. A missing floor would go unnoticed, and a live run costs money. "Las superficies que usan las tareas doradas" is not named. `bench_config` defines `app`, `tests` and `auth`, and does not touch `policy`, so `surface_risk_floor` is inherited from the real config.
- Fix: write `cfg["policy"]["surface_risk_floor"]["app"] = "low"` and `["tests"] = "low"` in `bench_config`. Add an assertion on the `bench_config` result (in `self_test` or a unit test). Drop the claim that `self_test` verifies the behaviour.

### IR2-03 (Major) - `--no-renames` through `changed_files` is ambiguous and changes the gate
- Persona: implementation-readiness (R2-03, IR-10 partial), codebase-details (M2)
- Lines: 348, 352, 381. Code: job.py:1054-1059.
- `changed_files` runs `git diff --name-only mb HEAD` with default rename detection and takes no flags. It also feeds `run_gate`, `allowed_paths` and `protected_paths`. Adding `--no-renames` there makes the gate stricter (old rename paths count), and no gate test covers it.
- Fix: choose one. (a) `unclassified_files` runs its own `git diff --name-only --no-renames <merge_base(job)> HEAD`, and `changed_files` is unchanged. (b) `changed_files(job, renames=True)` takes a parameter and `unclassified_files` passes `False`. (c) `changed_files` gains `--no-renames`, the plan says the gate is stricter on purpose, and a gate test is added. Option (a) is the smallest.

### IR2-04 (Major) - Prompt wording and `wrap_diff` placement left open
- Persona: implementation-readiness (R2-04), codebase-details (N2)
- Lines: 199-203, 349-351. Code: job.py:1483, ~1505, make_spawn at 1223.
- The plan keeps the reviewer line "Revisa el diff `<base>...HEAD` en `<wt>`" (job.py:1483), which tells agents to run `git diff`. The approver has a similar instruction. It does not say whether the line is kept, reworded or removed. The goal of at most 1 denial per job depends on this. "Nonce nuevo en cada `make_spawn`" is inaccurate: `make_spawn` takes ready-made `lines` and no diff parameter. The nonce must be produced per `wrap_diff` call, once per spawn. `did` source (`diff_id(job)`), `base` (the ref `merge_base` used) and `cwd=job["worktree"]` are not stated. The caps cannot be a module constant because `CFG` is `None` at import (job.py:97).
- Fix: give the exact new line, for example "El diff completo está en el bloque DIFF de este prompt; no ejecutes git diff", for reviewer and approver. State that `wrap_diff` returns a list of lines appended to `lines` inside the per-reviewer loop. State that git runs with `cwd=job["worktree"]` (the approver spawn uses `cwd=REPO`). Make the caps a function such as `review_caps()`.

### IR2-05 (Major) - `cmd_summary` count has no defined output
- Persona: implementation-readiness (R2-05, IR-05 partial), codebase-details (M4)
- Lines: 357, 381. Code: job.py:1993-2020.
- `cmd_summary` prints one line per job and has no aggregate section. Test 4(c) asserts on an unspecified output.
- Fix: give an exact trailing line, for example `sin clasificar: N job(s) estacionados por archivos sin clasificar`, printed after the loop. Say whether it prints when N=0. Pack fewer than six assertions in test (c).

### IR2-06 (Major) - CUJ 3 file list contradicts `planned_paths`
- Persona: implementation-readiness (R2-06, IR-03 partial)
- Lines: 144, 219, 365, 389.
- CUJ 3 lists `.claude/settings.json` among the excluded files the installer reports. The plan says `planned_paths` does not cover merged or edited files (`settings.json`, `.gitignore`, `.graphifyignore`). `doctor` (manifest `owned`) would include them (see IR2-13). The item 5 test only says "nombra los archivos".
- Fix: remove `.claude/settings.json` from CUJ 3, or add the merged files to `planned_paths`. Name the exact files the test asserts, for example `factory/config.json` and a `.claude/agents/<x>.md` file.

### IR2-07 (Major) - `cmd_resume` `diff_size` branch cannot reuse `_resume_after_budget` as written
- Persona: codebase-details (M1), implementation-readiness (R2-07, R2-09)
- Lines: 348, 355, 380. Code: job.py:1795-1854 (`_resume_after_budget` at 1808-1822, 1845-1854).
- `_resume_after_budget` calls `spend_report`. If a budget cap is exceeded it saves the job, leaves it parked and returns "Sube ese tope con raise-budget" with exit 0. For `diff_size` that is the wrong message and the wrong exit code. It points to `raise-budget`, which the same line says must keep refusing `diff_size`. The plan also says the size check fails with `Refused` and "sin guardar nada", while `_resume_after_budget` saves on one path. The "comprobación de tamaño sin lanzar excepción" has no named helper: `diff_text` raises `NeedsHuman`. The `_require_budget_park` message says "presupuesto" and "usa feedback o approve" (job.py:1797-1798), which is wrong for `diff_size`.
- Fix: do not call `_resume_after_budget` for `diff_size`. Either extract the common tail (`alloc_slot`, clear `parked_reason` and `parked_kind`, `transition` to `parked_from`, `gh_label`, `save_job`) as `_unpark(job, dest, note)` for both callers, or state that a budget over-cap check does not apply. Name the non-raising helper, for example `diff_stats(d) -> (lines, bytes, over)` shared by `diff_text` and `cmd_resume`. Branch on `job.get("parked_kind") == "diff_size"` before `_require_budget_park(job, "diff_size")`, and give the `Refused` texts. Say that `test_raise_and_resume_refuse_jobs_not_parked_by_budget` (test_factory.py:779-785) is kept unchanged or updated by name.

### IR2-08 (Major) - PR split and Cambio 5 status inconsistent
- Persona: style (S3, S1), implementation-readiness (R2-17, R2-16, R2-19)
- Lines: 340, 346, 358, 360, 406-409, 431.
- Cambio 5 is "solo config" and its only target is item 9, which is blocked. The Cambio 5 PR, the claim "se verifica con `job doctor` en 0 errores sobre la config de ProyectoIS" (431) and CUJ 8 are therefore blocked too, but order step (b) (line 331 and 340) treats Cambio 5 as an independent PR. Item 9 mixes Cambio 2 and Cambio 5 config without labels. It fixes the floor and reviewers only for `ratelimit`, while line 213 also sets them for `auth` and `data`; if `auth` and `data` have no `surface_risk_floor` entry their files stay unclassified for condition 3 (line 96). Line 358 puts the `cmd_doctor` `.gitignore` warning (Cambio 3) and the sensitive-names list (Cambio 2 core) in one bullet, while line 346 puts `doctor` in its own PR. Items 6, 7, 8 and 11 carry no PR tag.
- Fix: mark Cambio 5 blocked in order step (b) and in line 431, and say that the core PR and its tests do not depend on items 9 and 10. Label each part of item 9 with its Cambio. State the floor and reviewers of `auth` and `data`, or say they already exist. Split bullet 358 or tag it `[Cambio 3]`/`[núcleo]`. Add PR tags to the remaining items. Use one label scheme (`[PR núcleo]`, `[PR Cambio 3]`, `[PR Cambio 4]`).

### IR2-09 (Major) - `diff_text` defined two ways
- Persona: style (S2)
- Lines: 349 against 196.
- The Technical Plan says `diff_text(job)` "devuelve el bloque de diff para el prompt". The detailed plan says it returns the raw diff and adds `wrap_diff(d, did, base)`, which the Technical Plan does not mention.
- Fix: align line 196 with the `diff_text`/`wrap_diff` split.

### IR2-10 (Major) - README item does not cover what the document promises
- Persona: style (S4), implementation-readiness (R2-16)
- Lines: 394 against 227, 234, 211.
- Missing: the soft per-job cap "queda dicho en el README" (234), the warning to finish or redo in-flight jobs after Cambio 4 (227), that "sin clasificar" also applies in `autonomous` (211), `review.diff_max_*`, the `diff_size` park and the `install --force` change. "La comprobación de superficies de `doctor`" does not say which warning (sensitive names or `.gitignore`).
- Fix: add those points and name the warning.

### IR2-11 (Major) - Static-analysis section is not verifiable
- Persona: style (S5)
- Line: 428-430.
- "El conteo actual de pruebas sin regresiones" gives no number. It is unclear whether `selftest` is the same as `test_factory.py` (429). "No hay otro linter en el repo" implies `compileall` is a linter. "Compilation/Build: no aplica" is followed by a `compileall` command.
- Fix: "todas las pruebas pasan, incluidas las nuevas", state the `selftest` / `test_factory.py` relation, drop the linter phrase, and write "no hay paso de build; verificación de sintaxis: ...".

### IR2-12 (Major) - Target "at most 1 denial per job" can be read per role
- Persona: style (S6)
- Lines: 432, 340(d). Definition at 58 and 92; per role and rule count at 239.
- "Para `reviewer-*` y `approver`" admits "1 per role".
- Fix: write "≤ 1 en total (suma de `reviewer-*` y `approver`)".

## Nit

- IR2-13 (line 358(i), 220-221). `.factory-backup/` is in `GITIGNORE` (cli.py:24-25), so the manifest is never committed and "falta el manifiesto" fires on every fresh clone or CI checkout. State that this is expected, or warn only when `factory/` is tracked. Name `.factory-backup/manifest.json`, say `owned` is a dict keyed by `rel`, and say whether `doctor` skips `MERGED` files (`.gitignore`, `.claude/settings.json`).
- IR2-14 (line 352-353, 358). `write_review_md` lists unclassified files in an unspecified format and `cmd_doctor` has no warning text. Spell out `SENSITIVE_WORDS` (`auth`, `security`, `token`, `password`, `secret`, `limiter`, `rate`, `proxy`, `env`) or point to line 98.
- IR2-15 (line 351 "~1505"). The approver recompute must say it lives inside `if v in (None, "INVALID")`. A `diff_size` raise there parks with `parked_from="approve"`. Test (b2) only asserts `parked_from=review`; add an approve case. Also state where the `diff_size` check sits in `cmd_approve` (before or after the gate check).
- IR2-16 (line 348). `merge_base` falls back to `base_ref()` (`origin/<base>` in github mode) where the old copies used `CFG["base_branch"]`. Harmless because `create_worktree` always sets `job["base_ref"]`, but say it. `diff_id` also switches from `base_ref()` to `job["base_ref"]`. For in-flight jobs with an old `job["base_ref"] == "origin/main"`, `diff_id(job)` can differ from `diff_id(job, base_sha)` (job.py:1628) and invalidate an existing approval. Add this to the in-flight caveat (line 227 covers only Cambio 4).
- IR2-17 (line 384, 377, 379, 383). Test fixtures. (a) needs a local-mode repo with a remote (`Factory` adds one only in github mode, test_factory.py:151-155): say `git remote add` plus a bare repo. (e) is written as a unit call, but `Factory` drives `job.py` as a subprocess; the observable failure is the job parking with `parked_kind=error` and a `git fetch` message, or monkeypatch `jobmod.REPO`/`jobmod.CFG` in-process. "Lanza `RuntimeError`" is a prediction, not a verified fact; write "se espera". (d2) must `git add -A` and commit after `install --no-deps` before `git rm --cached`. (b2) "también si no hay revisores" is ambiguous; give a config recipe (`routing.always=[]`, `risk=low`). Labels (b2), (b3), (d2) are irregular.
- IR2-18 (line 376). "La superficie `tests` cuenta como clasificada" is confusing because `make_config` has no `tests` surface; say "`tests/` está clasificado por la ruta fija". "Sin esto fallan `test_happy_path_local`, ..." is unconfirmed; write "se espera que fallen" and ask for a full `selftest` run after the config edit.
- IR2-19 (line 419, 202). Give the two guard case names plus `env` (`FACTORY_AGENT`, `FACTORY_JOB`) and `agent_type`, as in guard_cases.json:21-22. `known_bypass` is the wrong label for cases that expect `expect_exit: 0`, because a denial there is a false rejection; define the category or rename it. `git diff *` is already allowed for the approver (safety.py:30).
- IR2-20 (line 365). `.claude/skills/<sk>` entries are symlinks (copies on Windows without privilege). One line saying `git check-ignore --stdin` checks the link path only would remove doubt.
- IR2-21 (lines 421, 424). The file name changes between `NN-revision-congelada.md` (heading) and `NN-nombre.md` (body); "Diferido y solo si..." repeats the heading.
- IR2-22 (lines 239, 340, 45). "Mergear" contradicts the glossary "fusiona"; unify except for the state `merged`.
- IR2-23 (line 340). One sentence holds five steps (a)-(e); make it a list.
- IR2-24 (line 409). `egm_full.surfaces` is not in the glossary or elsewhere, and the clause "`commands.holdout` sin cambio" documents something that does not change. Define or drop them.
- IR2-25 (line 394, 424). Item 12 "las superficies que usan las tareas doradas" should name `app` and `tests` (see IR2-02).
- IR2-26 (lines 360, 406). Item 9 contradicts line 213 on `auth` and `data` (see IR2-08); keep one statement.

(Round-1 IR-21 residual: tags on items 6, 7, 8 are covered in IR2-08.)

## Round-1 findings: closed / partially closed / open

| Round-1 id | Sev | Status | Note |
| --- | --- | --- | --- |
| IR-01 | Blocker | Closed | `make_config`, `AutonomyTests.factory`, `bench_config` listed; floor `"low"` valid. Bench verification claim is wrong (IR2-02). |
| IR-02 | Blocker | Closed | Compute before `if missing`, `diff_text`/`wrap_diff`, bytes, `>`, `parked_from=review`, `import secrets`. Prompt wording left open (IR2-04). |
| IR-03 | Major | Partially closed | `planned_paths`, `--stdin`, pre-`try`, `force` in. Unreachable no-git case, CUJ 3 mismatch, exit shape open (IR2-01, IR2-06). |
| IR-04 | Major | Closed | Opposite polarity, `ls-files --error-unmatch`, cli.py:181-182 cited. |
| IR-05 | Major | Partially closed | Park message, `cmd_summary` owner, in-flight note in; output format of the count missing (IR2-05). |
| IR-06 | Major | Closed with new issue | `_require_budget_park(kind=)` parametrized and `raise-budget` still refuses; reuse of `_resume_after_budget` breaks the flow (IR2-07). |
| IR-07 | Major | Closed | Items 9/10 marked blocked; `commands.holdout` unchanged; `ratelimit` values complete. Knock-on on Cambio 5 PR (IR2-08). |
| IR-08 | Major | Closed | Both guard cases have `expect_exit: 0`, `cwd`, fallback. Case names missing (IR2-19). |
| IR-09 | Major | Closed | Word list in context line 98 only (IR2-14). |
| IR-10 | Major | Partially closed | `merge_base` replaces all inline copies; `--no-renames` wording ambiguous and affects the gate (IR2-03). |
| IR-11 | Major | Closed | Tests listed, (d2) fixture described; detail in IR2-17. |
| IR-12 | Major | Closed | Order steps (a), (d) and E2E (1), (2) cover baseline and post-core runs. |
| IR-13 | Major | Closed | Conflicting definition removed; Cambio 6 only. |
| IR-14 | Major | Closed | Item 1 split per function. |
| IR-15 | Major | Closed | Item 12 deferred with real task name and judge keys. |
| IR-16 | Nit | Partially closed | `RuntimeError` and bare remote specified; labels and `resolve_base_ref` call open (IR2-17). |
| IR-17 | Nit | Closed | Marks and header defined. |
| IR-18 | Nit | Closed | `CFG.get("review", {})` used. |
| IR-19 | Nit | Closed | Line numbers correct. |
| IR-20 | Nit | Closed | In Risks table (256) and Open Questions. |
| IR-21 | Nit | Closed for tests; open for items 6-8 | Missing PR tags (IR2-08). |
| IR-22 | Nit | Closed | Wording adjusted; author's contest on `selftest` accepted by the readiness reviewer. Style reviewer still flags line 430 (IR2-11). |

Open count: 0 fully open, 5 partially closed (IR-03, IR-05, IR-10, IR-16, IR-21), 17 closed.
