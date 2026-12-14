import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("batch", ROOT / "bundle/checks/batch.py")
batch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(batch)


def load(path):
    return json.loads(path.read_bytes())


def save(path, obj):
    path.write_bytes(json.dumps(obj).encode())


class Batch(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "sources"
        self.root.mkdir()
        self.work = self.base / "run"
        self.out = self.base / "pack.json"
        self.listing = self.base / "list.json"
        self.rows = [{"id": k, "path": k + ".txt"} for k in "ABC"]
        self.rows[2]["depends"] = ["B"]
        save(self.listing, self.rows)
        for row in self.rows:
            (self.root / row["path"]).write_bytes(
                ("\ufeff" + row["id"] + " example\r\n \t\r\ncafé\nline 2\n").encode())

    def call(self, cmd, code=0, **options):
        args = {"root": self.root, "list": self.listing, "work": self.work}
        if cmd == "pack":
            args["out"] = self.out
        args.update(options)
        argv = [cmd]
        for flag, path in args.items():
            argv.extend(["--" + flag, str(path)])
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            actual = batch.main(argv)
        self.assertEqual(actual, code, (stdout.getvalue(), stderr.getvalue()))
        if code:
            self.assertFalse(stdout.getvalue())
            return "\n".join(json.loads(stderr.getvalue())["errors"])
        self.assertFalse(stderr.getvalue())
        return json.loads(stdout.getvalue())

    def ready(self):
        self.call("start")
        self.call("record")

    def results(self):
        return sorted((self.work / "results").iterdir())

    def test_roundtrip(self):
        self.ready()
        status = self.call("pack")
        pack = load(self.out)
        self.assertEqual(status["run"], pack["run"])
        self.assertEqual(status["count"], 3)
        self.assertEqual([r["id"] for r in pack["items"]], list("ABC"))
        self.assertEqual(len({r["request"] for r in pack["items"]}), 3)
        for item, file in zip(pack["items"], self.results()):
            data = (self.root / item["path"]).read_bytes()
            self.assertEqual(data, item["text"].encode())
            self.assertEqual(item["sha256"], hashlib.sha256(data).hexdigest())
            self.assertEqual(item["result_sha256"], hashlib.sha256(file.read_bytes()).hexdigest())
            self.assertEqual(item["paragraphs"][1], {"number": 2, "text": "café\nline 2"})
        self.assertEqual(pack["items"][2]["depends"], {"B": pack["items"][1]["sha256"]})

    def test_stage_evidence_cannot_be_swapped(self):
        self.call("start")
        receipt = self.work / "receipts.json"
        registered = self.work / "registered.json"
        registered.write_bytes(receipt.read_bytes())
        self.assertIn("registered", self.call("pack", 1))
        self.assertFalse(self.out.exists())
        registered.unlink()
        self.call("record")
        self.assertEqual(load(registered)["receipts_sha256"], hashlib.sha256(receipt.read_bytes()).hexdigest())
        receipt.write_bytes(registered.read_bytes())
        self.assertIn("receipts", self.call("pack", 1))
        self.assertFalse(self.out.exists())

    def test_invalid_lists(self):
        for rows in ([], {}, [None], self.rows * 2, [dict(self.rows[0], command="run")],
                     [dict(self.rows[0], depends=["X"])],
                     self.rows + [{"id": "Z", "path": "B.txt"}],
                     [dict(self.rows[0], depends=["B", "B"]), self.rows[1]]):
            with self.subTest(rows=rows):
                save(self.listing, rows)
                self.call("start", 1)
                self.assertFalse(self.work.exists())
        self.listing.write_bytes(b'[{"id":"A","id":"B","path":"B.txt"}]')
        self.assertIn("duplicate JSON key", self.call("start", 1))

    def test_missing_and_invalid_text(self):
        (self.root / "A.txt").unlink()
        (self.root / "B.txt").write_bytes(b"\xff")
        errors = self.call("start", 1)
        for key in "ABC":
            self.assertIn(key + ":", errors)
        self.assertFalse(self.work.exists())

    def test_invalid_paths(self):
        for name in ("../list.json", str(self.listing), "C:/tmp", "C:input", "A.txt:stream",
                     "CON", "A.txt.", "folder\\file", "/tmp", "a//b", "./A.txt"):
            with self.subTest(name=name):
                save(self.listing, [{"id": "A", "path": name}])
                self.call("start", 1)
        save(self.listing, self.rows)
        self.call("start", 1, work=self.root / "run")
        self.ready()
        self.call("pack", 1, out=self.root / "pack")
        self.call("pack", 1, out=self.work / "pack")

    def test_directory_link_out_of_scope(self):
        link = self.root / "via"
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "data").write_bytes(b"text")
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(str(outside), str(link))
            self.addCleanup(link.rmdir)
        else:
            link.symlink_to(outside, target_is_directory=True)
        save(self.listing, [{"id": "A", "path": "via/data"}])
        self.assertIn("link", self.call("start", 1))
        save(self.listing, self.rows)
        self.ready()
        self.call("pack", 1, out=link / "pack")
        self.assertFalse((outside / "pack").exists())

    def test_hard_link(self):
        os.link(self.root / "B.txt", self.base / "alias")
        self.assertIn("single-link", self.call("start", 1))

    def test_inventory_replaced_after_start(self):
        self.call("start")
        save(self.listing, self.rows[:2])
        self.assertIn("inventory", self.call("record", 1))
        self.assertFalse((self.work / "registered.json").exists())

    def test_stale_duplicate_missing_together(self):
        self.ready()
        _, second, third = self.results()
        third.write_bytes(second.read_bytes())
        (self.root / "B.txt").write_bytes(b"revised")
        errors = self.call("pack", 1)
        for phrase in ("duplicate B", "B stale", "missing C", "C stale or changed (depends)"):
            self.assertIn(phrase, errors)
        self.assertFalse(self.out.exists())

    def test_relabeling_does_not_validate_old_text(self):
        self.call("start")
        result = self.results()[0]
        save(result, dict(load(result), text="stale"))
        receipt = self.work / "receipts.json"
        rows = load(receipt)
        rows[0]["result_sha256"] = hashlib.sha256(result.read_bytes()).hexdigest()
        receipt.write_bytes(batch.encode(rows))
        self.assertIn("changed or misplaced result", self.call("record", 1))
        self.assertFalse((self.work / "registered.json").exists())

    def test_mixed_runs_and_unexpected_result(self):
        self.ready()
        other = self.base / "other"
        self.call("start", work=other)
        foreign = sorted((other / "results").iterdir())[0]
        self.results()[0].write_bytes(foreign.read_bytes())
        (self.work / "results" / "unknown.json").write_bytes(b"{}")
        errors = self.call("pack", 1)
        self.assertIn("unexpected result", errors)
        self.assertIn("changed or misplaced result", errors)
        self.assertFalse(self.out.exists())

    def test_missing_or_broken_records(self):
        self.call("start")
        self.call("pack", 1)
        self.call("record")
        for path in [self.work / f"{name}.json" for name in ("requests", "receipts", "registered")] + self.results():
            original = path.read_bytes()
            path.unlink()
            self.call("pack", 1)
            path.write_bytes(b"[")
            self.call("pack", 1)
            path.write_bytes(original)
            self.assertFalse(self.out.exists())

    def test_modified_processor(self):
        self.ready()
        path = self.work / "requests.json"
        plan = load(path)
        plan["requests"][0]["processor"] = "unknown"
        save(path, plan)
        self.assertIn("processor", self.call("pack", 1))
        self.assertFalse(self.out.exists())

    def test_no_overwrite(self):
        self.ready()
        self.call("start", 1)
        self.call("record", 1)
        self.out.write_bytes(b"keep")
        self.call("pack", 1)
        self.assertEqual(self.out.read_bytes(), b"keep")
        self.call("pack", out=self.base / "new.json")

    def test_output_failure(self):
        self.ready()
        with patch.object(batch.tempfile, "NamedTemporaryFile", side_effect=PermissionError("denied")):
            self.assertIn("denied", self.call("pack", 2))
        self.assertFalse(self.out.exists())
        self.call("pack")

    def test_concurrent_destination(self):
        self.ready()
        publish = batch.publish

        def race(path, data):
            path.write_bytes(b"other writer")
            publish(path, data)

        with patch.object(batch, "publish", race):
            self.call("pack", 1)
        self.assertEqual(self.out.read_bytes(), b"other writer")


if __name__ == "__main__":
    unittest.main()
