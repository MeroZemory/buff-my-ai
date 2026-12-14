# What would show the result is right?

For a check, diagnosis, fix, calculation or save, identify the requested target, version, inputs and observable result.
Use the relevant checks below with existing project tools.
Keep the response as short as requested.

## Diagnose or test behavior

1. Locate the user's actual build, settings, data, input method and event order.
   For diagnosis or confirmation, leave originals unchanged and isolate any test that would modify state.
   Reproduce the failure on the affected version and capture a working comparison.
   If a drag fails, a successful wheel test covers only the comparison.
2. Find the first point where the observed result diverges from the request.
   For asynchronous work, control the order of events.
   Record the visible selection, input revision, contents and reasoning at the moment of choice, then let another result arrive.
   Reopen what was saved and compare both contents and explanation with the original choice, even if IDs match.
3. If asked only why, give evidence and distinguish hypotheses from observations.
   When asked to fix, inspect existing edits, change only the cause within scope and rerun the failing sequence under the original conditions.
   Test the previously working path too.
   For selections, also check repeated choices and changed inputs that must invalidate a stale choice.
   Compare the final diff with the starting state.

Report the actual target tested and any remaining uncertainty.
If only a copy was accessible, identify its version and leave the live result unconfirmed.

## Reconcile records

Use code when available to compare identities, revisions, counts and values.
Count repeated delivery of the same event once, retain distinct transactions and apply actual reversals separately.
Investigate conflicting entries under one identifier before combining them.
Check units, signs, precision, rounding order and the rule effective for the requested period.
Test a value where old and new rules differ when a rule changes.
Preserve historical reproducibility and save recurring rules only in the authorized scope when requested.
Keep one-off data out of settings.

## Save and reopen

1. Prepare all related outputs and preserve prior versions for recovery within the authorized workspace.
   For a precise replacement, independently build the expected bytes from the original and the allowed span.
   Compare the entire saved file, including encoding, whitespace and line endings.
   For rewrites, reread conditions, actions and certainty against the source.
2. Immediately before each write, recheck source revisions and the target against the snapshot used for comparison.
   If anything changed, preserve the new edits and recompute before proceeding.
   Use conditional writes or a transaction where available.
3. Reopen each actual output and compare it with the intended result.
   Verify linked values, membership and order across files, including preserved edits.
   Render visual outputs in the intended viewer when available.
4. If the set fails partway, restore only your own writes where the current content still matches what you wrote and restoration is safe.
   Preserve intervening edits and the outstanding proposal.
   Identify what remains on disk and where to resume.
   On retry, inspect every target again before writing.

Claim completion only for results actually checked.
Keep unverified parts explicit when they matter.
