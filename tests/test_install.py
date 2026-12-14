"""Offline installer tests with a synthetic release and an isolated private directory."""

import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("manage", ROOT / "install/manage.py")
manage = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(manage)


def snapshot(root):
    return {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()}


class Installer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name).resolve()
        self.project = root / "작업 폴더"
        self.project.mkdir()
        self.state = root / "private"
        self.source = root / "source"
        self.rules = self.project / "AGENTS.md"
        self.folder = self.project / ".buff-my-ai/codex"
        self.script = self.folder / "checks/batch.py"
        (self.source / "install").mkdir(parents=True)
        for name in manage.FILES:
            path = self.source / "bundle" / name
            path.parent.mkdir(exist_ok=True, parents=True)
            data = b"{{VERIFY}}\n{{BUNDLE}}" if name == "ENTRY.md" else b"one"
            path.write_bytes(data)
        source = patch.object(manage, "SOURCE", self.source)
        source.start()
        self.addCleanup(source.stop)
        self.call("manifest", "--version", "v1")

    def call(self, action, *extra, target="codex", code=0, apply=True):
        args = [action]
        if action not in ("manifest", "validate"):
            args.extend(["--project", str(self.project), "--state-dir", str(self.state),
                         "--target", target])
            if action not in ("status", "check") and apply:
                args.append("--apply")
            if action in ("install", "update") and "--commit" not in extra:
                args.append("--local")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                result = manage.main([*args, *extra])
            except SystemExit as e:
                result = e.code
        self.assertEqual(result, code, err.getvalue() + out.getvalue())
        return json.loads(out.getvalue()) if not code else err.getvalue()

    def test_preview_and_unsupported_scope_leave_no_trace(self):
        self.assertFalse(self.call("status")["installed"])
        self.assertEqual(len(self.call("install", apply=False)["changes"]), 10)
        self.call("install", "--scope", "global", code=2)
        self.call("install", "--commit", "abc", code=1)
        self.call("update", code=1)
        self.assertFalse(self.state.exists())
        self.assertFalse(list(self.project.iterdir()))

    def test_roundtrip_and_unmanaged_changes(self):
        original = b"\xef\xbb\xbfOne\r\nTwo"
        self.rules.write_bytes(original)
        record = Path(self.call("install")["record"])
        self.assertTrue(self.rules.read_bytes().startswith(original))
        self.assertIn(b".buff-my-ai/codex", self.rules.read_bytes())
        self.assertNotIn(b"{{", self.rules.read_bytes())
        self.assertNotIn(str(self.state).encode(), self.rules.read_bytes())
        self.assertEqual(len(json.loads(record.read_bytes())["files"]), 7)
        self.assertTrue(self.call("check")["installed"])
        before = self.rules.stat().st_mtime_ns
        self.assertEqual(self.call("install")["changes"], [])
        self.assertEqual(self.rules.stat().st_mtime_ns, before)
        self.rules.write_bytes(b"start\n" + self.rules.read_bytes() + b"end")
        extra = self.folder / "checks/custom.txt"
        extra.write_bytes(b"mine")
        self.call("remove", apply=False)
        self.assertTrue(self.script.exists())
        self.assertFalse(self.call("remove")["installed"])
        self.assertEqual(self.rules.read_bytes(), b"start\n" + original + b"\r\nend")
        self.assertFalse(record.exists())
        self.assertEqual(extra.read_bytes(), b"mine")
        status = self.call("status")
        self.assertFalse(status["installed"])
        self.assertEqual(status["unowned_folder"], str(self.folder))
        self.call("check", code=1)
        self.call("install", code=1)
        self.assertEqual(extra.read_bytes(), b"mine")

    def test_remove_separates_new_rules_only_when_needed(self):
        for suffix, expected in [(b"", b"first"), (b"next", b"first\nnext"),
                                 (b"\nnext", b"first\nnext")]:
            self.rules.write_bytes(b"first")
            self.call("install")
            self.rules.write_bytes(self.rules.read_bytes() + suffix)
            self.call("remove")
            self.assertEqual(self.rules.read_bytes(), expected)

    def test_explicit_update_refreshes_marker_with_unchanged_entry(self):
        original = b"one\r\ntwo"
        self.rules.write_bytes(original)
        render = manage.Project.marker

        def older_marker(project, entry, instructions, version, commit):
            return render(project, entry, instructions, version, commit).replace(b"Never display", b"Old wording")

        with patch.object(manage.Project, "marker", older_marker):
            self.call("install")
        self.assertIn(b"Old wording", self.rules.read_bytes())
        self.assertEqual(self.call("install")["changes"], [])
        self.assertIn(str(self.rules), self.call("update")["changes"])
        self.assertIn(b"Never display", self.rules.read_bytes())
        self.assertIn(b"`commit` = local,", self.rules.read_bytes())
        self.assertIn(b"`project` = real root", self.rules.read_bytes())
        self.assertIn(b"`target` = codex,", self.rules.read_bytes())
        self.assertTrue(self.rules.read_bytes().startswith(original + b"\r\n<!--"))
        self.assertEqual(self.call("update")["changes"], [])
        self.call("manifest", "--version", "v2")
        self.call("update", "--commit", "a" * 40)
        self.assertIn(b"`version` = v2,", self.rules.read_bytes())
        self.assertIn(b"`commit` = " + b"a" * 40 + b",", self.rules.read_bytes())
        self.call("check")
        self.call("remove")
        self.assertEqual(self.rules.read_bytes(), original)

    @unittest.skipUnless(os.name == "nt", "NTFS alternate data streams")
    def test_named_stream_blocks_replacement_and_deletion(self):
        self.rules.write_bytes(b"original")
        note = Path(str(self.rules) + ":personal-note")
        note.write_bytes(b"private")
        self.assertIn("Named stream", self.call("install", code=1))
        self.assertFalse(self.state.exists())
        self.assertEqual(self.rules.read_bytes(), b"original")
        self.assertEqual(note.read_bytes(), b"private")
        note.unlink()
        self.call("install")
        stream = Path(str(self.script) + ":personal-note")
        stream.write_bytes(b"keep")
        before = snapshot(self.project)
        self.assertIn("Named stream", self.call("remove", code=1))
        self.assertEqual(snapshot(self.project), before)
        self.assertEqual(stream.read_bytes(), b"keep")
        self.call("check")

    def test_private_reader_never_displays_the_record(self):
        self.rules.write_bytes(b"private original")
        record = Path(self.call("install")["record"])
        reader = record.with_suffix(".reader.py")
        def run(*args, cwd=None):
            p = subprocess.run([sys.executable, "-I", "-B", str(reader), *args],
                               cwd=cwd or self.project, capture_output=True)
            self.assertNotIn(b"private original", p.stdout + p.stderr)
            self.assertNotIn(str(self.state).encode(), p.stdout + p.stderr)
            if p.returncode:
                self.assertEqual(p.stdout, b"")
            return p.returncode, p.stdout
        self.assertEqual(run("choose", "write"), (0, b"one\none"))
        self.assertEqual(run("format", "verify", "resume"), (0, b"one\none\none"))
        self.assertEqual(run("choose", cwd=self.source)[0], 1)
        self.assertEqual(run("../AGENTS.md")[0], 1)
        pending = record.with_suffix(".pending.json")
        pending.write_bytes(b"{}")
        self.assertEqual(run("choose")[0], 1)
        pending.unlink()
        self.script.write_bytes(b"changed")
        self.assertEqual(run("resume")[0], 1)
        self.script.write_bytes(b"one")
        self.call("remove")
        self.assertFalse(reader.exists())

    def test_targets_independent_in_both_orders(self):
        for first, second in (("codex", "claude"), ("claude", "codex")):
            self.call("install", target=first)
            self.call("install", target=second)
            other = self.project / ".buff-my-ai" / second
            other_rules = self.project / manage.TARGETS[second]
            before = snapshot(other), other_rules.read_bytes()
            new = first.encode()
            (self.source / "bundle/checks/batch.py").write_bytes(new)
            self.call("manifest", "--version", first)
            self.call("install", target=first, code=1)
            self.call("update", "--commit", "a" * 40, target=first)
            self.assertEqual(self.call("check", target=first)["commit"], "a" * 40)
            self.assertEqual((self.project / ".buff-my-ai" / first / "checks/batch.py").read_bytes(), new)
            self.call("remove", target=first)
            self.assertEqual((snapshot(other), other_rules.read_bytes()), before)
            self.call("remove", target=second)
            self.assertEqual(snapshot(self.project), {})

    def test_bad_source_and_unowned_path(self):
        candidate = self.source / "bundle/checks/batch.py"
        candidate.write_bytes(b"two")
        self.call("validate", code=1)
        self.call("install", code=1)
        self.assertFalse(self.state.exists())
        candidate.write_bytes(b"one")
        self.folder.mkdir(parents=True)
        self.call("install", code=1)
        self.assertEqual(snapshot(self.project), {})

    def test_managed_edits_block_mutations(self):
        self.call("install")
        for file in (self.rules, self.script):
            original = file.read_bytes()
            file.write_bytes(original.replace(b"{{", b"").replace(b"one", b"edited").replace(
                b".buff-my-ai/codex", b".other"))
            before = snapshot(self.project)
            for action in ("check", "install", "update", "remove"):
                self.call(action, code=1)
                self.assertEqual(snapshot(self.project), before)
            file.write_bytes(original)
        self.call("check")

    def test_hardlinked_rules_and_read_only_file(self):
        self.rules.write_bytes(b"mine")
        os.link(self.rules, self.project / "CLAUDE.md")
        self.call("install", code=1)
        (self.project / "CLAUDE.md").unlink()
        self.rules.chmod(stat.S_IREAD)
        try:
            self.call("install", code=1)
        finally:
            self.rules.chmod(stat.S_IREAD | stat.S_IWRITE)
        self.assertFalse(self.state.exists())

    def test_state_must_be_external(self):
        self.state = self.project / "state"
        self.call("install", code=1)
        self.assertFalse(self.state.exists())

    def test_linked_parent(self):
        link = self.project / ".buff-my-ai"
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(str(self.source), str(link))
        else:
            link.symlink_to(self.source, target_is_directory=True)
        self.call("install", code=1)
        self.assertFalse((self.source / "codex").exists())

    def test_host_private_state_and_explicit_override(self):
        with patch.dict(os.environ, BUFF_MY_AI_STATE=str(self.project / "bad")):
            self.call("install")
        self.assertIn(b"BUFF_MY_AI_STATE", self.rules.read_bytes())
        record = next(self.state.glob("*.json"))
        self.assertIn((record.stem + ".pending.json").encode(), self.rules.read_bytes())
        self.assertIn(b"Never display", self.rules.read_bytes())
        with patch.dict(os.environ, BUFF_MY_AI_STATE=str(self.state)):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(manage.main(["check", "--target", "codex",
                                              "--project", str(self.project)]), 0)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(manage.main(["remove", "--target", "codex", "--apply",
                                              "--project", str(self.project)]), 1)
            self.assertTrue(self.rules.exists())

    def interrupt(self, exception):
        real = manage.replace

        def injected(path, before, after):
            if path == self.rules and after:
                raise exception
            real(path, before, after)

        with patch.object(manage, "replace", injected):
            self.call("install", code=1)

    def test_midway_error_and_interrupted_install(self):
        self.interrupt(OSError("write failed"))
        self.assertFalse(self.folder.exists())
        self.assertFalse(self.call("status")["installed"])
        with self.assertRaises(KeyboardInterrupt):
            self.interrupt(KeyboardInterrupt())
        self.assertTrue(self.script.exists())
        self.call("check", code=1)
        self.call("recover", apply=False)
        self.assertTrue(self.script.exists())
        self.call("recover")
        self.assertFalse(self.folder.exists())
        self.assertFalse(self.call("status")["installed"])

    def test_conflict_during_recovery_keeps_both_versions(self):
        with self.assertRaises(KeyboardInterrupt):
            self.interrupt(KeyboardInterrupt())
        self.script.write_bytes(b"user edit")
        self.call("recover", code=1)
        self.assertEqual(self.script.read_bytes(), b"user edit")
        journal = json.loads(next(self.state.glob("*.pending.json")).read_bytes())
        self.assertEqual(manage.decode(journal["changes"]["checks/batch.py"][1]), b"one")
        self.script.write_bytes(b"one")
        self.call("recover")
        self.assertFalse(self.folder.exists())


if __name__ == "__main__":
    unittest.main()
