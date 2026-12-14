"""Create and verify a local batch of numbered UTF-8 texts."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys
import tempfile


class Invalid(ValueError):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Invalid(message)


def require(condition, message):
    if not condition:
        raise Invalid(message)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique_keys(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def decode(data):
    try:
        value = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_keys)
        encode(value)  # Reject unpaired surrogates and non-finite numbers.
        return value
    except (ValueError, RecursionError) as exc:
        raise Invalid(f"invalid JSON ({exc})") from exc


def component(name):
    device = name.split(".", 1)[0].rstrip(" ").upper()
    require(name and not name.endswith((" ", ".")) and
            not re.search(r'[<>:"/\\|?*\x00-\x1f]', name) and
            not re.fullmatch(r"CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[0-9¹²³]", device),
            f"unsafe path component {name!r}")


def checked(path, kind):
    """Check components before resolving. Never follow a link to decide its type."""
    require(not path.drive.startswith("\\\\") and
            (path.is_absolute() or not path.anchor), f"expected local path {path}")
    path = Path.cwd() / path
    cursor = Path(path.anchor)
    for part in path.parts[1:]:
        component(part)
        cursor /= part
        if cursor == path and kind == "new":
            try:
                cursor.lstat()
            except FileNotFoundError:
                return cursor.parent.resolve(strict=True) / part
            raise Invalid(f"already exists {cursor}")
        info = cursor.lstat()
        require(not stat.S_ISLNK(info.st_mode) and
                not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                f"link or reparse point {cursor}")
        if cursor == path and kind == "file":
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
                    f"expected single-link regular file {cursor}")
        else:
            require(stat.S_ISDIR(info.st_mode), f"expected directory {cursor}")
    require(path.parts[1:] or kind == "dir", f"invalid target {path}")
    return path.resolve(strict=True)


def read(path):
    return checked(path, "file").read_bytes()


def publish(path, data):
    """Publish only complete bytes, without replacing a concurrent writer."""
    handle = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    stage = Path(handle.name)
    moved = False
    try:
        with handle:
            handle.write(data)
        require(read(stage) == data, "staging verification failed")
        if os.name == "nt":
            stage.rename(path)  # Windows rename fails if the destination exists.
            moved = True
        else:
            os.link(stage, path)
    finally:
        if not moved:
            stage.unlink(missing_ok=True)


def snapshot(root, listing):
    raw = read(listing)
    rows = decode(raw)
    require(isinstance(rows, list) and rows, "expected a nonempty list")
    paths, texts, hashes, errors = set(), {}, {}, []
    for index, row in enumerate(rows, 1):
        label = f"row {index}"
        try:
            require(isinstance(row, dict) and row.keys() <= {"id", "path", "depends"},
                    "expected id, path and optional depends")
            key = row.get("id")
            require(isinstance(key, str) and key.strip() == key and key, "invalid id")
            label = key
            require(key not in hashes, "duplicate id")
            name = row.get("path")
            require(isinstance(name, str), "invalid path")
            for part in name.split("/"):
                component(part)
            target = checked(root / name, "file")
            require(root in target.parents and target != listing, "outside source scope")
            require(target not in paths, "duplicate source")
            data = target.read_bytes()
            text = data.decode("utf-8")
            require("\x00" not in text, "NUL in source")
            paths.add(target)
            texts[key], hashes[key] = text, digest(data)
        except (Invalid, OSError, UnicodeError) as exc:
            errors.append(f"{label}: {exc}")
    for row in rows:
        if isinstance(row, dict):
            deps = row.get("depends", [])
            if not (isinstance(deps, list) and
                    all(isinstance(d, str) and d in hashes and d != row.get("id") for d in deps)
                    and len(set(deps)) == len(deps)):
                errors.append(f"{row.get('id')}: invalid or unavailable dependency")
    if errors:
        raise Invalid(*errors)
    sources = [dict(id=r["id"], path=r["path"], sha256=hashes[r["id"]],
                    depends={d: hashes[d] for d in r.get("depends", [])}) for r in rows]
    return {"list_sha256": digest(raw), "sources": sources}, texts


def paragraphs(text):
    lines, result = [], []
    for line in text.splitlines() + [""]:
        if line.strip():
            lines.append(line)
        elif lines:
            result.append({"number": len(result) + 1, "text": "\n".join(lines)})
            lines = []
    return result


def process(request, text):
    return encode({**request, "text": text, "paragraphs": paragraphs(text)})


def compare_rows(name, actual, expected, errors):
    if not isinstance(actual, list):
        errors.append(f"{name}: invalid list")
        return
    wanted = {r["id"]: r for r in expected}
    seen = set()
    for row in actual:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            errors.append(f"{name}: malformed entry")
            continue
        key = row["id"]
        if key in seen:
            errors.append(f"{name}: duplicate {key}")
        seen.add(key)
        if key not in wanted:
            errors.append(f"{name}: unexpected {key}")
        elif encode(row) != encode(wanted[key]):
            fields = [k for k, v in wanted[key].items() if row.get(k) != v]
            errors.append(f"{name}: {key} stale or changed ({', '.join(fields) or 'schema'})")
    for key in sorted(wanted.keys() - seen):
        errors.append(f"{name}: missing {key}")


def execute(args):
    starting = args.command == "start"
    packing = args.command == "pack"
    root = checked(args.root, "dir")
    listing = checked(args.list, "file")
    work = checked(args.work, "new" if starting else "dir")
    require(root not in work.parents and work != root and work not in root.parents
            and work not in listing.parents, "work must be separate from inputs")
    if packing:
        out = checked(args.out, "new")
        require(root not in out.parents and work not in out.parents, "unsafe pack destination")

    inventory, texts = snapshot(root, listing)
    manifest = work / "requests.json"
    results = work / "results"
    errors = []
    if starting:
        run = secrets.token_hex(16)
    else:
        original = read(manifest)
        previous = decode(original)
        require(isinstance(previous, dict), "invalid requests")
        run = previous.get("run")
        require(isinstance(run, str) and re.fullmatch("[a-f0-9]{32}", run), "invalid run")

    context = dict(run=run, processor="paragraphs/1", settings={"separator": "blank-lines"},
                   root=str(root), listing=str(listing), work=str(work), **inventory)
    binding = digest(encode(context))
    requests = [dict(source, run=run, request=f"{run}-{i}", context_sha256=binding,
                     processor=context["processor"], settings=context["settings"])
                for i, source in enumerate(inventory["sources"], 1)]
    plan = dict(context, requests=requests)
    if starting:
        work.mkdir(mode=0o700)
        results.mkdir()
        publish(manifest, encode(plan))
    else:
        if original != encode(plan):
            errors.append("requests or inventory changed")
            compare_rows("inventory", previous.get("sources"), inventory["sources"], errors)
            compare_rows("requests", previous.get("requests"), requests, errors)
        files = {"requests.json", "results", "receipts.json"}
        if packing:
            files.add("registered.json")
        for extra in sorted({p.name for p in work.iterdir()} - files):
            errors.append(f"unexpected work entry {extra}")
        checked(results, "dir")
        expected = {r["request"] + ".json" for r in requests}
        for extra in sorted({p.name for p in results.iterdir()} - expected):
            errors.append(f"unexpected result {extra}")

    receipts, items, actual = [], [], []
    for request in requests:
        key = request["id"]
        path = results / (request["request"] + ".json")
        expected = process(request, texts[key])
        if starting:
            publish(path, expected)
        try:
            output = read(path)
            item = decode(output)
            if isinstance(item, dict):
                actual.append({k: v for k, v in item.items() if k not in ("text", "paragraphs")})
            if output != expected:
                errors.append(f"{key}: changed or misplaced result")
            else:
                items.append(dict(item, result_sha256=digest(output)))
        except (Invalid, FileNotFoundError) as exc:
            errors.append(f"{key}: invalid or missing result ({exc})")
        receipts.append(dict(request, result_sha256=digest(expected)))
    compare_rows("results", actual, requests, errors)
    receipt_bytes = encode(receipts)
    registration = encode(dict(stage="record", run=run, receipts_sha256=digest(receipt_bytes)))
    if not starting:
        records = {"receipts": receipt_bytes}
        if packing:
            records["registered"] = registration
        for name, expected_data in records.items():
            try:
                data = read(work / (name + ".json"))
                if data != expected_data:
                    errors.append(f"{name}: changed record")
                    if name == "receipts":
                        compare_rows(name, decode(data), receipts, errors)
            except (Invalid, FileNotFoundError) as exc:
                errors.append(f"{name}: {exc}")
    if errors:
        raise Invalid(*errors)
    require(snapshot(root, listing)[0] == inventory, "inputs changed during processing")
    if packing:
        publish(out, encode(dict(run=run, list_sha256=inventory["list_sha256"], items=items)))
    else:
        destination = work / ("receipts.json" if starting else "registered.json")
        publish(checked(destination, "new"), receipt_bytes if starting else registration)
    return {"run": run, "count": len(items), "command": args.command}


def main(argv=None):
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("command", choices=("start", "record", "pack"))
    for flag in ("root", "list", "work", "out"):
        parser.add_argument("--" + flag, type=Path, required=flag != "out")
    try:
        args = parser.parse_args(argv)
        require((args.command == "pack") == bool(args.out), "--out is required only for pack")
        print(json.dumps(execute(args)))
        return 0
    except (Invalid, FileNotFoundError, FileExistsError, NotADirectoryError) as exc:
        errors = list(exc.args) if isinstance(exc, Invalid) else [str(exc)]
        code = 1
    except OSError as exc:
        errors, code = [str(exc)], 2
    print(json.dumps({"errors": errors}), file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
