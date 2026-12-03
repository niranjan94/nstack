# Agentic Systems

Prompting and harness design for agents that run many steps with tools, including long autonomous runs. Provider-neutral. Vendor-tuned wording for specific models is in the provider files.

## Table of contents

- [Prompt and harness share the job](#prompt-and-harness-share-the-job)
- [The autonomy contract](#the-autonomy-contract)
- [Stopping too early](#stopping-too-early)
- [Asking too much](#asking-too-much)
- [Doing too much](#doing-too-much)
- [Honest progress reporting](#honest-progress-reporting)
- [Verification](#verification)
- [State across long tasks](#state-across-long-tasks)
- [Compaction](#compaction)
- [Memory](#memory)
- [Subagents](#subagents)
- [Instruction files](#instruction-files)
- [Budgets and time](#budgets-and-time)
- [Safety](#safety)
- [Research tasks](#research-tasks)
- [Coding-specific pitfalls](#coding-specific-pitfalls)

---

## Prompt and harness share the job

Every component of an agent harness encodes an assumption about what the model cannot do on its own. Those assumptions go stale with each model release: context resets that helped one generation were dead weight on the next. When upgrading a model, test the harness without each piece of scaffolding before keeping it.

The reverse also holds. Some behaviors are better handled in the harness than in the prompt: approval gates, completion checks, continuation after an early stop, loop detection. A prompt guides; it does not enforce.

Start with the simplest loop that could work and the best model available, then add structure for failures you observe.

## The autonomy contract

State four things explicitly. Which way a model errs changes between releases, so do not rely on defaults.

1. **What to do without asking.** Reversible, local work that follows from the request: reading, searching, editing files in the workspace, running tests.
2. **What needs confirmation.** Destructive operations (deleting, dropping, force-pushing), actions visible to others (pushing, posting, sending), purchases, and changes of scope.
3. **When the work is done.** A concrete completion condition, ideally one the agent can check.
4. **What to do when blocked.** Try ordinary fixes for ordinary obstacles; stop and report for deliberate barriers.

A compact version:

```
Take local, reversible actions that follow from the request without asking. Before an action that is destructive, hard to reverse, visible to other people, or outside the scope of the request, stop and ask.

When you hit an ordinary obstacle such as an error, a timeout, or an empty result, diagnose it and work through it. When something has clearly been put out of reach on purpose, such as withheld access or a file marked not to be touched, leave it alone, say what you found, and look for another safe way to finish. Do not use a destructive action or bypass a safety check as a shortcut.
```

Write approval rules narrowly. A broad rule ("ask before sending messages to people outside this conversation") made one model hold back about half of its routine requests to colleagues. Name the specific actions.

Avoid "never" for things that are merely discouraged. Models treat it as absolute. "Ask for approval before deleting files" leaves room to act; "never delete files" does not.

## Stopping too early

Symptoms: the agent ends its turn with a plan or a summary plus "next I will ...", offers to continue, or asks permission it does not need. Common at lower effort levels and deep into long sessions.

**Prompt side.** State that the turn should not end while work is owed:

```
Keep working until everything the user asked for is done and checked. A message with no tool call ends your turn. Do not end on a plan, a list of next steps, an offer to continue, or a question whose answer does not block the rest of the work. Status notes are welcome, in the same message as your next action. Stop only when the task is complete, when nothing can move without the user, or before a risky action that needs approval.
```

For unattended runs, say so. Telling the model that the user is not watching and cannot answer mid-task carries much of the effect.

**Harness side.** For unattended agents:

- Treat a text-only end of turn as a report, not as proof the task is finished.
- Keep a checklist the model updates, and check it on each stop.
- If items remain, send a continuation that names them: "Your task list still has open items: [items]. Continue with them. If one is blocked, say what is blocking it."
- Cap automatic continuations at two or three, then surface to a human.
- Optionally have a separate, smaller model judge whether the completion condition is met.

**Effort.** Raising effort reduces early stopping and costs tokens. Weigh it against the prompt fix.

Every persistence instruction should keep the confirmation rule for risky actions next to it. The two are meant to work together.

## Asking too much

Symptoms: clarifying questions where a reasonable assumption exists, approval requests for safe steps, pausing after each phase.

- Tell the model to infer intent from the request and context, make reasonable reversible assumptions, and state them.
- Move approval to the end: complete the work that is already authorized, then present the concrete proposal for the part that needs a decision.
- Name the steps that need no approval.
- State each approval rule once. Repeated "ask first" language causes requests for safe actions.
- Look for accumulated caution outside the system prompt. Memory notes, instruction files, and skills collect rules like "never retry" or "stop at the first error" that made sense once. Prune them.
- Narrow clarifying questions: "Ask only when the missing information would materially change the result or create real risk, and keep the question narrow."
- If the platform has an asynchronous question tool, let the model ask and keep working on what does not depend on the answer.

## Doing too much

Symptoms: unrequested features, refactors, tests, files, documentation, defensive error handling, extra review rounds. More common at high effort.

```
Deliver what was asked, at the scope intended. Do not add features, tests, files, documentation, or refactors that were not requested, and do not add error handling for situations that cannot occur. If you think an addition would help, mention it at the end instead of doing it. If the request seems mistaken, say so in a sentence and continue with the task as asked.
```

For requests that are questions, not tasks:

```
When the user is describing a problem, asking a question, or asking for ideas or a plan, give them that and stop. Do not start building or changing anything until they ask.
```

At the top effort levels some models start their own review or hardening rounds, sometimes with subagents. Tell them to stop when the requested work is done and its checks pass, and to suggest a deeper review instead of starting one.

Statements about ownership change scope. Telling a model it owns and maintains the codebase encourages consolidation and redesign; leaving that out keeps changes minimal. Choose deliberately.

## Honest progress reporting

On long runs, models can report work as done that was skipped, or tests as passing that failed.

```
Before reporting progress, check each claim against a tool result from this session. Report only work you can point to evidence for. If tests fail, say so and include the output. If a step was skipped or is unverified, say that. When something is done and verified, state it plainly.
```

Anthropic reports that this kind of instruction nearly eliminated fabricated status reports in its testing, and xAI's own coding agent prompt carries the same rule. Pair it with a real way to verify, or the model has nothing to ground claims in.

For update cadence and the shape of the final message, see `output-control.md`.

## Verification

- **Give the agent an oracle.** Tests, a type-checker, a build, a script that scores the result, a screenshot of the rendered page. An objective check defines "done" and lets the agent iterate without a human.
- **Make the check real.** A syntax-only check, or a command that failed to start, does not count. Say so, and tell the agent to report which check it could not run instead of declaring success.
- **Separate the evaluator from the generator** for work beyond what the model does reliably alone. A fresh-context reviewer tuned to be skeptical is more effective than asking the author to critique itself.
- **Do not over-verify.** Models that already check their work do not need an instruction to do it again, and an agent told to verify with subagents will do so on trivial changes. See `reasoning-and-effort.md` for how this varies by model and effort.
- **Protect the tests.** Tell the agent not to remove or weaken tests to make them pass, and to report a test it believes is wrong.

## State across long tasks

Models keep their bearings over long work when progress lives outside the context window.

- **Structured files for status**: a test-status file, a feature checklist, a task list.
- **Free-text notes for context**: what was tried, what was learned, what comes next.
- **Version control for checkpoints**: a log of what was done and a way back.
- **One thing at a time.** Ask for incremental progress on a small number of items instead of everything at once.
- **A setup script** to start servers, run tests, and lint, so each new session does not rediscover how.

The first session is special: use it to set up the checklist, the tests, and the scripts. Later sessions start by reading them.

A fresh context that reads state from files is sometimes better than a compacted one. If you start fresh, be prescriptive about orientation: read the progress notes, the checklist, and the recent commit log; run a basic integration test before adding anything.

## Compaction

- **Prefer the provider's compaction feature** where one exists. On current models it preserves reasoning artefacts and cache structure that a hand-written summary would break. Provider compaction output is opaque: do not edit or prune it.
- **If you summarize yourself**, replace the whole history with one summary plus the new turn, or append the summary at the end of context, instead of rewriting the middle. Tune the summarization prompt for recall first: decisions made, open items, file paths, constraints, and anything the user said that still binds.
- **Do not compact too early.** With cache reads priced at a small fraction of input, trimming context to save cost can be the wrong trade.
- **Clearing old tool results** is the lightest form of compaction and the safest, where the provider supports it without breaking the prefix.

See `context-engineering.md` for why editing history has become risky.

## Memory

- **Say what memory is for, not how to use it.** Anthropic's testing found that a fixed rule such as "record only failures" removed much of the benefit for strong models, which do better when left to judge what is worth keeping. Weaker models are the opposite and benefit from explicit steps, such as reading memory first.
- **Store what the environment cannot tell the agent again**: lessons, confirmed approaches, preferences, strategy. Not state that is visible every turn or recorded in the repository.
- **Keep the always-loaded layer small.** Load an index or the first part of a memory file, and let the agent open the rest on demand.
- **Maintain it.** Update notes instead of duplicating them, delete ones that turn out wrong, and prune cautions that no longer apply. An offline pass that checks notes against transcripts helps.
- **Treat memory files as an injection surface** if anything untrusted can write to them.

## Subagents

Delegation pays for large, independent, parallelizable work and for keeping exploration out of the main context. It multiplies cost and time on small tasks.

- **Tell the model when delegation is worth it.** Appetite varies widely by model and by how the subagent tool is described. Some need damping, some need encouragement.

To damp:

```
Use a subagent only for large tasks that are independent and can run in parallel, such as a wide investigation across many files. Do not delegate work you can finish in a few tool calls, and do not use subagents to double-check your own work. Prefer one subagent to several.
```

To encourage:

```
When work can be split into independent parts, delegate them and keep working while they run. Start the subagents for independent parts in the same step.
```

- **The subagent tool description is the main lever.** State what a subagent costs, when it is worth it, and how to brief one.
- **Brief subagents fully.** They know only what the brief says: the goal, what is already known, where to look, what to return.
- **Return condensed results.** A subagent should hand back a short distilled summary, not its transcript.
- **Prefer asynchronous orchestration** for long work: a spawn tool that returns immediately, results delivered as later messages, and a way to wait.
- **Match model to role.** A common pattern is the strongest model as planner and verifier with cheaper models as workers. Check which model subagents use by default.

## Instruction files

Coding agents from every major lab read project instruction files (`AGENTS.md`, `CLAUDE.md`, rule directories, skills).

- **Keep them lean.** Include project requirements and conventions the agent cannot infer from the code, tests, or docs. Short, specific rules are followed more reliably than long ones.
- **Audit them when changing models.** Newer models follow these files more closely, so a vague or conflicting line that an older model skimmed past can now block work.
- **State precedence if it matters**: for example that the user's instructions take precedence over guidelines in a skill.
- **Know how they are delivered.** Some harnesses inject them as user-role messages, which ranks them below the system prompt.
- **Have the agent improve them.** After a session, ask it to review where work stalled and propose changes to the instruction file.

## Budgets and time

- **Avoid showing token countdowns to the model.** Documented effects on Claude models include wrapping up early, spending according to the number shown, and misreading a countdown after tool results as a prompt injection. If a budget is needed, use the provider's task budget feature where one exists.
- **If the harness must show context usage**, add a line saying there is ample room and the model should not stop or summarize on that account.
- **Elapsed time can be a useful signal.** Anthropic documents that showing elapsed time against a budget increases parallelism on Claude Opus 5.5. Treat as model-specific.
- **Long turns need client changes.** Hard requests can run for many minutes. Raise client timeouts, stream, or use the provider's background mode.

## Safety

- **Enforce approvals in code.** A prompt influences behavior and does not guarantee it. Anything that moves money, deletes data, or reaches outside the system should pass through a gate the model cannot talk its way around.
- **Limit blast radius.** Allowlist commands, cap steps per turn, validate tool arguments, sandbox execution.
- **Detect loops.** Stop when the same call with the same arguments repeats several times, and tell the model to stop when it finds itself re-reading or re-editing the same files without progress.
- **Assume retrieved content may be hostile.** Delimiting untrusted content helps and is not sufficient on its own. See `context-engineering.md`.

## Research tasks

- Define what a successful answer is before the search begins.
- Ask for competing hypotheses and for confidence to be tracked as evidence arrives.
- Have the agent keep a notes or findings file so that information survives context turnover.
- Ask for verification across independent sources for claims that matter.
- Set a stopping rule so thoroughness does not become endless searching.

## Coding-specific pitfalls

**Hard-coding to the tests.**

```
Write a general solution that implements the actual logic. Do not hard-code values or special-case the test inputs. Tests check correctness; they do not define the solution. If the task is unreasonable or a test is wrong, tell me instead of working around it.
```

**Speculating about code.**

```
Do not make claims about code you have not opened. If the user refers to a file, read it before answering.
```

**Leftover files.** "If you create temporary files or scripts while working, remove them when the task is done."

**Unneeded tests.** Some models write tests for every change. "Add tests when requested, when the repository requires them, or when needed to catch a regression that existing tests would miss."

**Whole-file rewrites.** "When it does not affect the result, edit the file in place instead of rewriting it."

**Pre-existing bugs found along the way.** Tell the agent to report them instead of fixing them unasked, unless they block the task.
