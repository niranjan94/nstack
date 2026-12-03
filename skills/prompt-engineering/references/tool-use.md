# Tool Use

How to define tools and prompt models to use them well. Provider-neutral. For tool choice modes and schema strictness per provider, see `provider-matrix.md`.

## Table of contents

- [Writing tool definitions](#writing-tool-definitions)
- [Where tool guidance belongs](#where-tool-guidance-belongs)
- [Declare tools through the API](#declare-tools-through-the-api)
- [How many tools](#how-many-tools)
- [Action or advice](#action-or-advice)
- [Tools not being used, or used too much](#tools-not-being-used-or-used-too-much)
- [Parallel tool calls](#parallel-tool-calls)
- [Text before tool calls](#text-before-tool-calls)
- [Tool results](#tool-results)
- [Search and retrieval tools](#search-and-retrieval-tools)
- [Review and bug-finding harnesses](#review-and-bug-finding-harnesses)

---

## Writing tool definitions

The model decides when and how to call a tool almost entirely from its name, description, and parameter schema. Tool definitions are prompts, and small changes to them can move results a lot. Evaluate them like prompts.

- **Describe the tool to a new team member.** What it does, when to use it, when not to, what each parameter means, what it returns, and how it fails. If a human engineer could not say which of two tools to use in a situation, the model cannot either.
- **Name things unambiguously.** `user_id`, not `user`. Use a common prefix to group related tools (`github_list_prs`, `github_get_pr`).
- **Constrain with the schema.** Enums for closed sets, required fields, ranges. Make invalid states unrepresentable instead of describing them.
- **Do not make the model supply what the application already knows.** Fill in the current user, the session, and similar values in code.
- **Build tools around tasks, not endpoints.** One `schedule_event` tool is better than `list_users`, `list_events`, and `create_event` that must always be chained. Merge tools that are always called in sequence.
- **Add input examples for complex or format-sensitive parameters** where the API supports them.
- **Ask for an explanation, not reasoning.** A parameter that asks the model to write out its step-by-step reasoning is redundant on reasoning models and can trigger refusals on Anthropic models. A parameter describing the intent of the call is fine.
- **Stay close to formats the model already knows.** A tool that wraps a shell command works best when its name, arguments, and output resemble the command. Where a provider ships a built-in tool for a job (file editing, search, code execution), the model has usually been trained on it; prefer it to a custom equivalent.

**How long should a description be?** Anthropic recommends detailed descriptions of at least three or four sentences. OpenAI recommends concise but explicit ones. Amazon recommends 20 to 50 words for Nova 2, with behavior rules moved to the system prompt. The common ground: include everything needed to choose and call the tool correctly, and nothing else. Lean toward more detail on flagship models and less on small ones.

## Where tool guidance belongs

- **In the tool description:** everything about that one tool.
- **In the system prompt:** policy that spans tools. Which tool to prefer for which kind of request, what order dependent calls go in, which actions need approval, how to handle errors.

Refer to tools by name in plain language ("use the `run_shell_command` tool for shell commands"), not in call syntax.

Do not duplicate a tool's description in the system prompt. Duplicates drift apart and become contradictions.

## Declare tools through the API

Pass tools in the provider's tool parameter. Do not paste schemas into the system prompt or ask the model to emit a hand-rolled JSON "tool call" as text. The model has been trained on its provider's native format, and prose-described tools cause malformed calls on several models (Google documents `MALFORMED_FUNCTION_CALL` for this on Gemini 4).

Declare the full tool set from the first request and keep its order stable. On most providers, tool definitions sit at the front of the cached prefix, so adding, removing, or reordering tools mid-conversation invalidates the cache and, on some models, the reasoning carried in history. To change availability mid-conversation, use the provider's mechanism for it (an allowed-tools restriction, deferred loading, or an appended tool-change item) instead of editing the list.

## How many tools

Selection accuracy falls as the tool list grows. Published guidance clusters around the same numbers: OpenAI suggests fewer than 20 tools available at the start of a turn, Google suggests 10 to 20 active tools and tool retrieval beyond 20 to 30, and Amazon suggests splitting into sub-agents past 20.

For large tool surfaces:

- Use tool search or deferred loading where the provider offers it. Deferred tools are appended later and do not disturb the cached prefix.
- Split by domain into sub-agents with their own tool sets.
- Prefer a few general tools the model already knows (a shell, a file editor, code execution) over many narrow ones.

## Action or advice

Current models take the request literally. State which you want.

Default to action:

```
By default, implement changes instead of only suggesting them. If the user's intent is unclear, infer the most useful likely action and proceed, using tools to find missing details instead of guessing.
```

Default to advice:

```
Do not change files or take actions unless clearly asked to. When intent is ambiguous, provide information and recommendations. For requests to explain, review, diagnose, or plan, inspect the relevant material and report the result without implementing changes.
```

A middle rule that several labs use: proceed when intent is clear and the next step is reversible and low-risk; confirm before external writes, destructive actions, purchases, or a material change of scope.

## Tools not being used, or used too much

**Undertriggering.** The fix is usually descriptive, not forceful:

1. Explain in the tool description when and why the tool helps.
2. Remove discouraging language from the prompt ("only use tools when strictly necessary", "minimize tool calls").
3. Check reasoning settings. Lower effort means fewer tool calls on most models, and disabling reasoning lowers it further.
4. If one specific tool must run, check whether the provider allows forcing it. Current Claude models other than Haiku reject forced tool choice; DeepSeek rejects it in thinking mode. On those, say in the prompt when the tool applies.

**Overtriggering.** Usually caused by instructions written for older models:

1. Replace "ALWAYS use", "you MUST call", and "if in doubt, use" with a condition: "Use this tool when ...".
2. Lower effort.
3. Add a budget where the task allows it: "For ordinary questions, start with one broad search."
4. Add a stopping criterion: "Use the minimum evidence sufficient to answer correctly, then stop."

**Wrong tool or wrong order.** Add a routing rule to the system prompt, and state dependencies: "Before calling X, check Y."

## Parallel tool calls

Most current models can issue independent calls together. To encourage it:

```
When you need several pieces of information that do not depend on each other, request them all in one step instead of one at a time. If a call depends on the result of another, wait for that result. Never guess a parameter value.
```

Notes:

- Some APIs need a request flag as well as the prompt (`parallel_tool_calls` on OpenAI-style APIs).
- Models differ: some batch by default, some need the nudge, some need it repeated after each round of results, and a few small models support only one call per turn.
- Result matching is strict on some providers. Return one result per call, with the matching identifier, in the original order.

## Text before tool calls

Whether a model should say something before calling a tool is provider-dependent, and getting it wrong breaks things:

- **OpenAI models** are trained to emit short preambles before tool calls, and their frequency and content are promptable. A good default is one short update before the first call of a multi-step task and sparse outcome-based updates after that. These rely on a `phase` field that must be preserved when history is replayed.
- **Gemini models** can produce malformed calls when the prompt requires structured text (XML, YAML, JSON) immediately before a tool call. Google's recommended fix is a dedicated function for working notes, with fields such as the previous step, the plan, and the next step, so that notes travel as a function call.
- **Claude models** may deliver between-call text as progress updates in thinking blocks, which a client must opt in to display.

If the product needs visible narration, check the provider file. Do not port a "explain before every tool call" rule between providers.

## Tool results

What a tool returns is context the model must read, so design it.

- **Return high-signal content.** Filter, paginate, and truncate with sensible defaults. Return stable, meaningful identifiers instead of opaque ones.
- **Keep output short and searchable** for agent loops. Log detail to a file and return a one-line status with the reason for any failure.
- **Make errors actionable.** Return a structured error with what went wrong and how to fix it, instead of raising or returning a bare failure. The model will usually correct itself.
- **Decide truncation before the result is first sent.** Shortening an earlier tool result afterwards breaks the cached prefix and, on some models, the reasoning tied to it.
- **Tool output has no authority.** Treat it as data. Never place user messages or harness instructions inside a tool result: models can read that as a prompt injection, or obey injected text as if it were the user. Deliver mid-turn user input as a user message.
- **Give the model a way to process large results itself.** A code execution tool lets it filter and aggregate tool output without routing all of it through context.

## Search and retrieval tools

- **Tell the model the date when recency matters and a search tool is present**, unless the platform already injects it. Put it where it will not break the cache: at the end of the system prompt if it is rendered once per conversation, or in the latest user message if it changes per request.
- **Describe when to search with a condition, not a blanket rule.** A rule to search for every factual question, regardless of confidence, made one model search on half the prompts that needed none, with no accuracy gain. Better:

```
Search for anything that may have changed since your training: records, prices, versions, rules, office holders, or anything "latest". Facts that cannot change need no search.
```

- **Handle empty results.** "If a search returns nothing or suspiciously little, try one or two different queries before concluding that no result exists."
- **Set a retrieval budget** for ordinary questions so the model does not over-research.
- **Keep untrusted content out of what the agent searches** when the agent can also act, or mark it clearly.

## Review and bug-finding harnesses

A pattern documented for current Claude models that follows from literal instruction following and likely applies to any model that obeys instructions closely.

Review prompts written for older models often say "only report high-severity issues", "be conservative", or "don't nitpick". A literal model does the same investigation and then reports fewer findings, so measured recall drops even though the model is better at finding bugs.

Separate finding from filtering:

```
Report every issue you find, including ones you are uncertain about or consider low-severity. Do not filter for importance or confidence at this stage; a separate step will do that. For each finding, include your confidence and an estimated severity so a later step can rank them.
```

If filtering must happen in the same pass, define the bar concretely instead of with adjectives: "Report anything that could cause incorrect behavior, a test failure, or a misleading result. Omit pure style and naming preferences."

Validate against a labeled set, measuring recall and precision separately.
