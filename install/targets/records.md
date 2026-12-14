# Project files and private records

Follow [SETUP.md](../../SETUP.md) for authorization, source verification and the fresh-session test. These operations cover one explicitly selected root and one target. Only use them in a trusted local filesystem with other writers paused. Path and byte checks catch ordinary changes. They cannot guard against an adversary racing writes or changing the verification instructions themselves.

## Local helper

The optional helper uses Python 3.10 or newer and the standard library. Use a trusted, independently verified copy outside the target. The helper neither fetches releases nor authenticates provenance. It never runs the installed checker.

From that copy, start with `python -I -B install/manage.py validate` to compare the bundle with the manifest. For a project use the same command prefix followed by one action, `--project "<absolute project root>"` and `--target codex` or `--target claude`.

- `status` reports a clean installation or absence. If the record and marker are gone but user files remain, it reports `installed: false` and `unowned_folder`. Installation refuses to take over that folder. `check` requires a record, the exact managed block and all seven files. Missing ownership, a pending operation or a mismatch fails the check. Do not use the affected installation.
- `install` and `update` also require `--commit <40 lowercase hex digits>` from the verified source. Use `--local` in its place only for a development exercise with explicitly designated test materials. This produces a record with commit `local`. Updating is explicit even when the version label is unchanged.
- `remove` disconnects the instructions first and deletes only recorded, unchanged files. It retains a line break when removing the block would join two user rules. Unrelated files and the shared parent directory stay. Conflicting edits stop removal. Compare the current bytes with the saved block and verified release before deciding how to merge.
- `recover` rolls back an interrupted operation. A concurrent edit survives. Its before and proposed bytes remain in the journal until the conflict is resolved. Compare both with the current file, save the user's edits separately with permission, and retry recovery only after resolving the difference.

Each modifying action previews changes until the agent repeats the approved command with `--apply`. Inspect the paths and existing instructions first. A preview does not reserve paths or guarantee write permissions. Successful JSON goes to stdout. A nonzero exit means the requested check or operation did not complete.

On Windows, replacing a file can discard notes or other metadata stored in NTFS alternate data streams. Stop before replacement or deletion if named streams exist or stream enumeration fails. Leave the original streams intact.

For packaging only, `python -I -B install/manage.py manifest --version <release-id>` regenerates the source manifest. Never regenerate a mismatched manifest during installation.

## State location

Use a private, non-shared directory outside the project. In order of precedence the helper accepts `--state-dir`, an absolute `BUFF_MY_AI_STATE` set by a trusted host, or `~/.buff-my-ai-state`. The host setting is opt-in. Verify its origin independently and reject project-controlled values. If the variable is set, `--apply` requires the verified path explicitly via `--state-dir`. Keep the same private location available in later sessions. If it cannot be identified, stop using the installed files. Never discover an alternative record from the project itself.

Before writing, verify the directory's access controls and those of its parent if creating it. On Windows the helper relies on inherited permissions. On POSIX the helper also checks ownership and requires no group or other access to the state directory. If privacy is uncertain, skip installation. The records can contain original project instructions. Never commit, sync or include them in a report.

## Read routines in a new session

With the Python helper, the preview includes one private `<key>.reader.py` beside the record.
This is a copy of the inspected setup helper with a read-only entry point under this name.
The record stores its SHA-256 as `reader_sha256`.
The private folder and agent's process environment must remain trusted.
The reader checks the project, pending writes, release, managed block and bundle against the record.
It prints only the requested verified routines.
It cannot protect against someone who can replace the private program itself.

Use the command shown in the project's managed instruction section from the project root.
Give it one or more of `choose`, `write`, `resume`, `verify` and `format`.
Never print the private record to debug a failed read.
Run the external helper's `check` action instead.
An explicit update refreshes the reader, and removal deletes the recorded reader.
For native manual operations omit both the private program and its hash field and use the manual verification steps below.

## Compatible manual operations

Use UTF-8 JSON. The key is the lowercase SHA-256 of the canonical absolute root path encoded as UTF-8 with native separators, followed by a hyphen and the lowercase target. Preserve the case returned by real path resolution. The private files share this key.

- `<key>.json` contains `schema` (1), `project` (the same canonical path), `scope` (`project`), `target`, `version`, `commit`, `files`, `block`, `original`, `before` and `after`. The `files` object maps each path relative to the target bundle, using forward slashes, to its lowercase SHA-256. The bundle is copied byte for byte, including the original entry template.
- `original` is the initial instruction file in standard Base64, or JSON null if absent. `before` is its SHA-256 or null. Preserve both across updates. `after` is the whole instruction file's SHA-256 at the last managed write. Later changes outside the block are allowed. The `block` field is Base64 of the entire inserted byte range, including any added separator and final newline.
- `<key>.pending.json` contains the same `schema`, `project`, `target` and `scope`, plus `new_folder` (whether creating the target directory) and `changes`. The latter maps each changed path in write order to an array of two Base64 strings, before and after. Use null for an absent file. Only the manifest-relative keys above and the literal keys `reader` (Python installations only), `instructions` and `record` are allowed. A persistent empty `<key>.lock` supports the helper's OS write lock.

For a manual installation, require exclusive access. Reject symlinks, junctions, hard links, path collisions and pre-existing unowned target directories. Render the entry into the marked section of the target instructions. Replace `{{BUNDLE}}` with `.buff-my-ai/codex` or `.buff-my-ai/claude`. Replace `{{VERIFY}}` with a direction to verify the canonical project, target, release, managed block and file paths and hashes against the named private record before use. Give the exact record and pending filenames and a trusted lookup method without leaking an absolute private path.
Require in-memory comparisons with no output of private records or backups. Skip files on mismatch, links, missing state or a pending operation.

Render the block again on explicit updates even if the entry template is unchanged. Include the expected target, version and commit (including `local` for development). Name the `project` field for the canonical absolute root, `block` for exact Base64-decoded instruction bytes and `files` for hashes keyed relative to the installed bundle. Preserve the leading separator when replacing an existing block.

Stage and verify the proposed bytes. Persist the private journal before the first project write. Recheck each previous value immediately before replacing it. Write bundle files and any private reader first for installation and updates, then instructions, then the record. Reverse the first two groups for removal. Recheck the result before deleting the journal. On failure walk changes backward, restoring only exact proposed bytes, skipping untouched paths and retaining conflicts and the journal. Remove only newly created, empty target directories during rollback. If these checks or recovery steps cannot be performed, leave the project alone.
