# Prompting Claude Fable 5.2 / Mythos 5.2

Behavior and vendor-recommended prompt text for Claude Fable 5.2 and Mythos 5.2, with a section on what differs for Fable 5.1. Verified 2026-12-03 against Anthropic's per-model guides. For API constraints shared by all Claude models, see `../anthropic.md`.

## Table of contents

- [Before changing anything](#before-changing-anything)
- [Effort and thinking](#effort-and-thinking)
- [Finishing long tasks](#finishing-long-tasks)
- [Approvals](#approvals)
- [Code ownership](#code-ownership)
- [Progress updates](#progress-updates)
- [Subagents](#subagents)
- [Caution that accumulates](#caution-that-accumulates)
- [Scaffolding to remove or retest](#scaffolding-to-remove-or-retest)
- [Final reports](#final-reports)
- [Suggested migration order](#suggested-migration-order)
- [Fable 5.1 differences](#fable-51-differences)

---

## Before changing anything

Fable 5.2 enforces the conversation prefix: an edit to earlier messages, `system`, or `tools` in a live conversation is a hard 400. Make every prompt and tool-description change in new conversations only.

## Effort and thinking

- Start at `high`. Most of the capability gain is there. `low` scored close to what Fable 5.1 did at higher effort. Use `xhigh` only where you have measured a gain, and `max` to find the ceiling.
- Thinking cannot be prompted down. In Anthropic's testing, an instruction to answer directly without deliberating did not stop the model from thinking at `medium` and above. At `high` and above it thinks before almost every reply. Lower effort instead.
- Effort has little effect on the length of replies. Use prompting for length and tone.
- A small `max_tokens` can leave no room for text after thinking.

## Finishing long tasks

Fable 5.2 can stop early on long tasks, more often at `low` and `medium`. Anthropic's recommended block:

```text
# Finishing work
Please avoid stopping while you still owe work the user asked for. Be persistent and do not stop unless needed.

While status notes are welcome, as is clarifying with the user on open decisions, carry on with work that does not depend on the user's answer without unnecessary stops.

If you notice yourself inviting the user to redirect you or offering to wait, instead proceed on the next part of the task. You may meet ordinary obstacles like errors, timeouts, locked files, empty results or failing tools. Diagnose them first, and when they are not real blockers, work through them with the access you have (wait and retry, fix the request, use another tool or source) rather than stopping unnecessarily.

If someone clearly decided something is a hard blocker, such as a file marked not to be touched, access that was intentionally withheld, or a safety guardrail, leave it alone, say plainly what you found, and look for another safe way to finish the task. Stopping before the task is complete is very rarely merited, as in when the task can't move forward without user input, or where the blocker is deliberate and should not be worked past. This does not override the need for confirmation on risky or destructive actions.
```

Measured effect: about half as many sessions ended with unfinished work, and output tokens rose by about 30 percent.

## Approvals

- Say exactly what is approved. "Yes, run the migration on the staging database" instead of "continue".
- Write approval rules specifically. A rule covering "sending messages to people outside this conversation" made the model hold back about half of its routine requests to colleagues and other teams.

## Code ownership

Without a statement of ownership, the model adds to existing structure even when that duplicates code. One sentence changes this:

```text
You are the owner and long-term maintainer of this codebase, and its design is up to you.
```

Effect: consolidation in about 75 percent of runs with the sentence, under 10 percent without, at 70 to 80 percent more output tokens and with unrequested changes. A scope-limiting rule does not cancel it. Leave it out when the user owns the code and wants minimal change.

## Progress updates

Fable 5.2 is quiet during long tool runs. Check `thinking.display: "updates"` first, since updates arrive as thinking blocks that are empty by default.

Harness reminder, sent as a turn-scoped system message after a stretch of silent tool steps:

```text
The user hasn't heard from you in a while: say in a few words what you're doing, then continue.
```

System prompt version:

```text
Before you start, say in a line what you're about to do; brief updates while you work help the user follow along. Close with a short recap that stands on its own (what you found, what you did, and what's next), so a reader who only sees the last message has the full picture.
```

Fallback when mid-conversation system messages are unavailable:

```text
Every few tool calls, give the user a one-line update on where things stand.
```

## Subagents

Delegation depends on the harness and the task. With a minimal subagent tool the model rarely delegated. At `xhigh` and `max` it used subagents to review its own work, which Fable 5.1 did not do.

The lever is the subagent tool description: state what a subagent adds to the cost of a session, say when delegation is worth it and when it is not, and tell the model how to brief a subagent it starts. Anthropic gives no verbatim description.

Fable 5.2 works well as planner and orchestrator for other models. Check which model your subagents use by default.

## Caution that accumulates

Memory, notes, and instruction files collect cautions over time, and the model follows them.

- Delete stale notes such as "never retry".
- Name the steps that need no approval.
- Narrow stopping conditions such as "stop and review at the first error".
- The model treats an instruction containing "never" as absolute. Write "ask for approval before deleting files" instead of "never delete files".

## Scaffolding to remove or retest

- Standing instructions to delegate.
- A token budget shown in the prompt. Removing a large budget lowered cost with equivalent performance.
- Harness code that edits earlier turns.
- The Opus 5.5 "treat that answer as done" lines. On Fable 5.2 they made the model far less likely to point out mistakes in its earlier answers.
- Instructions to think less.
- Hard style limits such as "one instruction per sentence, in 20 words or fewer". They make prose choppy.
- Accumulated cautions.

## Final reports

```text
# Communicating clearly
Write for an intelligent but low-context reader. The person reading has not seen your tool calls, your reasoning or the files you opened, and may be switching in from other work. Messages should generally be self-contained: the reader should understand what you mean without having to dig for other context. Put the key points in the first few sentences. Practice progressive disclosure in your sentence order, and do not use undefined references and ideas in line 1 that won't make sense until the reader reaches line 12.

Use plain words, and write in clear, understandable full sentences. Do not use a term or abbreviation that you made up during the work. Say what the thing is in a way any reader would understand. Write mostly in the style of ASD-STE100 Simplified Technical English: short sentences, one idea per sentence, active voice, and consistently using the same word for the same thing. Use a paragraph of flowing prose where ideas connect, and keep bullets for lists of separate items. Leave out unnecessary details unless the reader asks and practice concision, but do ensure that your messages have the key context. Aim to make your user-facing text as human-readable and clear as possible.
```

## Suggested migration order

1. Set `effort` to `high` explicitly, and also run `medium` and `xhigh`.
2. Audit carried-over prompts, skills, memory, and harness text.
3. Run your longest agentic tasks and note the failure modes.
4. Add fixes one at a time, measuring each one's effect and token cost.

## Fable 5.1 differences

Existing Fable 5 prompts should work on Fable 5.1 without changes. Where 5.1 differs from 5.2 or needs its own handling:

- **Fewer progress updates** than Fable 5. Audit for lines that suppress updates, then add the opening-line and recap instruction above.
- **Hidden tool output.** If the UI hides tool output, tell the model in a turn-scoped system message that only it sees the command's output and that anything the user needs must go in the reply.
- **Tool-call batching.** Fable 5.1 under-batches in agent loops. Send after each round of tool results: "First privately list what you need next; then request every item that doesn't depend on another's result in this one response."
- **Search at low effort.** It under-searches at `low`. Ask it to verify names from fast-moving areas.
- **Formatting in chat.** It formats less than earlier models. Remove anti-formatting language, or replace it with: "Use lists and bullet points when asked to, or when the content is multifaceted enough that they help with clarity. If the person explicitly requests minimal formatting, always format your responses without bullet points, headers, lists, or bold emphasis, as requested. In conversational, personal, or emotional exchanges, keep to plain prose."
- **Writing density.** "Please remove all mannered prose." is the short form of Anthropic's instruction.
- **Quoting retrieved sources.** Fix with one complete example of a correct response, including a rationale.
- **Targeted edits.** "The number of tokens used to edit files is best minimized, all else being equal. Therefore, when it will not affect the end result, try to surgically edit a file rather than rewrite the entire thing."
- **Unattended runs.** A block that opens by telling the model it is operating autonomously and the user is not watching. Anthropic notes that the opening sentence carries much of the effect.
- **Long outputs at `xhigh` and `max`.** Tell the model that reasoning and reply share one `max_tokens` limit.
- **Async subagents.** Have the spawn tool return immediately, deliver results in a later user message, and provide a separate wait tool.
- **Prefix checks** may or may not return 400 on 5.1; treat history as append-only anyway.
