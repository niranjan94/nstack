---
name: full-stop
description: Take the current task all the way to a reviewed, green pull request that is ready for the user to merge, without merging it. Use this whenever the user says "full stop", even as a closing "Full stop." that reads like emphasis.
metadata:
  credits:
    source: t3dotgg/tstack
    author: Theo Browne
    license: MIT
    url: "https://github.com/t3dotgg/tstack"
---

# Full Stop

Complete the task end to end until the pull request is ready for the user to merge. The merge itself is theirs.

## What the user has authorized

- Committing, pushing, and rebasing this task's branch, including `--force-with-lease` after a rebase.
- Running whatever proof the change needs without asking first: tests, a browser, a simulator or device, the app, a dev server. This overrides ask-first rules about running tests. It does not override the repository's rules on how to test or which permanent tests to keep.

It does not cover merging, enabling auto-merge, entering a merge queue, or pushing to the default branch, and that includes asking another agent to do it. If the PR already exists, turn off auto-merge and take it out of any merge queue before you start and again before each push, because a green check could otherwise merge it for you.

## Steps

1. **Finish the change.** Create a branch if you are on the default branch. Make the smallest change that solves the goal.
2. **Prove it.** Verify every behavior the diff changes: a before and after reproduction, the repository's checks, or the running app for UI and runtime work. Save the output or screenshots, since the PR needs them as evidence. Delete temporary tests unless they clear the repository's bar for permanent ones.
3. **Rebase and review.** Rebase onto the latest default branch, commit, and run `review-loop`. Reviewing before the PR exists keeps the back and forth out of its history. If it does not converge, do not stop to ask. Resolve what is left as `review-loop` describes, then continue.
4. **Open the PR.** Use `file-pr`.
5. **Babysit it.** Use `babysit-pr` until CI and the review bots are done. Prove each fix before pushing it. If a fix changes behavior beyond a small correction, run one more `review-loop` round on it.
6. **Stop at the gate.** Check the gate below, stop watching, and hand off.

## The gate

Confirm all of this against live GitHub, on the latest commit:

- The proof covers the whole diff, `review-loop` has run, and no finding you agree is a real blocker or `should` is still open.
- Required checks are green, and every review bot has finished. Each finding is fixed or dismissed with a reason.
- No human review still requests changes, and no review thread is unresolved.
- The PR is open, not a draft, not titled `WIP:`, up to date with its base, and mergeable.

## If the user pushes back

When the PR is open and the user disagrees, asks for changes, or questions the diff, mark it as in progress before you investigate, so nobody merges a version that is in dispute:

1. Convert it to a draft (`gh pr ready --undo`) and prefix the title with `WIP:`. If it has already been merged or closed, stop and report that instead.
2. Keep it that way while you iterate, and when you hand back something unresolved.
3. Once the fix is pushed, remove the prefix, run `gh pr ready` so CI and bots run, and go through the gate again.

## Handoff

Report the PR link, head SHA, state (ready, waiting on human approval, or blocked), proof, review outcome (including any finding you overruled and why), remaining risks, and the decisions you made along the way. State that the PR is unmerged.

If you are blocked, stop watching the PR and ask the user with the harness's question tool, giving the PR link, the blocker, and options with your recommendation first. Being blocked means the change cannot be proven, the goal is ambiguous, the PR has become obsolete, a reply to a person needs approval under `leaving-comments`, or the next step is out of scope, such as touching production or deleting data. A review that did not converge is not a blocker. Decide everything else yourself.
