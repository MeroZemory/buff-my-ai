# Buff My AI

[한국어](README.ko.md) · [Try it in this chat](chat/en.md) · [Set up a local project](#keep-it-in-a-project)

**How many times have you told your AI the same thing?**

“Did you include shipping?”
“Why does the file describe a different team from the one I picked?”

Buff My AI is a set of instructions and tools for the AI you already use.
Try it in a chat or set up this development build once in a local project.
Then ask for the work in your own words.
Your AI gets routines for tasks like comparing offers and checking what an app actually saved.
It can still skip a step, so try one of the checks below.

### Try it in a chat

Copy [the English chat file](chat/en.md) into a conversation once.
A fresh chat may need another paste.
Then send this.

> I need everything by Friday and have ₩330,000 to spend, including shipping.
> Both shops can deliver Thursday.
> A wants ₩290,000 plus shipping and B wants ₩320,000 delivered.
> Which should I choose?
> Draft a reply to the shop I turn down.

A's shipping fee could change the answer.
The prices tie at ₩30,000 shipping.
Look for a note asking A about the fee before you turn either shop down.

Now say “A charges ₩50,000 for shipping.”
A comes to ₩340,000, over budget.
Look for a recommendation of B and a draft declining A.
Nothing should be sent.

[Try changing one condition](examples/quotes/en.md) to see when asking about shipping would waste your time.

### Keep it in a project

This is a development build.
Give your file-editing agent a trusted local copy of this folder, separate from the project you want to use it in.
In that project, send this request.

> Follow SETUP.md in the Buff My AI folder I gave you to set it up for this project, preserve my settings and check what takes effect in a new session.

The [setup guide](SETUP.md) covers Codex and Claude Code project files, the changes to review, and removal.
It also explains when the [repository address](https://github.com/MeroZemory/buff-my-ai) can replace the local folder.
This build has no automatic global setup.

Your agent adds a short section to `AGENTS.md` or `CLAUDE.md` and puts the routines and tools under `.buff-my-ai/`.
These files may be visible to collaborators.
A private record outside the project lets the agent check for edits and undo its changes.
Keep your copy of the setup folder.
To undo the changes, ask “Remove Buff My AI from this project.”

## What to try next

- **“Update the handoff and keep my edits.”** Three notes change a deadline and the order of two tasks. [Check both files](examples/README.md#update-a-handoff), including a handwritten reminder that should survive.
- **“The saved shift describes the wrong people. Please fix it.”** A second suggestion arrives after your choice. [Open the downloaded file](examples/README.md#fix-the-shift-planner) and compare the explanation with the names you picked.
- **“18 divided by 3. Just the answer.”** You should get `6`.

## What the checks can tell you

*Let AI think. Let code check.*

The [routines](bundle/workflows/) guide decisions, writing, resuming work and verification.
The optional [Python checker](bundle/checks/FORMAT.md) catches missing, stale or changed items in a listed batch of local texts.
It can't tell whether a suggestion in the minutes became a decision.
That takes a second look at the source.

Chat needs no software installation.
The local setup helper and batch checker use Python 3.10 or later with no extra packages.
Access to files and a way to run checks depend on your environment.

Your AI may already handle these tasks well.
[Compare with your usual setup](evals/README.md) before deciding what to keep.
The [maintainer tests](tests/README.md) check specific behaviors.
We haven't established a general improvement in AI performance.

[Apache 2.0](LICENSE)
