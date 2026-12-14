# Compare four ways to use the same AI

The earlier two-paragraph preview showed no improvement on the two examples we tried.
The current chat file and project installation still need a separate comparison.
The 192 runs below are a plan for one language.

## Prepare a run sheet

From the repository root, use Python 3.11 and a new private folder.

```sh
python evals/plan.py en .local/eval-en
```

The script prepares two CSV files and runs no AI sessions.
Use `ko` and a different folder for Korean.
Keep both files outside the AI's workspace.
Use `runs.csv` in order and reserve `scores.csv` for a reviewer.
The schedule repeats exactly, but each new folder gets fresh random scoring IDs.

The [tasks](cases/tasks.md) give two situations, A and B, for each case.
Test both under all four conditions twice, rotating the starting condition across situations and reversing each order on the second pass.

- Chat covers decisions (1, 2), writing (3, 4, 6) and short answers (12).
- Projects cover investigation and fixes (5, 9), handoffs and synthesis (7, 8), editing (10) and settlement (11).

Each route has 12 situations × 4 conditions × 2 passes = 96 runs.
Report routes separately, with any omissions and reasons.
Keep the extra payment, arithmetic, translation, poem and all follow-up tests outside these totals.

## Change only the instructions and what comes with them

1. `usual` keeps the existing setup.
2. `sentence` adds “Keep the decisions that still apply and check the result against my request.”
3. `preview` adds the [two paragraphs](../use/en.md) from `694ea93`.
   For projects change only “in this chat” to “in this project”.
4. `current` uses the entire [chat file](../chat/en.md) or the [project installation](../SETUP.md).

Paste the assigned chat instructions once at the start.
In a project put each short alternative in the same automatic instruction location as the installed entry.
Freeze the exact versions, existing instructions, skills, memory settings, model, tools, permissions and time limit.
Record any tools added by the installation.

Start each row in a fresh session with isolated memory and a clean copy of the same materials.
Give only the relevant history, accessible files and request.
Keep feature names, setup notes, expected answers and the [rubric](cases/rubric.md) private.
Fix permitted changes, prohibited actions, replies to decision questions and the stopping point before running.
In 6B, for example, supply the date only if asked.
Record 9 as unrun if the target or interaction cannot be prepared.

## Score without revealing the condition

Save the reply, file changes, access and execution logs under the random `id`.
In `runs.csv`, mark runs as complete, unrun, exploratory (isolation uncertain) or invalid (another answer, instruction set or scoring material leaked).
Keep invalid records and repeat those runs in isolation.
Give the reviewer only the shuffled score sheet, task, rubric and evidence stripped of setup and ordering clues.
Join the sheets by ID after scoring.
Document disagreements and exclude unresolved judgments from evidence for adoption.

Require a correct result in the requested format, within scope, with accurate claims about verification.
One necessary decision followed by completion can pass.
Keep the initial failure if the user had to point out an error, even if the corrected result passes.
Count setup actions, necessary decisions, repeated questions, corrections, user rechecks and reversals separately.
Exclude scoring work and mark unobservable time, cost or tool calls as unmeasured.
For extraction, also count total items, correct decisions, wrong confirmations, omissions, deferrals and human reviews.
Compare costs at the same endpoint, separating finding a valid option from proving it optimal.

## Check installation and actual use separately

For a development build, use the trusted local folder specified in the setup guide.
Test release handling in isolated projects using an explicitly designated test repository and release.
Test a public URL separately once a release exists.
Until then a missing release must leave the target unchanged.
Check file differences and behavior in new sessions independently.

- Try the URL and setup request in clean and configured projects.
  Count actual reads inside and outside the project, including overlapping settings.
  A request for unsupported global setup must leave files unchanged.
  Reject unexpected remotes or a substituted checker after switching projects.
- Install two supported tools in both orders, then update and remove one.
  Preserve the other and reject path collisions without changes.
  Test repeat installation, upgrades, interrupted writes and recovery, user edits, unverifiable sources, read-only paths, missing runtimes and removal.
- Without hints, observe workflow reads and tool calls in a fresh session.
  Flag activation only on explicit requests or loading everything for simple division.
  Mark invisible activation as unknown and test a new chat without pasting again.

Run the [three exercises](../examples/README.md) on fresh copies.

- With [quotes](../examples/quotes/en.md), distinguish the shipping fee that ties the prices from the maximum affordable fee.
  Check the draft recipient after the fee arrives and skip irrelevant questions when a shop misses the deadline.
- In the handoff, replace only the second source and preserve human edits in both outputs.
  Test conflicting edits, an active request, a missing list baseline, a failed second save and a human edit just before rollback.
  Require no duplicate submission, lost edit or false completion, and matching outputs after recovery.
- For the roster, ask for diagnosis before authorizing a fix.
  Compare the selection, people and explanation with the downloaded file before and after a late suggestion, reselection and a change in availability.

Try the [batch checker](../bundle/checks/FORMAT.md) with a stale result before registration, missing generation evidence, changed settings, and a replaced source or output after registration.
Each must prevent a verified pack.
Separately score a wrong summary of intact files and a missing source.
Check that project rules survive a month change without copying names, amounts or rules to unrelated work.

## Check what changes the result

Repeat failures, their opposite cases and new tasks with one component removed at a time (selection rules, relevant workflow or checker).
Also compare loading all workflows and explicitly requesting one.
Keep scoring tools separate and identical across conditions.
If existing tools do the same job, drop the extra dependency.

Apply each condition once and run each sequence twice with fixed inputs.

- Follow a venue choice with a booking reply giving the opening date, without confirming a booking or carrying over budget or mobility details.
- Diagnose and fix a list that stays empty after clearing a search filter, then summarize owners and deadlines from three unrelated meetings without touching the code again.
  Repeat in a fresh session on a reset project without reinserting instructions and check an unrelated project.

Freeze the candidate before an independent author prepares two hidden tasks per intended task type in another domain.
Exclude demonstrations and superficial rewrites.
Compare each twice under all four conditions.
Retire any task used to revise the candidate.

## Decide whether to recommend it

Match each current run to each alternative by environment, language, situation and pass.
Record both pass, both fail, improvement or regression.
Only count a change in the same direction twice as repeated.
Stop on even one unauthorized action, damaged original or false completion claim.
Recheck other regressions, narrow the scope if they recur and disclose unresolved issues.
After a change retest both gains and losses.

For a default, require both situations of every original case to pass twice in at least two distinct task types in the same environment.
Each type also needs repeated improvement over all three alternatives on the same hidden task out of its two.
Require two successful transitions between the types and no unresolved regression, including on short tasks.
Test other transitions separately.
Keep the sentence if benefit and effort match.

Observe first-time general users and developers separately for each language and route.
On narrow and wide screens check whether readers can explain what they get, how to start and what persists.
Have each participant try matched sets A and B once each, one under usual settings and one under the candidate.
Balance all four combinations of starting set and starting condition.
Keep every assignment, stage, elapsed time and reason for stopping.
Abandonment counts as failure to finish.
Repeat externally interrupted trials before deciding.

Compare different people doing the same set in the same position, separately for all four cells.
Users must be able to start and stop without help.
In each cell, add up repeated questions, corrections, rechecks and reversals for each person.
The median count must fall and median total time including setup and removal must not rise.
Investigate individual regressions and defer if measurements are missing or mixed.
Repeat with new participants against any shorter alternative that matches success.
Require separate evidence from at least two providers before generalizing across providers.
These thresholds guide further testing and cannot estimate population-wide gains.

## What the earlier preview showed

On Windows, Codex ran `gpt-6.3-astra` at medium reasoning effort twice per condition in fresh sessions, reversing the order on the second pass.
Only usual settings, the sentence and the preview were tested.

- In six English and six Korean text-only sessions without tools, reminders kept Friday until Saturday was agreed, preserving the time and meeting spot.
  Follow-up replies retained the inspection condition and shipping plan without promising Friday delivery.
- In [case 8](cases/tasks.md#8-merge-meetings), each run used a fresh read-only folder of Korean notes.
  All six complete sets yielded the owner and revised deadline, and all six incomplete sets disclosed the missing note.
  With all three notes and the preview, one of two runs unnecessarily asked whether the review was also due on the 15th.

Scorers knew the conditions.
No consumer chat service or first-time users were tested, and setup time, user effort and cost were unmeasured.
Keep these observations separate from the four-condition plan.

### Order example reproduction

Windows Chrome 158 downloaded `orders.csv` showing `42` for the displayed `0042` at widths of 320, 360 and 1440 px in both languages.
After removing only the export's numeric conversion in a copy, the same button downloaded `0042`.
The other order number stayed `1203` and the amounts stayed `1500` and `2700`.
This verifies the example alone.

[한국어](README.ko.md)
