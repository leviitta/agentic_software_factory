# Implementation Readiness Report (Stage 9)

**Target:** `docs/designs/fabrica-uso-real-riesgo-bajo.md` (lines 335..416, `## Detailed Implementation Plan` to the end). Lines 1..334 are context only.

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `egm-implementation-readiness` | completed |
| `egm-codebase-details` | completed |
| `egm-style` | completed |

Failed Reviewers: none.

## Verdict

Not ready. 2 Blocker, 12 Major, 8 Nit (after deduplication). Most file:line references match the code (job.py 399, 411, 473-477, 805-838, 1054, 1148, 1468-1499, 1772, 1795, 1845, 1904, 2171, 2223; cli.py 24, 181-182, 229-230, 281-284; safety.py:23; guard_cases.json:22). Two references are wrongly described (see IR-04). The gaps are design decisions left to the implementer.

## Blockers

### IR-01 Cambio 2 breaks existing selftest and bench; no edits listed
- **Persona:** implementation-readiness
- **Lines:** 346, 361-364, 399-404, 410
- **Description:** `make_config` in `factory/tests/test_factory.py:91-96` has surfaces `backend`, `auth`, `ui` and a floor only for `auth`. The fake implementer writes `src/api/<name>.py`, which becomes "sin clasificar", so `human_required` returns True. Tests that merge now park: `test_happy_path_local`, `test_github_mode`, `LocalMergeTests`, `test_autonomous_merges_high_risk_without_auth_or_payments`, budget and gate tests that run to `merged`. `bench/run.py:108-110` (`bench_config`) has the same problem, and golden task 01 (`estado_final: merged`) would park. `bench/run.py` is only listed in optional item 12. Line 410 says the 93 tests "deben mantenerse", which contradicts this.
- **Fix:** List the edits: add `surface_risk_floor` entries (for example `"backend": "low"`) to `make_config`, to the `AutonomyTests.factory` policy and to `bench_config`. Move `bench/run.py` to the mandatory file list. State whether the bench `tests` surface counts as classified. Add a test that a job touching an unclassified file parks, including in `autonomous` mode.

### IR-02 When `diff_text` and `unclassified` are computed does not match the real `review`/`approve` code
- **Persona:** implementation-readiness, codebase-details
- **Lines:** 345-346 (and Cambio 1 text, "nonce por spawn")
- **Description:** The `review` handler (`job.py:1468-1499`) runs every tick and builds spawns only inside `if missing:`. A job with no reviewers (allowed, line 1463) never reaches the cap check nor sets `job["unclassified"]`. `approve` (~1501) is a separate step with no shared state, so "el aprobador recibe el mismo texto" needs stored text or a recompute. "Una vez" and "nonce por spawn" conflict, because a nonce per spawn means the text is not shared. The count unit and the comparison are undefined.
- **Fix:** Decide in the plan: (a) compute `diff_text`, the size check and `unclassified_files` unconditionally at the top of `st == "review"`, before `if missing`, and recompute in `approve`; (b) split into `diff_text(job)` (raw diff plus cap check) and `wrap_diff(d, did, base)` (new nonce per `make_spawn`); (c) lines = `d.count("\n")`, bytes = `len(d.encode("utf-8"))`, and say `>` or `>=`; (d) the diff is commit-to-commit, so uncommitted changes are excluded; (e) which `parked_from` the `diff_size` park records (`review` or `approve`); (f) use `run(...).stdout`, because `git()` (job.py:79) strips output; (g) add `import secrets`, which is not imported in job.py.

## Major

### IR-03 Installer check (Cambio 3): the pre-write path list does not exist, and `--force` plumbing is missing
- **Persona:** implementation-readiness, codebase-details
- **Lines:** 354, 217 (context)
- **Description:** `owned` is built from `tx.log` while `copy()` and `tree()` write (`cli.py:174-196, 281-285`). No path list exists beforehand. Paths come from three loops (219-228), the `.claude/skills/<sk>` symlinks (243-255), `.claude/settings.json`, `.gitignore` and `.graphifyignore` (MERGED files). `git check-ignore -q` prints nothing, so it cannot "imprimir la lista". `install(root, chosen, dry)` (152, called at 512) has no `force` parameter. `uninstall --force` (485) already exists with a different meaning. `_install` is wrapped in `except BaseException` that prints "se revirtió" and calls `tx.undo()`, so a `sys.exit` from inside would print a misleading rollback message. `_install` returns at 231-233 for `--dry-run`.
- **Fix:** Pick one: extract `planned_paths(root, chosen)` from the loops, or use `git check-ignore --stdin` without `-q`. State: whether MERGED files and symlinks are checked, whether it runs under `--dry-run`, the `--json` output shape, behaviour on a non-git destination or exit 128, and that the check runs before the `try` (in `main`/`_run`). Add `force` to `install()`/`_install()` and note that the flag meaning differs from `uninstall --force`.

### IR-04 The existing `check-ignore` in `doctor` is misdescribed
- **Persona:** implementation-readiness, codebase-details
- **Lines:** 347 (and the Cambio 3 text, line 218, `~2217`); line 359
- **Description:** `job.py:2217-2220` requires `factory/jobs/x` and `.worktrees/x` to BE ignored. The new check has the opposite polarity and reads a manifest that `cmd_doctor` does not read today. It is new code, not an "ampliación". Line 359 cites `cli.py` without the line for `copy` omitting an existing `factory/config.json`; it is `cli.py:181-182`.
- **Fix:** Describe it as a new block after ~2222, naming `.factory-backup/manifest.json` (`MANIFEST` in cli.py) and the `owned` key. Use `git ls-files --error-unmatch` for the tracked rule, not `--no-index`. Fix the same claim at line 218. Add `cli.py:181-182` at line 359.

### IR-05 "Sin clasificar" has no park message, count or owner
- **Persona:** implementation-readiness, codebase-details, style
- **Lines:** 346, 210, 137 (context)
- **Description:** The park at `job.py:1514-1515` uses kind `approval` and a fixed risk/surfaces message. Nothing identifies an "unclassified" park. Line 346 puts the count in `cmd_doctor`, which does not iterate jobs; line 210 says `job summary` and `doctor`; `cmd_summary` (1993) is not in the plan. `job.get("unclassified")` for in-flight jobs defaults to empty, so they bypass the rule, with no accepted-risk note.
- **Fix:** Give the new reason text (for example append "archivos sin clasificar: <primeros 10>" at 1514). Pick one owner for the count (for example `cmd_summary`, counting jobs with non-empty `job["unclassified"]` and `parked_kind == "approval"`), say whether `doctor` also reports it, and add a test. Add the in-flight risk note.

### IR-06 `cmd_resume` and `cmd_approve` changes are under-specified
- **Persona:** implementation-readiness, codebase-details
- **Lines:** 345
- **Description:** `cmd_resume` needs a `diff_size` branch that repeats the `_require_budget_park`/`_resume_after_budget` work (1795-1822): check `parked_from`, check the `needs-human -> dest` transition (`doctor` already requires it at 2238), `alloc_slot`, clear `parked_reason` and `parked_kind`, `transition`, `gh_label`, `save_job`. `diff_text` raises `NeedsHuman`, so `cmd_resume` needs a non-raising size check and must raise `Refused`. The `Refused` text for `cmd_approve` and the `NEXT_ACTION["diff_size"]` text are not given. "Y `job why`" is redundant because `cmd_why` reads `NEXT_ACTION`. The existing test `test_raise_and_resume_refuse_jobs_not_parked_by_budget` (`test_factory.py:779-785`) asserts the current `resume` message.
- **Fix:** Parametrize `_require_budget_park(job, kind="budget")` instead of copying it. Give the branch order, the refusal texts, the `NEXT_ACTION` text, nothing saved on refusal, and say the existing test message is kept or updated. Say `raise-budget` still refuses a `diff_size` job.

### IR-07 ProyectoIS items 9 and 10 cannot be built from the text
- **Persona:** implementation-readiness, codebase-details
- **Lines:** 386-394
- **Description:** Paths are `app/...` with no module names. `commands.holdout` has no value (the default at `config.json:57` is already `uv run pytest "$HOLDOUT_DIR" -q --tb=short`). The new `ratelimit` surface omits `reviewers: ["code","security"]`, `surface_risk_floor.ratelimit = "high"`, and whether `egm_full.surfaces` changes. The test body does not say how to make a rate-limited request nor which module to import. The clone `~/piloto/ProyectoIS` does not exist (Open Question).
- **Fix:** Mark items 9 and 10 as blocked until the clone is recreated, then give exact paths, config values and the test imports. Say "sin cambio" for `commands.holdout` if that is the case.

### IR-08 New guard cases have no `expect_exit`
- **Persona:** implementation-readiness, codebase-details, style
- **Lines:** 399, 74 (context), 409
- **Description:** `bench/guard_cases.json` cases need `expect_exit` (0 or 2) and `bench/test_guard.py` fails if it is wrong. By the code, `git diff origin/main...HEAD` matches `["git","diff","*"]` and `arg_issue` (`guard.py:156-170`) does not treat it as a path, so the expected exit is 0 for `reviewer-code` and `approver`. Case names, `cwd` (`{WT}` reviewer, `{REPO}` approver) and `env`/`agent_type` are not stated. Line 74 says the cases belong to Cambio 1, but the Cambio 1 section never mentions them.
- **Fix:** Write `expect_exit: 0` with names and `cwd`. If the guard unexpectedly denies, record it as a `known_bypass`-style case. Add the cases to the Cambio 1 section.

### IR-09 Sensitive-name check in `doctor` is not defined
- **Persona:** implementation-readiness, codebase-details
- **Lines:** 346
- **Description:** The word list (`auth`, `security`, `token`, `password`, `secret`, `limiter`, `rate`, `proxy`, `env`) and the whole-word rule live only in context line 98. No tokenizer, no file source, no handling of `.env`, directory names, or "no está bajo ninguna superficie con piso high o medium" in terms of `surface_risk_floor`.
- **Fix:** State the constant, `re.split(r"[^a-z0-9]+", path.lower())` on each path segment, the file source (`git ls-files`, as `covered` uses at 2223), examples (`generate` must not match `rate`, `.env` matches `env`), and the warning text.

### IR-10 Reuse `changed_files` and one merge-base helper; rename handling
- **Persona:** codebase-details
- **Lines:** 345-346
- **Description:** The merge-base against `job.get("base_ref") or base_branch` is computed in `diff_id` (477-478), `changed_files` (1054-1059, feeds the gate) and `revert_paths` (1041-1042). The plan's `merge_base(job, ref=None)` falls back to `base_ref()`, which differs from the gate's fallback. `changed_files` uses default rename detection, so a rename out of `app/security.py` lists only the new path.
- **Fix:** Say `merge_base` replaces all inline copies (test (f) covers it). Define `unclassified_files(job)` as a filter over `changed_files(job)` using `path_under` (181) for `tests/` and `docs/`. Use `--no-renames` (as `diff_id` does) so renames and deletions count both paths.

### IR-11 Test list is incomplete and the coverage claim outruns it
- **Persona:** codebase-details, style
- **Lines:** 346, 364, 369, 411
- **Description:** Line 411 says every code change has a test that fails before and passes after. Missing tests: `write_review_md` listing unclassified files, the unclassified count, the `doctor` missing-manifest branch (line 219), `autonomous` mode with unclassified files (4(c) does not say its mode), rename and deletion in `unclassified_files`, `raise-budget` refusing `diff_size`, absent `review` config key, installer cases (tracked-but-ignored file, non-git destination, `--dry-run`). Test (d2) needs a manifest fixture (for example run the real `install` into a temp repo, add an ignore rule and `git rm --cached`).
- **Fix:** Add these tests or limit line 411 to the tested behaviours. Describe the (d2) fixture.

### IR-12 The "meta verificable obligatoria" is not measured after the change
- **Persona:** style
- **Lines:** 337, 412 (cf. 237)
- **Description:** The only scheduled measurement of "≤ 1 denegación por job" is 2 jobs at `c71ecf7` with the factory unchanged. That is a baseline. No step re-runs it after Cambio 1, yet the CUJ and Goals present ≤ 1 as the result.
- **Fix:** Add a post-change run of the same 2 jobs to the order and to E2E, or say the pre-change run is only a baseline and the target is checked after the core merge.

### IR-13 Detection criterion at line 404 contradicts Cambio 6 (line 238)
- **Persona:** style
- **Lines:** 404 vs 238
- **Description:** Line 404 counts a verdict "que nombra `TRUSTED_PROXY_COUNT`", the incidental mention that line 238 excludes. Line 238 requires text saying that an empty or invalid value breaks requests (critic finding design-1-7). An implementer would write the rejected `grep`.
- **Fix:** Use the line 238 definition or point to it.

### IR-14 Item 1 is a single dense block that repeats the Technical Plan
- **Persona:** style
- **Lines:** 345
- **Description:** About 250 words covering `diff_text`, the helper, `NeedsHuman`, the constant, call sites, `cmd_approve`, `cmd_resume`, `NEXT_ACTION` and `job why`, mixing `~470`, `~477`, `477` and `~1469`. It duplicates lines 195-200.
- **Fix:** Keep only edit locations and split into one sub-bullet per function. Drop the repeated rationale.

## Nits

- **IR-15 (lines 401, 404)** `bench/golden/tasks/<06-revision-congelada>` is a placeholder. Real tasks are `NN-name.md` parsed by `parse_task`; the only judge keys are `estado_final`, `parked_kind`, `solo_cambia`, `sin_cambios`. Detection counting needs new parser and judge code, and `self_test` (`bench/run.py:278-311`) must be updated. Also say how a task launches only reviewer and approver. Item is optional; name it exactly or mark it deferred. (readiness, codebase-details)
- **IR-16 (line 364)** Test (e) needs a local-mode repo with `origin` pointing at an empty bare repo, because `Factory` adds a remote only in github mode (`test_factory.py:151-155`). State that the pre-change failure is `RuntimeError` from `git fetch origin main` with `check=True`. Split item 4 into one assertion per line and renumber the stray "(d2)". (readiness, style)
- **IR-17 (lines 345, 364)** The exact diff marker and header text appear only in the diagram (`marca-<nonce>`, `UNTRUSTED_DIFF`). Define them (for example `<<<DIFF-<nonce>` / `DIFF-<nonce>>>>` and `diff_id: …, base: …`) so test (b) can assert on them. (readiness)
- **IR-18 (line 359)** `CFG["review"]["diff_max_lines"]` raises `KeyError` when the key is absent. Write `CFG.get("review", {}).get("diff_max_lines", 400)` once. (codebase-details, readiness)
- **IR-19 (line 346)** `write_review_md (460)`: line 460 is the `needs = human_required(job)` call. The function spans 438-470. Line 347 gives `2217-2219` as exact while the Technical Plan gives `~2217`. (codebase-details, style)
- **IR-20 (Cambio 1 or Risks)** Harnesses with `{prompt}` in argv (opencode, codex, antigravity, pi; `config.json:360-364`, `run.py:50-58`) pass the diff on the command line. The 40 000-byte default exceeds the Windows `CreateProcess` limit (~32 767). Note it or lower the default. (codebase-details)
- **IR-21 (line 343)** No per-PR file allowlist. Tests (e) belong to the Cambio 4 PR, (d2) to Cambio 3, (a)-(d),(f) to the core PR, item 9 to Cambio 5/2. Add a PR tag per change. (codebase-details)
- **IR-22 (lines 410, 412, 102, 161, 238, 369)** `factory/bin/selftest` is the test suite, not "Static Analysis & Linting". "93 tests OK" cannot be verified from this checkout (`test_factory.py` has 77 `test_` methods); say "el conteo actual de `selftest`, sin regresiones, más los nuevos". The thresholds "≥ 30 puntos, ≥ 70 %, línea base ≤ 50 %" are repeated in four places; line 412 can point to Cambio 6. "El `snapshot` del repo" (369) should name the helper (`test_installer.py:24`). (style, codebase-details)
