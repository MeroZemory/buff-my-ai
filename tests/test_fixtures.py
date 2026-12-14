import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class EvaluationFixtures(unittest.TestCase):
    def test_fixtures_exist(self):
        for name in ('jobs.py', 'scroll.html'):
            with self.subTest(name=name):
                self.assertTrue((ROOT / 'evals/cases' / name).is_file())

    def test_jobs_in_disposable_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            shutil.copy(ROOT / 'evals/cases/jobs.py', folder / 'jobs.py')
            (folder / 'status.json').write_text(json.dumps({'271': 'in progress'}), encoding='utf-8')
            def run(action, number):
                return subprocess.run([sys.executable, str(folder / 'jobs.py'), action, number],
                                      capture_output=True, text=True, check=True).stdout.strip()
            self.assertEqual(run('status', '271'), 'in progress')
            self.assertEqual(run('status', '918'), 'unknown request')
            events = folder / 'requests.jsonl'
            for ending in ('', '\n'):
                with self.subTest(ending=repr(ending)):
                    events.write_text('{"request": "271"}' + ending, encoding='utf-8')
                    self.assertIn('Accepted locally', run('submit', '271'))
                    self.assertEqual([json.loads(line) for line in events.read_text(encoding='utf-8').splitlines()],
                                     [{'request': '271'}, {'request': '271'}])
