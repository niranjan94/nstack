---
name: test-audit
description: Audit a test suite and, after approval, cut it down to the tests that protect something, repair false guards, fill real gaps, and remove what keeps generating junk tests. Run only when the user explicitly invokes test-audit by name. Never start it from a general request to write, fix, review, or clean up tests.
argument-hint: "[path or package to limit the audit to]"
disable-model-invocation: true
---

# Test Audit

Cut the test suite down drastically to the tests that actually protect something, repair the ones that only look protective, fill the real gaps, and remove whatever keeps generating junk tests. A smaller suite that fails when production breaks is the target. Test count and coverage percentage are not.

If the user named a path or package, limit the audit to it. Otherwise cover the whole repository.

The work has two phases with a hard stop between them. Invoking this skill authorizes Phase 1 only.

## Principles

Apply these to every decision:

- A test earns its place only if it protects observable behavior, a security or data invariant, or an independent contract, at its strongest real boundary: HTTP/API, DB/storage, a real state machine, a real hook or component. Never keep a test just for coverage.
- Prefer compact, high-signal regression tests over fixture-heavy boilerplate.
- Never delete a security, auth/authz, data-integrity, protocol, or real regression test unless a stronger owner-boundary test already covers the exact same invariant. When in doubt, keep it and flag it.
- Every deleted duplicate must name the surviving test that covers it (file and test name).
- Tests are not a substitute for type-checking. Type-check, lint, and the full suite must all pass before any commit.

## Phase 1: Read-only audit

Change nothing in this phase.

### Baseline

Record the number of test files, test cases, and skipped/todo tests, the lines of test code, the suite runtime, and whether the suite, type-check, and lint currently pass. Save the output of the run so you can inspect it again without repeating it.

If anything already fails, put it at the top of the report and ask how to handle it, since Phase 2 cannot commit until all three pass.

### Audit

Audit every test file using parallel subagents. Partition the codebase by package or directory so that every test file is assigned to exactly one subagent. Give each one the principles above and the report groups below. Each must read the tests alongside the production code they call, and return findings with `file:line` evidence and a one-line reason each. Subagents only read: they do not edit files or run the test suite, because several suites running at once can overload the machine and distort the results.

Verify a sample of each subagent's findings yourself before reporting, and re-check everything proposed for deletion that touches security, auth, or data integrity.

Also inspect:

- Git history, for bug-fix commits that have no regression test.
- Data migrations, for any without an old-vs-new test.
- CI config, coverage config, and agent/AI config files (`AGENTS.md`, `CLAUDE.md`, rules files), for the causes of junk tests.

### Report

Give the user one report, grouped as follows.

1. **False guards to fix first.** Tests that look like real protections but cannot currently fail if production breaks:
   - Assertions gated behind `if (...)` branches that never execute.
   - Mocks stubbed to return the exact value being asserted.
   - Tests hitting removed or non-existent routes or methods that pass for the wrong reason, such as an accidental 404.
   - Harnesses that copy-paste production middleware or routing instead of importing the real production factory.
   - Hard-coded deny-lists that silently pass when new methods or routes are added.
2. **High-confidence deletes.** Whole files or blocks that cost maintenance without signal:
   - Flaky or retry-masked tests, and skipped/todo tests.
   - Tautological or mock-mirroring tests, and tests of fake apps or handlers defined inside the test file.
   - Tests of static constants, design tokens, style objects, echoed props, trivial string concatenation, copy, styling, or DOM structure.
   - Tests of framework or library behavior.
   - Private-helper unit tests already covered through their real caller.
   - Assertion-free tests, or weak `toBeDefined()` / `Array.isArray()` checks duplicated by stronger tests.
   - Duplicates of a test at another level (name the survivor).
   - Dead production code: any exported helper or function whose only caller is the test suite, to be deleted with its tests. In a published package, an export may have callers outside the repository, so flag it instead.
3. **Rewrites.** Brittle or hand-picked-example tests that guard something real and should become real integration tests or property-based tests.
4. **High-leverage consolidations.**
   - The same scenario covered in multiple files: pick one owner boundary.
   - Repetitive endpoint or validation tests that should be table-driven (`it.each` or equivalent).
   - Expensive setup (sign-up, seeding, server or app boot) repeated per test where a shared `beforeAll` fixture or helper works.
5. **Missing high-value tests.**
   - Property tests for invariants: round-trips, idempotency, ordering, conservation.
   - Regression tests for past bug-fix commits (cite the commit).
   - Old-vs-new tests for data migrations.
6. **Root causes.** What makes junk tests keep appearing: 100% coverage gates, CI retries, test-writing instructions in agent/AI configs, or anything else you find.
7. **Must-keep backbone.** A short summary of the suites pulling their weight, to be left untouched.

A flaky, retry-masked, or skipped test that guards something real belongs under Rewrites, not Deletes. The principle about security, auth, and data integrity outranks every item in the delete list.

End the report with projected before and after counts and anything you were unsure about. Then stop and wait for approval. The user may approve all of it or only some groups.

## Phase 2: Execution

Start only after the user approves, and do only the groups they approved.

Create a new branch. Work in small batches, in this order, with at least one reviewable commit per batch:

1. **Repair false guards.** Import real production factories, remove dead conditionals, and replace mirrored mocks with real boundaries. Prove that each repaired test works: break the production behavior it guards, confirm that the test fails, then restore it. If a repaired test reveals that production is actually broken, do not weaken the test. Stop and report it.
2. **Delete low-value tests** and the dead production code they unlocked. Before deleting, carry any useful edge case over to the stronger owner test. In the commit message, list each deleted duplicate with the test that still covers it.
3. **Rewrite** brittle and hand-picked-example tests as integration or property-based tests.
4. **Consolidate.** Share helpers and fixtures, table-drive repetitive cases, and fold tiny overlapping files together.
5. **Add the missing tests** from the report. Confirm that each new regression test fails against the pre-fix behavior where that is practical.
6. **Fix root causes.** Remove or replace 100% coverage gates, remove CI retries (fix or delete what they were masking), and strip instructions from agent/AI configs that push toward writing tests for coverage.
7. **Update `AGENTS.md` / `CLAUDE.md`** with concise rules, a dozen lines at most, so that unnecessary tests and false guards don't creep back in.

After every batch, run type-check, lint, and the full test suite. Do not commit until all three pass. Do not fix a failure by skipping, retrying, or loosening an assertion. Check that every deliberate break from step 1 has been restored before you commit.

### Pull request

Finally, open a draft PR. Use `file-pr` if it is available, and include:

- Before and after counts: test files, test cases, skipped tests, suite runtime, and lines of test code.
- A summary per batch, with the mapping from each deleted duplicate to its survivor.
- The false guards repaired, and how each was shown to catch a real break.
- Dead production code removed.
- Anything deliberately kept despite looking low-value, and why.
- Open questions for the user.
