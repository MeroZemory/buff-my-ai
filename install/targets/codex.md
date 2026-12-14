# Codex project candidate

Use the [setup guide](../../SETUP.md) first. This adapter targets a Codex session that actually reads the selected project's root `AGENTS.md`. A file check alone cannot establish that the session reads it.

1. Confirm the real project root, working directory and active instruction chain. Inspect user instructions, project overrides, applicable subdirectory files and configured size limits. If `AGENTS.override.md` replaces this file, the appended text would be truncated, or a higher-priority rule forbids it, stop. Respect the narrower rules where they apply.
2. Preview with `--target codex --project "<root>"`. Explain that the root file and `.buff-my-ai/codex/` may appear in Git and affect other users. Never edit user configuration or a parent project. Skip global and combined scopes.
3. After approval the [installer](records.md) appends the rendered selection rules between the following markers. Existing bytes remain before them. Only the seven files in the manifest go under `.buff-my-ai/codex/`.

   The first marker is `<!-- buff-my-ai:codex:start -->`.
   The last is `<!-- buff-my-ai:codex:end -->`.

4. Run `check` with the same root, target and private directory. Start a fresh session there and try the ordinary request in the setup guide. Record observed workflow reads separately from answer quality. If fresh-session access or traces are missing, disclose the gap.
5. To undo, preview `remove` and apply the approved removal. For an interrupted write use `recover` first. Check the surviving rules, remaining inherited settings and a fresh session. Do not edit `CLAUDE.md` or the Claude bundle.
