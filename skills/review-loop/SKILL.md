---
name: review-loop
description: Have a second model review the current change in a bounded loop until its real findings are settled, using Gemini Neon for simple changes and GPT Sol for complex or risky ones. Use this when the user says "review loop", "sol loop", or "neon loop", or asks for a second-model review of a change, and when full-stop or full-send reaches its review step.
metadata:
  credits:
    source: t3dotgg/tstack
    author: Theo Browne
    license: MIT
    url: "https://github.com/t3dotgg/tstack"
---

# Review Loop

Have a second model review the change, fix what it gets right, and push back on what it gets wrong. A model from another provider catches mistakes that the author's model tends to repeat when it reviews itself.

The goal is a correct change of about the same size, not an `APPROVE`. A model asked to find problems will often keep finding them, so the loop may never reach a clean verdict. What decides the outcome is whether any real finding is still open. If review fixes start to grow the diff meaningfully, stop and check with the user, or under `full-stop` or `full-send`, cut back to the smallest fixes that resolve the real findings.

## Reviewer

Pick the reviewer from the diff, not from how hard the task felt:

| Reviewer | Use it when |
| --- | --- |
| Gemini Neon | The change is contained: one area of the code, logic that can be followed in one read, and easy to revert |
| GPT Sol | The change touches security, auth, permissions, money, data loss, migrations, concurrency, or a public API, or it spans several modules or has intricate logic |

Size alone does not decide it. A 400-line rename is simple, and a 5-line change to a lock is not. When unsure, use Sol. If the user names a model ("sol loop", "neon loop"), use that one.

Use the latest version of the chosen model at high reasoning effort, and set the effort explicitly because defaults can be low. Run one reviewer at a time and keep the same one across rounds, with one exception: move from Neon to Sol if the review shows that the change is riskier than it looked.

- **In T3 Code:** `delegate_task` with `role: "review"`, after `orchestrator_capabilities` to find the model.
- **Elsewhere, or if T3 Code cannot reach the model:** a native subagent on that model, or its CLI in a read-only mode, run from the repository: `codex exec --sandbox read-only -m <model> -c model_reasoning_effort=high` for Sol, `agy --mode plan --model <model> -p "<brief>"` for Neon (`agy models` lists the IDs, which include the effort).

If Neon is unavailable, use Sol and say so. If Sol is unavailable for a change that needs it, let the user choose instead of downgrading. Never stand in as the reviewer yourself, and if you are running on the chosen model, use the other one, since a different set of eyes is the whole point.

## Budget

Run up to 3 rounds, or up to 5 when the change touches security, auth, permissions, money, data loss, migrations, or concurrency, or when the user asks for more. These are limits, not targets. Stop early once the reviewer approves, a round finds only nits, or a round only repeats findings you already answered without adding evidence. Do not add rounds or change code you believe is correct just to get an approval.

## 1. Scope

Check `git status --short` and keep unrelated changes out of scope. If they overlap with this change, ask. After `git fetch origin`, the base is `git merge-base HEAD origin/<base-branch>`, or `HEAD` when only uncommitted work is under review. Run the relevant checks first, so that the reviewer does not spend a round on what a linter would have caught.

## 2. Brief

The reviewer starts with no context, so send all of this:

```
Review only. Do not edit, commit, push, comment on PRs, or start subagents.
Repo: <absolute path>
Base: <sha> (use `git diff <base> [-- <paths>]`, plus untracked files from `git status --short`)
Intent: <1-2 sentences>
Out of scope: <scope>
Checks: <results, noting any that are missing or already failing>

Read the surrounding code. Find real bugs, broken callers, and mismatches with the intent.
Skip style unless it hides a bug. Favor the smallest change.
Flag unneeded code, guards, and low-value tests, and say whether to delete, trim, or fold them.
Ask for a test only if you can name the realistic regression and why existing checks miss it.

Severity: blocker (the intent is broken), should (a real bug that callers will hit), nit (everything else).
Reply format:
VERDICT: APPROVE or CHANGES
S1 [blocker|should|nit] <file>:<line> <issue>. Fix: <suggestion>
```

## 3. Handle the findings

Verify each finding and its severity against the code yourself. Rare edge cases and bare "add a test" requests are nits, whatever their label.

- **Agree:** make the smallest fix and prove that it works. Prefer deleting or narrowing code to adding helpers, caches, or options.
- **Disagree:** answer with evidence, such as `file:line`, a test, or output.
- **Nit or out of scope:** decline in one line and note it as a possible follow-up.

Then rerun the checks and compare `git diff --shortstat <base>` with the size you started from.

## 4. Later rounds

Run another round only if a blocker or `should` is still open, if the reviewer has not yet answered your evidence on a disputed one, or if behavior changed since the last review. Edits to docs, comments, or formatting do not need one.

Send the original brief, what you fixed or disputed with the evidence, and the diff since the last round. Ask the reviewer to check only the open findings and the changed code, and to mark each earlier ID as `resolved` or `still open: <reason>`.

## 5. Finish

Judge the outcome from the findings on the current diff, whatever the last verdict line says:

- **Approved:** the reviewer approved, or found only nits.
- **Settled:** the reviewer did not approve, but every blocker and `should` is either fixed and proven, or disproved with evidence that the reviewer saw and did not counter with anything new. A fix made after the last round counts if it is small and a check proves it. This passes the review, the same as an approval.
- **Unsettled:** a real blocker or `should` is still open, a larger fix has not been reviewed, or a dispute comes down to judgment instead of evidence. A disputed blocker on a change that qualifies for 5 rounds because of its risk also lands here, since you should not overrule the reviewer alone on those. Summarize both sides in 2-3 lines each and let the user decide, unless `full-stop` or `full-send` is running.

Running out of rounds is not an outcome in itself. Sort what is left into one of these three.

Under `full-stop` or `full-send`, the user has delegated these decisions, so do not stop to ask because the loop did not converge. Resolve an unsettled review yourself and continue:

- **A finding you agree is real:** fix it and prove the fix, even if the rounds have run out. Never ship a known blocker or `should` as a disagreement.
- **A larger fix nobody has reviewed:** prove it as thoroughly as the original change.
- **A dispute:** recheck it against the code with fresh eyes, then decide. If you still cannot tell who is right, take the reviewer's fix when it is small and safe, and otherwise keep the version that is easier to revert.

Report each of these calls with both sides, so the user can revisit it.

Do not push during the loop. Push afterwards only if the user or the calling skill asked for it.

Report the outcome, rounds, model used and why it was picked, diff size before and after, what changed, and which findings you declined. If it settled without approval, say so plainly and list each disputed finding with the evidence against it. Keep this in the conversation. The PR does not need to mention the review.
