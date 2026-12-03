# Prompting Claude Sonnet 5.5

Behavior and vendor-recommended prompt text for Claude Sonnet 5.5. Verified 2026-12-03 against Anthropic's per-model guide. For API constraints shared by all Claude models, see `../anthropic.md`.

## Table of contents

- [Effort](#effort)
- [Initiative and scope](#initiative-and-scope)
- [Running without up-front thinking](#running-without-up-front-thinking)
- [Reasoning tasks with JSON output](#reasoning-tasks-with-json-output)
- [Progress updates](#progress-updates)
- [Search in chat](#search-in-chat)
- [Mid-turn user messages](#mid-turn-user-messages)
- [Verification on coding tasks](#verification-on-coding-tasks)
- [Tool-call handling](#tool-call-handling)
- [Visual inputs](#visual-inputs)
- [Refusals](#refusals)

---

## Effort

Default is `high`. Levels were recalibrated against Sonnet 5, so re-run the sweep. Use `medium` for agentic and well-specified work, and `medium` or `low` for chat.

Asking the model in the system prompt to think less does not reliably reduce its thinking. Lower effort.

## Initiative and scope

Behavior depends on effort. At `low` and `medium` the model checks in early. At higher effort it does more than asked.

The first paragraph addresses early check-ins; the second alone limits unrequested additions:

```text
Keep working until everything the user asked for is done, and only stop to ask when you can't go on without the user or before a risky step.

When the work the user asked for is done and checked, stop and report. Don't add features, tests, files, docs, or refactors that weren't asked for. If you think one would help, mention it at the end instead of doing it.
```

At `xhigh` and `max` it starts its own review rounds, sometimes with subagents:

```text
When the work the user asked for is done and its checks pass, stop and report. Don't start extra rounds of review or hardening on your own, and don't launch reviewer subagents unless the user asked for a review. If you think a deeper review is worth doing, say so at the end.
```

Anthropic measured this cutting session cost by about a third with no change in quality.

For open-ended requests:

```text
When the user asks for ideas, options, or a plan, give them that and stop. Don't start building or changing anything until they say to go ahead.
```

## Running without up-front thinking

Sonnet 5.5 replaces `thinking: disabled` with `between_tools`, which turns off up-front thinking at `high` effort or below. It takes no other thinking fields and blocks per-message effort changes.

- With `between_tools`, remove any instruction that tells the model not to think. Such instructions make it more likely to write internal XML tags into its visible output.
- Without tools, `between_tools` means no thinking at all. Use adaptive thinking for reasoning tasks.

## Reasoning tasks with JSON output

With structured outputs the model can only reason in thinking, and it often skips thinking at `low` and `medium`. Add at the end of the system prompt:

```text
Think the problem through before you answer.
```

Or use `xhigh`.

- Treat any response with `stop_reason: "max_tokens"` as failed, even if the JSON parses.
- Without structured outputs, parse the last JSON value in the response. Do not take everything from the first `{` to the last `}`.
- Splitting into two requests worked but at very high cost and latency.

## Progress updates

Same mechanics as Opus 5.5: notes longer than a sentence or two arrive as thinking blocks, so set `display: "updates"` first.

- Remove older instructions such as "hold all findings for the final response".
- Do not append frequent harness text after tool results. The model can treat it as a possible prompt injection.

## Search in chat

Remove discouraging language ("only use tools when strictly necessary", "minimize tool calls"), then add:

```text
Use the search tool to check specifics that may have changed since your training, such as what is allowed, required, or charged, even when you feel confident. For researched work such as a report or a comparison, gather current sources rather than writing from your training knowledge.
```

## Mid-turn user messages

Mid-turn user messages can be misread as injection. Rules:

- Never put user text inside a `tool_result` block.
- Deliver mid-turn user input as a text block after the last `tool_result` in the same user message.
- Keep harness notices in a separate mid-conversation system message.
- In interactive sessions, do not add a token or budget countdown after tool results.

## Verification on coding tasks

At `low` effort the model can report a change as done without exercising it. The same text is recommended for Haiku 5.5:

```text
When you change code that can be run, built, or type-checked, run a real check that exercises the change before reporting it done: the project's tests, type-checker, or build, or the changed command itself. A syntax-only check, or a check command that failed to start, does not count; if all that is missing is the project's declared dependencies, install them with its own package manager and lockfile (for example, npm install or pip install -r requirements.txt), never through sudo or the system package manager, unless told not to. Only if no real check can run here, say which one you did not run and why instead of reporting the change as done.
```

## Tool-call handling

The model occasionally calls a declared tool by a name that differs only in letter case, such as `bash` for `Bash`. Accept unambiguous matches, or return an error result that names the exact expected tool.

## Visual inputs

For charts, adding tools helps more than raising effort.

## Refusals

Server-side fallback retries only the `cyber` and `frontier_llm` categories, on Sonnet 5. See `../anthropic.md` for the full picture.
