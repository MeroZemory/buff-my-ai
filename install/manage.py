"""Local file operations only. Source provenance and user approval belong to SETUP.md."""

import argparse
import base64
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

SOURCE = Path(__file__).resolve().parents[1]
TARGETS = {"codex": "AGENTS.md", "claude": "CLAUDE.md"}
FILES = ("ENTRY.md", "checks/FORMAT.md", "checks/batch.py", "workflows/choose.md",
         "workflows/resume.md", "workflows/verify.md", "workflows/write.md")
STATE = Path.home() / ".buff-my-ai-state"

if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    class StreamData(ctypes.Structure):
        _fields_ = [("size", ctypes.c_longlong), ("name", wintypes.WCHAR * (260 + 36))]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.FindFirstStreamW.argtypes = [wintypes.LPCWSTR, ctypes.c_int,
                                        ctypes.POINTER(StreamData), wintypes.DWORD]
    kernel.FindFirstStreamW.restype = wintypes.HANDLE
    kernel.FindNextStreamW.argtypes = [wintypes.HANDLE, ctypes.POINTER(StreamData)]
    kernel.FindNextStreamW.restype = wintypes.BOOL
    kernel.FindClose.argtypes = [wintypes.HANDLE]
    kernel.FindClose.restype = wintypes.BOOL


def has_extra_streams(path):
    """A byte snapshot cannot restore NTFS named streams after replacement."""
    if os.name != "nt":
        return False
    eof = 38  # ERROR_HANDLE_EOF
    stream = StreamData()
    handle = kernel.FindFirstStreamW(str(path), 0, ctypes.byref(stream), 0)
    if handle == wintypes.HANDLE(-1).value:
        error = ctypes.get_last_error()
        if error == eof:
            return False
        raise ctypes.WinError(error)
    try:
        while True:
            if stream.name != "::$DATA":
                return True
            if not kernel.FindNextStreamW(handle, ctypes.byref(stream)):
                error = ctypes.get_last_error()
                if error == eof:
                    return False
                raise ctypes.WinError(error)
    finally:
        kernel.FindClose(handle)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return None if data is None else hashlib.sha256(data).hexdigest()


def encode(data):
    return None if data is None else base64.b64encode(data).decode("ascii")


def decode(data):
    return None if data is None else base64.b64decode(data, validate=True)


def serialize(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode()


def inspect_path(path, directory=False):
    """Reject even dangling links, Windows junctions and multiply linked files."""
    for part in (*reversed(path.parents), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            return None
        require(not stat.S_ISLNK(info.st_mode)
                and not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                f"Link or reparse point: {part}")
        if part != path or directory:
            require(stat.S_ISDIR(info.st_mode), f"Expected directory: {part}")
        else:
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
                    f"Expected unlinked regular file: {part}")
    return info


def read(path):
    return path.read_bytes() if inspect_path(path) else None


def writable(path):
    directory = path
    while not directory.exists():
        directory = directory.parent
    require(os.access(directory, os.W_OK) and
            (os.name == "nt" or directory.stat().st_mode & 0o222),
            f"Read-only: {directory}")


def replace(path, expected, data):
    """Write a sibling first, then recheck the prior bytes before replacement."""
    info = inspect_path(path)
    if data is None:
        require(read(path) == expected, f"Changed before deletion: {path}")
        require(not has_extra_streams(path), f"Named stream on {path}")
        path.unlink()
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".buff-", delete=False) as f:
        scratch = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            scratch.unlink()
            raise
    try:
        if info:
            scratch.chmod(stat.S_IMODE(info.st_mode))
        require(read(scratch) == data and read(path) == expected, f"Changed before write: {path}")
        if expected is None and os.name != "nt":
            os.link(scratch, path)
        elif expected is None:
            scratch.rename(path)
        else:
            require(not has_extra_streams(path), f"Named stream on {path}")
            scratch.replace(path)
    finally:
        scratch.unlink(missing_ok=True)


def bundle(version=None):
    root = SOURCE / "bundle"
    manifest_path = SOURCE / "install/manifest.json"
    previous = read(manifest_path)
    if version is None:
        require(previous is not None, "Missing install/manifest.json")
        version = json.loads(previous)["version"]
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,100}", version), "Invalid version")
    files = {name: read(root / name) for name in FILES}
    require(all(files.values()), "Missing or empty bundle file")
    entry = files["ENTRY.md"].decode("utf-8")
    require("{{BUNDLE}}" in entry and "{{VERIFY}}" in entry and
            "<!-- buff-my-ai:" not in entry, "Invalid ENTRY.md template")
    manifest = {"schema": 1, "version": version,
                "requires": {"instructions": "UTF-8", "installer": "Python 3.10+ (optional)",
                             "checks/batch.py": "Python 3.10+ (optional)"},
                "files": [{"path": "bundle/" + name, "size": len(data), "sha256": digest(data)}
                          for name, data in files.items()]}
    return files, manifest, manifest_path, previous


def verified_bundle():
    files, manifest, _, previous = bundle()
    require(json.loads(previous) == manifest, "Manifest mismatch. Check the pinned source.")
    return files, manifest["version"]


@contextmanager
def exclusive(path):
    """Serialize writers for this target. The OS releases the lock after a crash."""
    inspect_path(path)
    with path.open("a+b") as f:
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


class Project:
    def __init__(self, args):
        self.target = args.target
        project = Path(args.project).absolute()
        private = args.state_dir
        if private is None:
            require(not (getattr(args, "apply", False) and "BUFF_MY_AI_STATE" in os.environ),
                    "Verify host BUFF_MY_AI_STATE independently and pass --state-dir for --apply")
            private = os.environ.get("BUFF_MY_AI_STATE", str(STATE))
            require(Path(private).is_absolute(), "BUFF_MY_AI_STATE must be an absolute path")
        private = Path(private).absolute()
        require(".." not in project.parts + private.parts, "Use paths without '..'")
        require(inspect_path(project, True), "Project directory missing")
        inspect_path(private, True)
        self.root = project.resolve(strict=True)
        self.state = private.resolve()
        require(not self.state.is_relative_to(self.root) and
                not self.root.is_relative_to(self.state), "Keep state and project separate")
        key = digest(str(self.root).encode()) + "-" + args.target
        self.record = self.state / (key + ".json")
        self.pending = self.state / (key + ".pending.json")
        self.reader = self.state / (key + ".reader.py")
        self.lock = self.state / (key + ".lock")
        self.guard_state()
        self.folder = self.root / ".buff-my-ai" / self.target
        self.dirs = (self.folder, self.folder / "workflows", self.folder / "checks")
        self.paths = {name: self.folder / name for name in FILES}
        self.paths["reader"] = self.reader
        self.paths["instructions"] = self.root / TARGETS[self.target]
        self.paths["record"] = self.record
        self.identity = dict(schema=1, project=str(self.root), target=self.target, scope="project")
        self.start = f"<!-- buff-my-ai:{self.target}:start -->".encode()
        self.end = f"<!-- buff-my-ai:{self.target}:end -->".encode()

    def guard_state(self):
        info = inspect_path(self.state, True)
        if info and os.name != "nt":
            require(info.st_uid == os.getuid() and not info.st_mode & 0o077,
                    "Private state directory must belong to you and have mode 0700")

    def marker(self, entry, instructions, version, commit):
        default = self.state == STATE.resolve()
        location = "~/.buff-my-ai-state/" if default else "trusted host BUFF_MY_AI_STATE, file "
        folder = "$HOME/.buff-my-ai-state" if default else (
            "$env:BUFF_MY_AI_STATE" if os.name == "nt" else "$BUFF_MY_AI_STATE")
        verify = (
            "Read matching routines in one command from the project root "
            f"({'PowerShell' if os.name == 'nt' else 'shell'}): "
            f'`python -I -B "{folder}/{self.reader.name}" choose write`. '
            "Replace the final names with the applicable subset of choose, write, resume, verify, format. "
            "Use format for batch instructions. This trusted private reader verifies files before "
            "displaying only selected routines. Never display private state, backups or private paths. "
            "Never run it from a project-controlled location. "
            "If Python is unavailable, use an equivalent trusted local comparison with "
            + location + self.record.name + ". Require no sibling " + self.pending.name + ", "
            f"`project` = real root, `scope` = project, `target` = {self.target}, "
            f"`version` = {version}, `commit` = {commit}, exact Base64-decoded `block` in "
            f"{TARGETS[self.target]}, and SHA-256 in `files` relative to .buff-my-ai/{self.target}/. "
            "Reject links. On failure skip those files, state the limitation and never run unchecked code.")
        rendered = entry.replace(b"{{BUNDLE}}", f".buff-my-ai/{self.target}".encode())
        rendered = rendered.replace(b"{{VERIFY}}", verify.encode()).rstrip(b"\r\n")
        sep = b"\r\n" if b"\r\n" in instructions else b"\n"
        prefix = sep if instructions and not instructions.endswith(b"\n") else b""
        return prefix + sep.join([self.start, rendered, self.end, b""])

    def snapshot(self):
        return {key: read(path) for key, path in self.paths.items()}

    def check_identity(self, obj):
        require(all(obj.get(k) == v for k, v in self.identity.items()), "Wrong project or target")

    def plan(self, args):
        require(read(self.pending) is None, f"Interrupted operation. Run recover for {self.pending}")
        current = self.snapshot()
        instructions = current["instructions"] or b""
        instructions.decode("utf-8")
        require(b"\x00" not in instructions, "Expected UTF-8 instructions")
        installed = current["record"] is not None
        if installed:
            record = json.loads(current["record"])
            self.check_identity(record)
            require(record["commit"] == "local" or re.fullmatch("[0-9a-f]{40}", record["commit"]),
                    "Invalid recorded commit")
            require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,100}", record["version"])
                    and set(record["files"]) == set(FILES)
                    and re.fullmatch("[0-9a-f]{64}", record["after"]), "Invalid installation record")
            block = decode(record["block"])
            require(block and block.count(self.start) == block.count(self.end) == 1
                    and instructions.count(block) == 1 and instructions.count(b"<!-- buff-my-ai:") == 2,
                    f"Managed block changed. Compare with {self.record} before proceeding.")
            changed = [name for name in FILES if current[name] is None or
                       digest(current[name]) != record["files"][name]]
            require(not changed, "Changed or missing files, left untouched: " + ", ".join(changed))
            if "reader_sha256" in record:
                require(current["reader"] is not None and digest(current["reader"]) == record["reader_sha256"],
                        "Missing or changed private reader")
            else:
                require(current["reader"] is None and b".reader.py" not in block,
                        "Inconsistent manual installation")
            original = decode(record["original"])
            require(digest(original) == record["before"], "Damaged backup")
            version, commit = record["version"], record["commit"]
        else:
            require(current["reader"] is None, "Unowned private reader")
            unowned = bool(inspect_path(self.folder, True))
            require((not unowned or args.action == "status") and b"<!-- buff-my-ai:" not in instructions,
                    "Existing folder or marker without private ownership record")
            require(args.action in ("status", "install"), "No installation here")
            original, version, commit = current["instructions"], None, None
        result = dict(self.identity, installed=installed, version=version, commit=commit,
                      record=str(self.record), changes=[])
        if not installed and unowned:
            result["unowned_folder"] = str(self.folder)
        new = current.copy()
        if args.action in ("install", "update"):
            files, version = verified_bundle()
            commit = "local" if args.local else args.commit
            if installed and args.action == "install":
                require((version, commit) == (record["version"], record["commit"])
                        and files == {k: current[k] for k in FILES}, "Use update to change versions")
            if installed and args.action == "install":
                linked, next_block = instructions, block
            elif installed:
                prefix = instructions.split(block)[0]
                next_block = self.marker(files["ENTRY.md"], prefix, version, commit)
                # Preserve the original separators even if the user added unrelated text.
                next_block = block.split(self.start)[0] + self.start + next_block.split(self.start)[1]
                linked = instructions.replace(block, next_block)
            else:
                next_block = self.marker(files["ENTRY.md"], instructions, version, commit)
                linked = instructions + next_block
            if installed and args.action == "install" and current["reader"] is None:
                return result, {}, current
            reader = current["reader"] if installed and args.action == "install" else read(Path(__file__).absolute())
            require(reader, "Reader source unavailable")
            new.update(files, instructions=linked, reader=reader)
            if not installed or reader != current["reader"] or linked != instructions or files != {k: current[k] for k in FILES} or (
                    version, commit) != (record["version"], record["commit"]):
                new["record"] = serialize(dict(self.identity, version=version, commit=commit,
                    reader_sha256=digest(reader), files={name: digest(data) for name, data in files.items()},
                    block=encode(next_block), original=encode(original), before=digest(original),
                    after=digest(linked)))
            result.update(version=version, commit=commit)
        elif args.action == "remove":
            prefix, _, suffix = instructions.partition(block)
            separator = b""
            if prefix and suffix and not prefix.endswith((b"\n", b"\r")) and not suffix.startswith((b"\n", b"\r")):
                separator = b"\r\n" if block.endswith(b"\r\n") else b"\n"
            remainder = prefix + separator + suffix
            new = dict.fromkeys(current)
            new["instructions"] = remainder if remainder or original is not None else None
        order = list(self.paths)
        if args.action == "remove":
            order = ["instructions", *FILES, "reader", "record"]
        changes = {k: [encode(current[k]), encode(new[k])] for k in order if current[k] != new[k]}
        if changes:
            writable(self.state)
            for key in changes:
                path = self.paths[key]
                writable(path.parent)
                if current[key] is not None:
                    writable(path)
                    require(not has_extra_streams(path), f"Named stream on {path}")
        result["changes"] = [str(self.paths[k]) for k in changes]
        return result, changes, current

    def prune(self):
        for path in reversed(self.dirs):
            if inspect_path(path, True) and not any(path.iterdir()) and not has_extra_streams(path):
                path.rmdir()

    def rollback(self, pending, apply):
        journal = json.loads(pending)
        self.check_identity(journal)
        conflicts, restore = [], {}
        for key, (before, after) in reversed(list(journal["changes"].items())):
            path = self.paths[key]
            data = read(path)
            if data == decode(before):
                continue
            if data != decode(after):
                conflicts.append(str(path))
            else:
                restore[path] = data, decode(before)
        if apply:
            for path, pair in restore.items():
                replace(path, *pair)
            if journal["new_folder"]:
                self.prune()
            if not conflicts:
                replace(self.pending, pending, None)
        require(not conflicts, f"Keep both versions. Compare {self.pending} with " + ", ".join(conflicts))
        return dict(self.identity, recovered=apply, changes=list(map(str, restore)))

    def execute(self, args):
        if args.action == "recover":
            pending = read(self.pending)
            require(pending, "No pending operation")
            if not args.apply:
                return self.rollback(pending, False)
            with exclusive(self.lock):
                require(read(self.pending) == pending, "Journal changed")
                return self.rollback(pending, True)

        result, changes, current = self.plan(args)
        if args.action in ("status", "check"):
            return result
        result["preview"] = not args.apply
        if not changes or not args.apply:
            return result
        self.state.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.guard_state()
        with exclusive(self.lock):
            require(current == self.snapshot() and read(self.pending) is None, "Concurrent change")
            creating = current["record"] is None
            if creating:
                require(not inspect_path(self.folder, True), "Folder appeared")
            journal = serialize(dict(self.identity, new_folder=creating, changes=changes))
            replace(self.pending, None, journal)
            try:
                if creating:
                    self.folder.parent.mkdir(exist_ok=True)
                    for path in self.dirs:
                        inspect_path(path, True)
                        path.mkdir()
                expected = current.copy()
                for key, (before, after) in changes.items():
                    if key in ("instructions", "record"):
                        require(expected == self.snapshot(), "Concurrent change")
                    expected[key] = decode(after)
                    replace(self.paths[key], decode(before), expected[key])
                require(expected == self.snapshot(), "Post-write verification failed")
                replace(self.pending, journal, None)
            except Exception:
                self.rollback(journal, True)
                raise
            if args.action == "remove":
                self.prune()
            result["installed"] = args.action != "remove"
        return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("manifest").add_argument("--version", required=True)
    commands.add_parser("validate")
    for action in ("status", "check", "install", "update", "remove", "recover"):
        command = commands.add_parser(action, allow_abbrev=False)
        command.add_argument("--project", required=True)
        command.add_argument("--target", required=True, choices=TARGETS)
        command.add_argument("--scope", choices=("project",), default="project")
        command.add_argument("--state-dir", help="Overrides host BUFF_MY_AI_STATE and ~/.buff-my-ai-state")
        if action in ("install", "update"):
            origin = command.add_mutually_exclusive_group(required=True)
            origin.add_argument("--commit", help="Full, independently verified release commit")
            origin.add_argument("--local", action="store_true", help="Unpublished development tests only")
        if action not in ("check", "status"):
            command.add_argument("--apply", action="store_true", help="Apply the approved operation")
    args = parser.parse_args(argv)
    try:
        if args.action == "manifest":
            _, manifest, path, previous = bundle(args.version)
            data = serialize(manifest)
            if data != previous:
                replace(path, previous, data)
            result = {"manifest": str(path), "version": args.version}
        elif args.action == "validate":
            result = {"verified": list(FILES), "version": verified_bundle()[1]}
        else:
            if getattr(args, "commit", None) is not None:
                require(re.fullmatch("[0-9a-f]{40}", args.commit), "Expected full lowercase commit ID")
            result = Project(args).execute(args)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


def read_routines(names):
    """The installed private copy has only this entry point. Don't log private data."""
    allowed = {name: f"workflows/{name}.md" for name in ("choose", "write", "resume", "verify")}
    allowed["format"] = "checks/FORMAT.md"
    try:
        here = Path(__file__).absolute()
        target = here.name.removesuffix(".reader.py").rsplit("-", 1)[-1]
        require(target in TARGETS and names and all(n in allowed for n in names), "Bad request")
        args = argparse.Namespace(project=str(Path.cwd()), target=target, action="check",
                                  state_dir=str(here.parent))
        project = Project(args)
        require(project.reader == here, "Wrong root")
        result, _, snapshot = project.plan(args)
        block = decode(json.loads(snapshot["record"])["block"])
        for field in ("version", "commit"):
            require(f"`{field}` = {result[field]},".encode() in block, "Origin mismatch")
        # Use the exact bytes that passed verification, without reopening the paths.
        sys.stdout.buffer.write(b"\n".join(snapshot[allowed[n]] for n in dict.fromkeys(names)))
        return 0
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        print("Could not verify the project or requested routines. Check setup.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    if Path(__file__).name.endswith(".reader.py"):
        sys.exit(read_routines(sys.argv[1:]))
    sys.exit(main())
