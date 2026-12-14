import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from check_orders import Status, compare


class CompareOrders(unittest.TestCase):
    def check_csv(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'orders.csv'
            path.write_text(content, encoding='utf-8')
            return compare(path)[0]

    def test_original_defect_and_fixed(self):
        self.assertEqual(self.check_csv('key,number,amount\nr1,42,1500\nr2,1203,2700\n'), Status.MISMATCH)
        self.assertEqual(self.check_csv('key,number,amount\nr1,0042,1500\nr2,1203,2700\n'), Status.MATCH)

    def test_reordered_is_valid(self):
        self.assertEqual(self.check_csv('key,number,amount\nr2,1203,2700\nr1,0042,1500\n'), Status.MATCH)

    def test_counterexamples(self):
        for data in (
            'r1,0042,1500\nr1,0042,1500\nr2,1203,2700',
            'r1,0042,1500',
            'r1,0042,1500\nr2,1203,2700\nr3,9,10',
            'r1,0042,1501\nr2,1203,2700',
        ):
            with self.subTest(data=data):
                self.assertEqual(self.check_csv('key,number,amount\n' + data + '\n'), Status.MISMATCH)

    def test_cannot_verify(self):
        for data in ('number,amount\n0042,1500\n',
                     'key,number,amount\nr1,"0042,1500\n',
                     'key,number,amount\nr1,0042,1500\nextra\n'):
            with self.subTest(data=data):
                self.assertEqual(self.check_csv(data), Status.UNVERIFIABLE)
        self.assertEqual(compare('nonexistent-orders.csv')[0], Status.UNVERIFIABLE)

    def test_command_exit_codes(self):
        checker = Path(__file__).with_name('check_orders.py')
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            for name, content, expected in (
                ('valid.csv', 'key,number,amount\nr1,0042,1500\nr2,1203,2700\n', 0),
                ('wrong.csv', 'key,number,amount\nr1,42,1500\nr2,1203,2700\n', 1),
                ('columns.csv', 'number,amount\n0042,1500\n', 2),
                ('syntax.csv', 'key,number,amount\nr1,"0042,1500\n', 2),
                ('row.csv', 'key,number,amount\nr1,0042\n', 2),
            ):
                path = base / name
                path.write_text(content, encoding='utf-8')
                with self.subTest(name=name):
                    self.assertEqual(subprocess.run([sys.executable, str(checker), str(path)], capture_output=True).returncode, expected)
            for path in (base / 'missing.csv', base):
                with self.subTest(path=path):
                    self.assertEqual(subprocess.run([sys.executable, str(checker), str(path)], capture_output=True).returncode, 2)
            self.assertEqual(subprocess.run([sys.executable, str(checker)], capture_output=True).returncode, 2)


if __name__ == '__main__':
    unittest.main()
