# Claude Code project candidate

Use the [setup guide](../../SETUP.md) first. This adapter targets Claude Code sessions that actually read the selected project's root `CLAUDE.md`. File placement alone cannot establish automatic use.

1. Confirm the real project root, working directory and effective instruction chain. Inspect managed, user, ancestor, project, local and nested instructions, imports and applicable rules. Check for a competing `.claude/CLAUDE.md`, imported Codex rules, or duplicate inherited installations. Stop if loading, precedence or compatibility is unclear. Existing restrictions still apply.
2. Preview with `--target claude --project "<root>"`. Explain that the root file and `.buff-my-ai/claude/` may appear in Git and affect other users. Leave personal settings, parent projects and imports alone. Skip global and combined scopes.
3. After approval the [installer](records.md) appends the rendered selection rules between the following markers. Existing bytes remain before them. Only the seven files in the manifest go under `.buff-my-ai/claude/`.

   The first marker is `<!-- buff-my-ai:claude:start -->`.
   The last is `<!-- buff-my-ai:claude:end -->`.

4. Run `check` with the same root, target and private directory. Try the ordinary request in the setup guide in a fresh session there. Report the observed workflow reads and the answer separately. If the session or trace is unavailable, leave automatic use unconfirmed.
5. Preview `remove` and apply the approved removal to undo. Use `recover` first after an interrupted write. Recheck the surviving rules, imports and a fresh session. Leave `AGENTS.md` and the Codex bundle alone.
