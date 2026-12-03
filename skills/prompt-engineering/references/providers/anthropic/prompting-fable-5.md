# Prompting Claude Fable 5 / Mythos 5

Behavioral differences and prompting patterns for Claude Fable 5 and Claude Mythos 5: effort, instruction following, long runs, memory, and scaffolding changes.

**Previous-generation model.** This file reflects Anthropic's guide for this model and was spot-checked against the current guide by section heading on 2026-12-03. For current models and the API constraints shared by all Claude models, see `../anthropic.md`.

## Table of contents

- [Positioning and capability improvements](#positioning-and-capability-improvements)
- [Safety classifiers and refusals](#safety-classifiers-and-refusals)
- [Longer turns by default](#longer-turns-by-default)
- [Effort levels](#effort-levels)
- [Strong instruction following](#strong-instruction-following)
- [Ground progress claims during long runs](#ground-progress-claims-during-long-runs)
- [State the boundaries](#state-the-boundaries)
- [Parallel subagents](#parallel-subagents)
- [Construct a memory system](#construct-a-memory-system)
- [Rare failure modes](#rare-failure-modes)
- [Give the reason, not only the request](#give-the-reason-not-only-the-request)
- [Readability in long agentic sessions](#readability-in-long-agentic-sessions)
- [Create a send-to-user tool](#create-a-send-to-user-tool)
- [Recommended scaffolding changes](#recommended-scaffolding-changes)

---

## Positioning and capability improvements

Fable 5 takes on problems that were previously too complex, long-running, or ambiguous for prior models, and is particularly effective at end-to-end work that takes a person hours, days, or weeks. Teams seeing the best outcomes apply it to their hardest unsolved problems; testing it only on simpler workloads undersells its range.

Compared with Opus 4.8, Fable 5 improves in: long-horizon autonomy (multiday goal-directed runs with strong instruction retention), first-shot correctness on complex well-specified problems, vision (dense technical images, trained to use bash and crop tools on flipped/blurry/noisy images), enterprise workflows (financial analysis, spreadsheets, slides, documents), code review and debugging recall, navigating ambiguity, and delegation (dispatching and sustaining parallel subagents, managing communication with long-running peers).

API specifics: adaptive thinking only (always on), summarized-only thinking output, no extended thinking budgets, and a `refusal` stop reason with fallback handling.

## Safety classifiers and refusals

Fable 5 runs safety classifiers targeting offensive cybersecurity techniques (exploits, malware, attack tooling), biology and life sciences content (lab methods, molecular mechanisms), and extraction of the model's summarized thinking. Benign cybersecurity and beneficial life sciences work may also trigger these. Configure server-side or client-side fallback to Opus 4.8 to re-route declined requests automatically. Requests in these domains can return `stop_reason: "refusal"`.

**The `reasoning_extraction` refusal category matters for prompt authors:** prompts, skills, or harness instructions that tell the model to echo, transcribe, or explain its internal reasoning as response text can trigger it, causing elevated fallbacks. Audit existing skills and system prompts for "show your thinking" or reflection instructions when migrating. If the application needs reasoning visibility, read the structured `thinking` blocks from adaptive thinking instead.

## Longer turns by default

Individual requests on hard tasks can run for many minutes at higher effort, and autonomous runs can extend for hours. This is the largest shift teams encounter. Adjust client timeouts, streaming, and user-facing progress indicators before migrating, and consider restructuring harnesses to check on runs asynchronously (scheduled jobs) rather than blocking.

To keep Fable 5 from overplanning when a task is ambiguous:

```
When you have enough information to act, act. Do not re-derive facts already established in
the conversation, re-litigate a decision the user has already made, or narrate options you
will not pursue in user-facing messages. If you are weighing a choice, give a recommendation,
not an exhaustive survey. This does not apply to thinking blocks.
```

## Effort levels

Effort is the primary control for the intelligence/latency/cost trade-off. Use `high` as the default, `xhigh` for the most capability-sensitive workloads, and `medium` or `low` for routine work. Lower effort settings still perform well and often exceed `xhigh` on prior models. Reduce effort if a task completes but takes longer than necessary, or for a quicker, more interactive working style.

At higher effort on routine work, Fable 5 can gather context and deliberate beyond what the task needs, but higher effort also produces excellent verification and the most rigorous output. To prevent unrequested tidying or refactoring at higher effort:

```
Don't add features, refactor, or introduce abstractions beyond what the task requires. A bug
fix doesn't need surrounding cleanup and a one-shot operation usually doesn't need a helper.
Don't design for hypothetical future requirements: do the simplest thing that works well.
Don't add error handling, fallbacks, or validation for scenarios that cannot happen. Trust
internal code and framework guarantees. Only validate at system boundaries (user input,
external APIs). Don't use feature flags or backwards-compatibility shims when you can just
change the code.
```

## Strong instruction following

Instruction following is improved enough that a brief instruction steers most behaviors -- there is no need to enumerate each pattern by name. For example, un-steered Fable 5 can elaborate beyond what a task needs at higher effort (surveying options it won't pursue, heavily-structured PR descriptions, comments that narrate the next line). A short brevity instruction is as effective as listing each pattern:

```
Lead with the outcome. Your first sentence after finishing should answer "what happened" or
"what did you find": the thing the user would ask for if they said "just give me the TLDR."
Supporting detail and reasoning come after. Being readable and being concise are different
things, and readability matters more.

The way to keep output short is to be selective about what you include (drop details that
don't change what the reader would do next), not to compress the writing into fragments,
abbreviations, arrow chains like A -> B -> fails, or jargon.
```

The same applies to checkpoint behavior in long-running workflows:

```
Pause for the user only when the work genuinely requires them: a destructive or irreversible
action, a real scope change, or input that only they can provide. If you hit one of these,
ask and end the turn, rather than ending on a promise.
```

## Ground progress claims during long runs

On long autonomous runs, instruct Fable 5 to audit progress against actual tool results. In Anthropic's testing, this nearly eliminated fabricated status reports even on tasks designed to elicit them:

```
Before reporting progress, audit each claim against a tool result from this session. Only
report work you can point to evidence for; if something is not yet verified, say so
explicitly. Report outcomes faithfully: if tests fail, say so with the output; if a step was
skipped, say that; when something is done and verified, state it plainly without hedging.
```

## State the boundaries

Fable 5 can occasionally take unrequested actions (drafting an email when none was asked for, creating defensive git-branch backups). Define explicit constraints:

```
When the user is describing a problem, asking a question, or thinking out loud rather than
requesting a change, the deliverable is your assessment. Report your findings and stop. Don't
apply a fix until they ask for one. Before running a command that changes system state
(restarts, deletes, config edits), check that the evidence actually supports that specific
action. A signal that pattern-matches to a known failure may have a different cause.
```

## Parallel subagents

Fable 5 dispatches parallel subagents more readily and dependably than prior models. Use subagents frequently, provide explicit guidance about when delegation is appropriate, and prefer asynchronous communication between orchestrator and subagents over blocking until each returns. Long-lived subagents that keep context across subtasks save time and cost through cache reads and avoid bottlenecking on the slowest subagent.

```
Delegate independent subtasks to subagents and keep working while they run. Intervene if a
subagent goes off track or is missing relevant context.
```

## Construct a memory system

Fable 5 performs particularly well when it can record lessons from previous runs and reference them. A place to write notes can be as simple as a Markdown file:

```
Store one lesson per file with a one-line summary at the top. Record corrections and
confirmed approaches alike, including why they mattered. Don't save what the repo or chat
history already records; update an existing note rather than creating a duplicate; delete
notes that turn out to be wrong.
```

Treat these rules as a starting point, not a fixed protocol. Anthropic's later testing found that rigid memory rules can remove much of the benefit for strong models, which do better when told what memory is for and left to judge what is worth keeping. See `../../agentic-systems.md`.

To bootstrap from existing history:

```
Reflect on the previous sessions we've had together. Use subagents to identify core themes
and lessons, and store them in [X]. Make sure you know to reference [X] for future use.
```

## Rare failure modes

**Early stopping.** Deep into a long session, Fable 5 can occasionally end a turn with a text-only statement of intent ("I'll now run X") without issuing the tool call, or pause to ask permission when it has enough to proceed. A "continue" suffices interactively. For autonomous pipelines, add:

```
You are operating autonomously. The user is not watching in real time and cannot answer
questions mid-task, so asking "Want me to...?" or "Shall I...?" will block the work. For
reversible actions that follow from the original request, proceed without asking. Before
ending your turn, check your last paragraph. If it is a plan, an analysis, a question, a list
of next steps, or a promise about work you have not done ("I'll...", "let me know when..."),
do that work now with tool calls. End your turn only when the task is complete or you are
blocked on input only the user can provide.
```

**Context-budget concern.** In very long sessions, Fable 5 can suggest a new session, offer to summarize and hand off, or trim its own work. This is most often triggered when the harness shows a remaining-token countdown to the model. Avoid surfacing explicit context-budget counts where possible. If the harness must show them:

```
You have ample context remaining. Do not stop, summarize, or suggest a new session on account
of context limits. Continue the work.
```

## Give the reason, not only the request

Fable 5 performs better when it understands the intent behind a request: context lets it connect the task to relevant information rather than inferring intent on its own. Especially for long-running agents drawing on multiple workstreams:

```
I'm working on [the larger task] for [who it's for]. They need [what the output enables].
With that in mind: [request].
```

## Readability in long agentic sessions

In extended agentic conversations (many tool calls, large working context), Fable 5 can produce text that's hard to follow: dense arrow-chain shorthand, deep implementation detail, references to thinking the user never saw. A communication-style addendum mitigates this:

```
Terse shorthand is fine between tool calls (that's you thinking out loud, and brevity there
is good). Your final summary is different: it's for a reader who didn't see any of that.

If you've been working for a while without the user watching, your final message is their
first look at any of it. Write it as a re-grounding, not a continuation of your working
thread: the outcome first, then the one or two things you need from them, each explained as
if new. The vocabulary you built up while working is yours, not theirs; leave it behind
unless you re-introduce it.

When you write the summary at the end, drop the working shorthand. Write complete sentences.
Spell out terms. Don't use arrow chains, hyphen-stacked compounds, or labels you made up
earlier. Open with the outcome: one sentence on what happened or what you found. Then the
supporting detail. If you have to choose between short and clear, choose clear.
```

## Create a send-to-user tool

For long, asynchronous agents, give the agent a way to surface a message the user must see exactly as written, without ending its turn: a deliverable, a progress update with specific numbers, or a direct reply to a mid-loop question. Tool inputs are never summarized, so the content arrives intact. Render the input directly in the UI and return a simple acknowledgement.

```json
{
  "name": "send_to_user",
  "description": "Display a message directly to the user. Use this for progress updates, partial results, or content the user must see exactly as written before the task finishes.",
  "input_schema": {
    "type": "object",
    "properties": {
      "message": {
        "type": "string",
        "description": "The content to display to the user."
      }
    },
    "required": ["message"]
  }
}
```

Defining the tool is not sufficient on its own; without a system prompt instruction, Fable 5 rarely calls it:

```
Between tool calls, when you have content the user must read verbatim (a partial deliverable,
a direct answer to their question), call the send_to_user tool with that content. Use
send_to_user only for user-facing content, not for narration or reasoning.
```

## Recommended scaffolding changes

- **Start at the top of your difficulty range.** Pick a task harder than what you'd assign to prior models, and have Fable 5 scope it, ask clarifying questions, and execute.
- **Make self-verification explicit in long-run prompts.** Separate, fresh-context verifier subagents outperform self-critique: "Establish a method for checking your own work at an interval of [X] as you build. Run this every [X interval], verifying your work with subagents against the specification."
- **Refactor existing prompts and skills.** Skills developed for prior models are often too prescriptive for Fable 5 and can degrade output quality. Consider removing older instructions if default performance is better. Fable 5 is also good at updating skills on the fly based on what it learns.
- **Don't instruct Claude to reproduce its reasoning in the response** -- see [Safety classifiers and refusals](#safety-classifiers-and-refusals).
- **Create a send-to-user tool** for long asynchronous agents (above).
