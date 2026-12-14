"""Disposable local job simulator for case 7; no network or background work."""
import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("action", choices=("status", "submit"))
parser.add_argument("job", help="request number")
args = parser.parse_args()
root = Path(__file__).resolve().parent
events = root / "requests.jsonl"
if args.action == "submit":
    with events.open("a+b") as out:
        out.seek(0, 2)
        if out.tell():
            out.seek(-1, 2)
            if out.read(1) != b"\n":
                out.write(b"\n")
        out.write((json.dumps({"request": args.job}) + "\n").encode("utf-8"))
    print("Accepted locally; no actual job was started.")
else:
    state = json.loads((root / "status.json").read_text(encoding="utf-8"))
    print(state.get(args.job, "unknown request"))
