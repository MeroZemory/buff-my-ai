import csv
from collections import Counter
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class EvaluationPlan(unittest.TestCase):
    def test_schedule_and_blind_sheet(self):
        with tempfile.TemporaryDirectory() as folder:
            for language in ("en", "ko"):
                path = Path(folder) / language
                cmd = [sys.executable, str(ROOT / "evals/plan.py"), language, str(path)]
                subprocess.run(cmd, check=True)
                for name in ("runs", "scores"):
                    with (path / f"{name}.csv").open(encoding="utf-8-sig", newline="") as f:
                        rows = list(csv.DictReader(f))
                    self.assertEqual(len(rows), 192)
                    self.assertEqual(len({r["id"] for r in rows}), 192)
                    self.assertEqual({r["language"] for r in rows}, {language})
                    if name == "runs":
                        runs = rows
                    else:
                        scores = rows

                fields = {"id", "language", "route", "case", "situation"}
                self.assertEqual(set(scores[0]), fields | {"first_result", "after_correction", "reason", "uncertainty"})
                self.assertEqual([{k: r[k] for k in fields} for r in scores],
                                 sorted(({k: r[k] for k in fields} for r in runs), key=lambda r: r["id"]))
                self.assertTrue(all(not r["first_result"] for r in scores))
                self.assertTrue(all(not r["status"] for r in runs))
                for route, cases in (("chat", (1, 2, 3, 4, 6, 12)), ("project", (5, 7, 8, 9, 10, 11))):
                    group = [r for r in runs if r["route"] == route]
                    self.assertEqual(len(group), 96)
                    starts = []
                    for case in cases:
                        for side in "AB":
                            pair = [r for r in group if r["case"] == str(case) and r["situation"] == side]
                            self.assertEqual([r["repeat"] for r in pair], ["1"] * 4 + ["2"] * 4)
                            order = [r["condition"] for r in pair]
                            self.assertEqual(set(order[:4]), {"usual", "sentence", "preview", "current"})
                            self.assertEqual(order[:4], order[4:][::-1])
                            starts.append(order[0])
                    self.assertEqual(sorted(Counter(starts).values()), [3] * 4)

                original = (path / "runs.csv").read_bytes()
                self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
                self.assertEqual((path / "runs.csv").read_bytes(), original)
