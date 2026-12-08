#!/usr/bin/env python3
"""Pruebas de bench/denials.py, sin LLM y sin costo.  python bench/test_denials.py   (desde la raíz del repo)"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import denials  # noqa: E402


def entry(agent, role, rule="regla"):
    return json.dumps({"at": "2026-12-08T00:00:00+00:00", "job": "j", "agent": agent, "role": role, "tool": "Bash", "rule": rule, "input": "x"})


class DenialsTests(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def job(self, name, lines=None):
        d = self.root / name
        d.mkdir(parents=True)
        (d / "job.json").write_text("{}")
        if lines is not None:
            (d / "guard.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
        return d

    def test_counts_reviewers_and_approver_per_job_and_ignores_other_roles(self):
        self.job("t1/001-a", [entry("reviewer-code", "reviewer", "git -C no"), entry("reviewer-code", "reviewer", "git -C no"),
                              entry("approver", "approver", "git diff no"), entry("backend-implementer", "implementer")])
        rows = denials.collect([self.root])
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual((r["reviewer"], r["approver"], r["target"], r["other"]), (2, 1, 3, 1))
        self.assertEqual(r["by"][("reviewer-code", "git -C no")], 2)

    def test_a_job_without_guard_log_counts_as_zero(self):
        self.job("t1/001-a")
        self.job("t2/002-b", [entry("approver", "approver")])
        rows = {r["job"]: r for r in denials.collect([self.root])}
        self.assertEqual(rows["t1/001-a"]["target"], 0)
        self.assertEqual(rows["t2/002-b"]["target"], 1)

    def test_malformed_lines_are_skipped_and_reported(self):
        self.job("t1/001-a", [entry("approver", "approver"), "esto no es json", ""])
        r = denials.collect([self.root])[0]
        self.assertEqual((r["target"], r["bad_lines"]), (1, 1))

    def test_summary_flags_jobs_over_the_goal_of_one_denial_in_total(self):
        self.job("t1/001-a", [entry("reviewer-code", "reviewer"), entry("approver", "approver")])  # 2 > 1
        self.job("t2/002-b", [entry("approver", "approver")])                                      # 1: cumple
        self.job("t3/003-c")                                                                        # 0
        s = denials.summarize(denials.collect([self.root]))
        self.assertEqual((s["jobs"], s["target_total"], s["jobs_over_goal"]), (3, 3, 1))
        text = denials.render(denials.collect([self.root]))
        self.assertIn("t1/001-a", text)
        self.assertIn("1 de 3", text)

    def test_default_path_is_the_latest_run(self):
        res = self.root / "results"
        for stamp in ("run-20260101T000000", "run-20261208T120000"):
            (res / stamp / "t1" / "001-a").mkdir(parents=True)
            (res / stamp / "t1" / "001-a" / "job.json").write_text("{}")
        self.assertEqual(denials.latest_run(res).name, "run-20261208T120000")
        self.assertIsNone(denials.latest_run(self.root / "no-existe"))

    def test_a_guard_log_file_can_be_given_directly(self):
        d = self.job("t1/001-a", [entry("approver", "approver")])
        rows = denials.collect([d / "guard.log"])
        self.assertEqual(rows[0]["target"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
