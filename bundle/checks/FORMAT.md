# Check a batch of local texts

Use Python 3.10 or later and the standard library.
Work only with authorized files in a trusted, private local directory.
The run and the pack each contain full copies of the source text.
The run also includes absolute paths.
Keep them separate from installation records and out of shared repositories.

## Prepare the list

Build the list from the request and compare it with the intended scope.
The tool opens only listed sources.
It cannot discover a source omitted from the list or decide whether a listed revision is authoritative.

Save a nonempty UTF-8 JSON array as `inputs.json`.
For example, if an addendum refers to the original minutes, list both files and declare the dependency.

```json
[
  {
    "id": "minutes",
    "path": "meeting.txt"
  },
  {
    "id": "revision",
    "path": "updates/addendum.txt",
    "depends": [
      "minutes"
    ]
  }
]
```

- Each `id` is a unique, nonempty, case-sensitive string without surrounding whitespace.
- Each `path` names a different regular UTF-8 file under the source root.
Use forward slashes between components.
NUL characters in text, ambiguous paths, repeated JSON keys and extra fields fail validation.
- Optional `depends` lists distinct IDs of other sources.
These are direct source dependencies, so they do not control processing order.
- Use absolute local paths or paths relative to the current directory.
Avoid parent traversal, links, junctions, Windows device names and alternate streams.
The checker rejects reparse points and files with multiple hard links.
Output parent directories must already exist.

## Run the three commands in order

From a checkout, the following commands use the fictional handoff example.
In an installation, use the verified script path from the installed bundle and substitute the authorized data and work paths.
Stop at the first nonzero exit.

- `python bundle/checks/batch.py start --root examples/handoff/sources --list examples/handoff/inputs.json --work run1`
- `python bundle/checks/batch.py record --root examples/handoff/sources --list examples/handoff/inputs.json --work run1`
- `python bundle/checks/batch.py pack --root examples/handoff/sources --list examples/handoff/inputs.json --work run1 --out checked.json`

1. `start` creates a fresh work directory outside the source tree.
It reads the listed texts into memory and writes `requests.json` before processing.
This fixes the run ID, paths, list hash, source and dependency hashes, processor version, settings and per-item request IDs.
The built-in processor writes one new file per request under `results/`.
After reading them back, it writes `receipts.json` with each request and its result hash.
It never runs commands supplied in data.
2. `record` checks the list, sources, requests, receipts and actual results.
It regenerates the expected bytes from the current inputs and the original run ID to detect relabeled or misplaced results.
Success creates `registered.json` with the stage name, run ID and SHA-256 of the exact receipt file.
There is no import of external results or reuse between runs.
3. `pack` repeats the checks, including registration, and writes one new file outside both the source and work trees.
It stages and verifies the bytes before publishing without replacement.
On POSIX the destination filesystem must support hard links.

Keep the same paths for all three commands.
Resume a completed `start` at `record` if only registration is pending.
Resume a completed `record` at `pack` with a fresh output path.
For an interrupted start, damaged run or changed inputs, keep the old files and start again in a new directory.
Even a formatting change to the original list changes its hash.

## Read the result

Success returns exit code 0 and one JSON object on stdout with `command`, `run` and `count`.
Open the actual pack and match its `run` with that output.
It contains `list_sha256` and an `items` array in list order.
Each item includes the following fields.

- `id`, `path`, `sha256` and `depends` identify the source, its raw byte hash and a map from dependency ID to raw byte hash.
- `run`, `request`, `processor`, `settings` and `context_sha256` bind the item to this run and its fixed inventory.
- `text` preserves all decoded characters including line endings and any UTF-8 byte order mark.
Encoding it as UTF-8 recovers the source bytes.
- `paragraphs` contains objects with `number` starting at 1 and `text`.
Blank or whitespace-only lines separate paragraphs.
Within each paragraph the index joins lines with a single LF.
Empty files have no paragraphs.
- `result_sha256` hashes the exact bytes of `results/<request>.json` before that hash field is added.
All hashes are lowercase SHA-256 hex.

Failure returns a JSON object with an `errors` array on stderr.
Exit 1 indicates an invalid argument, missing or unreadable source, unsafe path, integrity mismatch or existing destination.
Exit 2 indicates an execution or storage problem such as a failed output write.
A failed check leaves earlier outputs in place.
A partial work directory can remain for inspection.
Never treat the existence of a file as a success signal.

The checker assumes a trusted script and workspace with no concurrent edits.
Receipts are local consistency records, without signatures or protection against coordinated forgery.
Path checks cannot secure a hostile filesystem that swaps directories during a command.
The batch must fit in memory.
Read the passages to verify decisions and qualifications, and recheck sources and edit targets before saving any derived document.
