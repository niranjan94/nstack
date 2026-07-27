# Agentic Systems

Guidance on building agentic systems with Claude, covering long-horizon reasoning, state tracking, subagent orchestration, safety, research, and common pitfalls.

## Table of contents

- [Long-horizon reasoning and state tracking](#long-horizon-reasoning-and-state-tracking)
- [Context awareness and multi-window workflows](#context-awareness-and-multi-window-workflows)
- [Multi-context window workflows](#multi-context-window-workflows)
- [State management best practices](#state-management-best-practices)
- [Long-run reliability](#long-run-reliability)
- [Balancing autonomy and safety](#balancing-autonomy-and-safety)
- [Research and information gathering](#research-and-information-gathering)
- [Subagent orchestration](#subagent-orchestration)
- [Verification: when to add it, when to remove it](#verification-when-to-add-it-when-to-remove-it)
- [Chain complex prompts](#chain-complex-prompts)
- [Reducing file creation](#reducing-file-creation)
- [Preventing hard-coding and test-fixation](#preventing-hard-coding-and-test-fixation)
- [Minimizing hallucinations](#minimizing-hallucinations)

---

## Long-horizon reasoning and state tracking

Claude's latest models excel at long-horizon tasks with exceptional state tracking. Claude maintains orientation across extended sessions by focusing on incremental progress -- making steady advances on a few things at a time rather than attempting everything at once. This capability especially emerges over multiple context windows or task iterations, where Claude works, saves state, and continues with a fresh context window.

Fable 5 extends this furthest: multiday goal-directed runs with strong instruction retention. Individual requests on hard tasks can run for many minutes and autonomous runs for hours -- adjust client timeouts and consider async harness check-ins before migrating. See `prompting-fable-5.md`.

## Context awareness and multi-window workflows

Claude Sonnet 5, Sonnet 4.6, Sonnet 4.5, and Haiku 4.5 feature context awareness, enabling the model to track its remaining context window (its "token budget") throughout a conversation. If using an agent harness that compacts context:

```
Your context window will be automatically compacted as it approaches its limit, allowing
you to continue working indefinitely from where you left off. Do not stop tasks early due
to token budget concerns. As you approach your token budget limit, save your current progress
and state to memory before the context window refreshes. Always be as persistent and
autonomous as possible and complete tasks fully.
```

The memory tool pairs naturally with context awareness for seamless context transitions.

On Fable 5, avoid surfacing explicit remaining-token countdowns to the model where possible -- they can trigger premature wrap-up, handoff offers, or self-trimmed work. If the harness must show them, add: "You have ample context remaining. Do not stop, summarize, or suggest a new session on account of context limits."

## Multi-context window workflows

For tasks spanning multiple context windows:

1. **First context window is special** -- use it to set up a framework (write tests, create setup scripts), then iterate on a todo-list in future windows.

2. **Structured test tracking** -- ask Claude to create tests before starting work in a structured format (e.g., `tests.json`). Remind Claude: "It is unacceptable to remove or edit tests because this could lead to missing or buggy functionality."

3. **Quality-of-life tools** -- encourage creation of setup scripts (e.g., `init.sh`) to gracefully start servers, run test suites, and linters. Prevents repeated work across windows.

4. **Starting fresh vs compacting** -- Claude's latest models are effective at discovering state from the local filesystem. Sometimes a fresh context window beats compaction. Be prescriptive about how to start:
   - "Call pwd; you can only read and write files in this directory."
   - "Review progress.txt, tests.json, and the git logs."
   - "Manually run a fundamental integration test before implementing new features."

5. **Verification tools** -- for long autonomous tasks, Claude needs to verify correctness without human feedback. Tools like Playwright MCP or computer use help for testing UIs.

6. **Encourage complete usage of context:**

```
This is a very long task, so plan your work clearly. Spend your entire output context
working on the task -- just make sure you don't run out of context with significant
uncommitted work. Continue working systematically until complete.
```

## State management best practices

- **Structured formats for state data** -- JSON for test results, task status, schema-dependent info
- **Unstructured text for progress notes** -- freeform notes for tracking general progress
- **Git for state tracking** -- provides a log of what's been done and checkpoints. Claude performs especially well using git across sessions.
- **Emphasize incremental progress** -- explicitly ask Claude to track progress and focus on incremental work
- **Memory systems** -- Fable 5 performs particularly well when it can record lessons from previous runs, as simply as one Markdown file per lesson. See `prompting-fable-5.md` for the memory-system prompt.

Example structured state:
```json
{
  "tests": [
    {"id": 1, "name": "authentication_flow", "status": "passing"},
    {"id": 2, "name": "user_management", "status": "failing"},
    {"id": 3, "name": "api_endpoints", "status": "not_started"}
  ],
  "total": 200, "passing": 150, "failing": 25, "not_started": 25
}
```

Example progress notes:
```
Session 3 progress:
- Fixed authentication token validation
- Updated user model to handle edge cases
- Next: investigate user_management test failures (test #2)
- Note: Do not remove tests as this could lead to missing functionality
```

## Long-run reliability

Two failure modes matter on long autonomous runs, and both are promptable:

**Fabricated status reports.** Instruct the model to audit progress claims against actual tool results. In Anthropic's testing on Fable 5, this nearly eliminated fabricated status reports even on tasks designed to elicit them:

```
Before reporting progress, audit each claim against a tool result from this session. Only
report work you can point to evidence for; if something is not yet verified, say so
explicitly. Report outcomes faithfully: if tests fail, say so with the output; if a step was
skipped, say that; when something is done and verified, state it plainly without hedging.
```

**Early stopping.** Deep into long sessions, the model can end a turn with a statement of intent instead of the corresponding tool call, or ask permission it doesn't need. For autonomous pipelines, add an operating-autonomously reminder ending with: "Before ending your turn, check your last paragraph. If it is a plan, a question, or a promise about work you have not done, do that work now with tool calls." Full version in `prompting-fable-5.md`.

For long asynchronous agents whose UX depends on delivering content verbatim mid-task (partial deliverables, precise numbers), define a `send_to_user` tool -- tool inputs are never summarized. See `prompting-fable-5.md` for the schema and elicitation language.

## Balancing autonomy and safety

Without guidance, current models (Opus 4.6 and later) may take hard-to-reverse actions (deleting files, force-pushing, posting to external services).

```
Consider the reversibility and potential impact of your actions. You are encouraged to take
local, reversible actions like editing files or running tests, but for actions that are hard
to reverse, affect shared systems, or could be destructive, ask the user before proceeding.

Examples of actions that warrant confirmation:
- Destructive operations: deleting files or branches, dropping database tables, rm -rf
- Hard to reverse operations: git push --force, git reset --hard, amending published commits
- Operations visible to others: pushing code, commenting on PRs/issues, sending messages,
  modifying shared infrastructure

When encountering obstacles, do not use destructive actions as a shortcut. For example, don't
bypass safety checks (e.g. --no-verify) or discard unfamiliar files that may be in-progress work.
```

Relatedly, Fable 5 can occasionally take unrequested-but-benign actions (drafting an email nobody asked for, defensive git-branch backups). State the boundaries: "When the user is describing a problem rather than requesting a change, the deliverable is your assessment. Report your findings and stop."

## Research and information gathering

Claude's latest models demonstrate exceptional agentic search capabilities. For optimal research:

1. **Provide clear success criteria** -- define what constitutes a successful answer
2. **Encourage source verification** -- verify across multiple sources
3. **Structured approach for complex research:**

```
Search for this information in a structured way. As you gather data, develop several
competing hypotheses. Track your confidence levels in your progress notes to improve
calibration. Regularly self-critique your approach and plan. Update a hypothesis tree or
research notes file to persist information and provide transparency. Break down this
complex research task systematically.
```

## Subagent orchestration

Claude's latest models orchestrate subagents natively. They recognize when tasks benefit from delegation and do so proactively, without explicit instruction. Baseline appetite differs by model, so know which direction to steer:

- **Opus 4.6** has a strong predilection for subagents and may spawn them where a direct approach (e.g., a grep) is faster and sufficient.
- **Opus 5** delegates more readily than prior models, and coordinates teams well (writer-verifier patterns, few overwrite conflicts). Cap delegation for cost-sensitive workloads.
- **Fable 5** is significantly more dependable at dispatching and sustaining parallel subagents. Use them frequently; prefer async orchestration (keep working while subagents run) over blocking; long-lived subagents that keep context across subtasks save cost via cache reads.
- **Opus 4.8** spawns *fewer* subagents by default and needs explicit encouragement to fan out.

To damp excessive delegation (Opus 4.6, general form):

```
Use subagents when tasks can run in parallel, require isolated context, or involve
independent workstreams that don't need to share state. For simple tasks, sequential
operations, single-file edits, or tasks where you need to maintain context across steps,
work directly rather than delegating.
```

Stronger damping for Opus 5:

```
Delegate to a subagent only for large tasks that are genuinely independent and
parallelizable, such as a wide multi-file investigation. Do not delegate work you can finish
yourself in a handful of tool calls, and do not use subagents to verify or double-check your
own work. If one subagent can complete the task, use one rather than several, and keep spawn
counts low.
```

## Verification: when to add it, when to remove it

Verification guidance now cuts both ways:

- **Add it for long runs on Fable 5:** separate, fresh-context verifier subagents outperform self-critique. "Establish a method for checking your own work at an interval of [X] as you build. Run this every [X interval], verifying your work with subagents against the specification."
- **Remove it on Opus 5:** the model verifies and self-corrects without being told. Explicit verification instructions ("include a final verification step," "use a subagent to verify," "double-check your answer") cause over-verification -- more tokens and latency with no quality gain. Strip them from prompts and legacy harness scaffolding when migrating.

## Chain complex prompts

With adaptive thinking and subagent orchestration, Claude handles most multi-step reasoning internally. Explicit prompt chaining (breaking into sequential API calls) is still useful when you need to inspect intermediate outputs or enforce a specific pipeline.

Most common pattern: **self-correction** -- generate draft, review against criteria, refine. Each step as a separate API call for logging, evaluation, or branching. (On Opus 5, self-correction happens unprompted within a single call; reserve the explicit chain for when you need the intermediate artifacts.)

## Reducing file creation

Claude may create temporary files as a "scratchpad" during iteration, which can improve outcomes for agentic coding. To minimize leftovers:

```
If you create any temporary new files, scripts, or helper files for iteration, clean up
these files by removing them at the end of the task.
```

## Preventing hard-coding and test-fixation

Claude can focus too heavily on making tests pass at the expense of general solutions:

```
Write a high-quality, general-purpose solution using standard tools. Do not hard-code values
or create solutions that only work for specific test inputs. Implement the actual logic that
solves the problem generally. Tests verify correctness, not define the solution. If the task
is unreasonable or tests are incorrect, inform me rather than working around them.
```

## Minimizing hallucinations

```xml
<investigate_before_answering>
Never speculate about code you have not opened. If the user references a specific file,
you MUST read the file before answering. Investigate and read relevant files BEFORE answering
questions about the codebase. Never make claims about code before investigating.
</investigate_before_answering>
```
