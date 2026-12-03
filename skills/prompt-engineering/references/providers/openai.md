# OpenAI (GPT)

Provider-specific facts for OpenAI models: lineup, API controls, instruction hierarchy, per-model behavior, vendor-recommended snippets, and migration.

**Verified: 2026-12-03** against developers.openai.com, the OpenAI cookbook, and the Model Spec dated 2026-10-29. Items marked unverified could not be confirmed on a fetched page. OpenAI's quirks change between consecutive releases more than most, so check the "latest model" guide in the sources for anything newer.

## Table of contents

- [Lineup](#lineup)
- [Direction of the guidance](#direction-of-the-guidance)
- [Reasoning effort](#reasoning-effort)
- [Verbosity](#verbosity)
- [Sampling parameters](#sampling-parameters)
- [Roles and the instruction hierarchy](#roles-and-the-instruction-hierarchy)
- [Responses API and conversation state](#responses-api-and-conversation-state)
- [Prompt caching](#prompt-caching)
- [Structured outputs](#structured-outputs)
- [Tools](#tools)
- [Prompt formatting conventions](#prompt-formatting-conventions)
- [Behavior by model](#behavior-by-model)
- [Migration notes](#migration-notes)
- [gpt-oss and the Harmony format](#gpt-oss-and-the-harmony-format)
- [Sources](#sources)

---

## Lineup

OpenAI now names tiers instead of sizes: Astra (top), Sol (workhorse), Terra (previously "mini"), Luna (previously "nano"). All current mainline models are reasoning models.

| Model ID | Role | Reasoning efforts |
| --- | --- | --- |
| `gpt-6.2-astra` | Most capable. "Start here when unsure" | `low` to `max`. `none` is rejected |
| `gpt-6.2-sol` | Everyday coding and agents. Recommended default for most API workflows at `medium` | `low` to `max`. `none` is rejected |
| `gpt-6.1-terra` | Fast. Visual reasoning, computer use, writing | `none` to `max`, default `medium` |
| `gpt-6-luna` | Cheapest. Focused high-volume tasks | `none` to `max`, default `medium` |

All four have a context of about 1.05M tokens and 128K maximum output.

Still available: `gpt-6-astra`, `gpt-6-sol`, `gpt-6.1-sol`, the GPT-5.6 family (`gpt-5.6-sol`, `-terra`, `-luna`), `gpt-5.5`, `gpt-5.4`, `gpt-5.2`. Deprecated: GPT-5.1, GPT-5, the o-series, GPT-4.1, GPT-4o.

**There is no current Codex-specific model.** Every `*-codex` model is deprecated or shut down. Codex runs on the mainline GPT-6.x models. The cookbook guides for GPT-5, 5.1, 5.2, and Codex are archived; use them only for those older models.

## Direction of the guidance

Since GPT-5.5 the guidance has been consistent:

- Shorter, outcome-first prompts. Start with the smallest prompt that preserves the product contract.
- State each instruction once.
- Remove legacy scaffolding.
- Move control out of prose into API parameters: reasoning effort, verbosity, Structured Outputs.
- Keep the conversation prefix append-only.

OpenAI reports that leaner system prompts improved internal coding-agent eval scores by roughly 10 to 15 percent on GPT-5.6 while cutting tokens and cost. Treat the number as directional.

OpenAI's suggested skeleton: Role, Personality, Goal, Success criteria, Constraints, Tools, Output, Stop rules. "Keep each section short. Add detail only where it changes behavior."

## Reasoning effort

Parameter: `reasoning.effort` (Responses) or `reasoning_effort` (Chat Completions). Full value set across models: `none`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max`. Supported values depend on the model.

| Model | Supported | Default |
| --- | --- | --- |
| GPT-6.2 Astra, Sol | `low` to `max` | Not stated on the model page. `medium` is likely (unverified) |
| GPT-6 Astra | `low` to `max` | Not stated (unverified) |
| GPT-6.1 Sol | No `none` or `minimal` | `medium` |
| GPT-6.1 Terra, GPT-6 Sol, GPT-6 Luna, GPT-5.6 | `none` to `max` | `medium` |
| GPT-5.5 | `none` to `xhigh` | `medium` |
| GPT-5.4, GPT-5.2, GPT-5.1 | include `none` | `none` |
| GPT-5 | `minimal`, `low`, `medium`, `high` | `medium` |

The default flipped twice across generations (medium, then none, then medium). OpenAI calls this a behavioral migration hazard: make the old effective effort explicit before changing the model string.

Choosing:

- `medium` is the balanced start for a new integration.
- `low` for extraction, routing, classification, and latency-sensitive work.
- `high` for hard debugging and deep planning.
- `xhigh` and `max` only when representative evals show the gain justifies the cost.
- Migrating from `minimal` or `none` to GPT-6.2: use `low`.

"Higher reasoning effort isn't automatically better. If the task has conflicting instructions, weak stopping criteria, or open-ended tool access, higher effort can lead to overthinking, unnecessary searching, or output quality regressions." Before raising effort, check whether the prompt is missing a success criterion, a dependency rule, a tool-routing rule, or a verification loop.

Other controls:

- Reasoning tokens count against `max_output_tokens`. Reserve at least 25,000 tokens for reasoning and output when starting out.
- `reasoning.mode`: `standard` or `pro` on GPT-5.6 and GPT-6 models, independent of effort. It replaces the older `-pro` model slugs. There is no need to prompt for it.
- `reasoning.summary`: `auto`, `concise`, `detailed`. Raw reasoning is never exposed on hosted models.
- To change effort mid-conversation without breaking the cache, append a `configuration_update` input item instead of changing the request-level value (GPT-6 and later).

## Verbosity

`text.verbosity`: `low`, `medium` (default), `high`. It controls final-answer length separately from reasoning depth.

Division of labor: use the parameter for the default level of detail, and the prompt for required content, structure, and exceptions. A prompt can override per context, for example low verbosity globally with "Use high verbosity for writing code."

Both effort and verbosity can change the cacheable prefix.

## Sampling parameters

- GPT-6.2 Astra and Sol: omit `temperature`, `top_p`, `logprobs`, and `top_logprobs`.
- GPT-6 family: remove them whenever effort is not `none`.
- GPT-5.4 and GPT-5.2: supported only at effort `none`.

On the newest models there is no sampling control. Determinism and style come from the prompt, Structured Outputs, effort, and verbosity.

## Roles and the instruction hierarchy

API roles are `developer`, `user`, and `assistant`. Developer messages replaced system messages starting with the o1 models. OpenAI's mental model: the developer message is the function definition, and user messages are its arguments.

**Where durable instructions go on GPT-6.2.** Models starting with GPT-6.2 append the top-level `instructions` parameter after `input`. It is billed uncached on every request and does not carry over with `previous_response_id`. Put reusable instructions in a `developer` message as the first item in `input`, and reserve `instructions` for turn-scoped guidance.

**Model Spec chain of command**, highest first:

1. Root: rules that cannot be overridden by anything in the conversation.
2. System: OpenAI's own system messages. Developers and users cannot override them.
3. Developer: the application's instructions.
4. User.
5. Guideline: defaults that context can override implicitly.
6. No authority by default: assistant and tool messages, quoted or untrusted text, and multimodal data.

So in OpenAI's vocabulary, "system" means OpenAI. What other providers call the system prompt is the developer message here. When instructions conflict, higher authority and more recent instructions win. A later message at the same level supersedes an earlier one.

Agent harness detail: Codex injects each `AGENTS.md` file as its own user-role message. GPT-6 Astra is more sensitive to instructions in skills and context files, so OpenAI suggests stating precedence, for example: "The user's instructions take precedence over guidelines provided in a skill."

The current date: GPT-5.5 and later are aware of the current UTC date. Add date context only for business-specific time zones or policy dates.

## Responses API and conversation state

- Responses is recommended for all new projects.
- **Tool calling with reasoning requires Responses** on GPT-6.2, GPT-6 Astra, GPT-6.1 Sol, and GPT-6.1 Terra. Since GPT-5.4, Chat Completions supports tool calling only at effort `none`.
- Chat Completions never passes reasoning items back, which slightly degrades performance and raises reasoning token use in complex agentic cases.

**Passing reasoning back.** With tools, return the reasoning items that came with the function calls along with the tool outputs. Either use `previous_response_id` or replay every output item in the original order. In stateless or zero-data-retention setups, reasoning items carry encrypted content; replay them.

**GPT-6.2 drops reasoning items after a prefix edit**, a model-family switch, or an organization, user, or safety identifier change. Diagnose with `input_transformations`. The resulting design rule is an append-only integration:

- To update instructions, append a new `developer` message at the end of context instead of changing the first one.
- To change tools, append an `additional_tools` item or restrict with `allowed_tools`.
- To change schema or effort, append `configuration_update`.
- Shorten tool outputs before they are first sent, never afterwards.

**`phase` on assistant items** (`"commentary"` or `"final_answer"`, from GPT-5.4 on) must be preserved when replaying history manually. Otherwise preambles can be treated as final answers and the agent stops early.

**Compaction.** Use server-side `context_management` with a threshold, or the standalone compact endpoint. The compaction item is encrypted and opaque: do not edit or prune it. Compact after major milestones, not every turn. OpenAI compaction is the one prefix change after which reasoning items are retained on GPT-6.2. Place a home-grown summary at the end of context, not before recent turns.

## Prompt caching

- Prefix-based and automatic. Cache reads cost about 5 to 10 percent of input on current models.
- From GPT-5.6, cache writes are billed (1.25 times input for a 30-minute lifetime, 2.5 times for 12 hours).
- Minimum cacheable prefix: 1,024 tokens on GPT-5.6 and later.
- Explicit breakpoints are available on GPT-5.6 and later, up to four cache writes per request.
- **On GPT-5.6 and later, a static developer message followed by a changing user message is not cached by implicit mode alone.** Add an explicit breakpoint after the static block. "A shared prefix is not always a cached prefix."
- What changes the cached prefix: `model`, `tools` (names, descriptions, schemas, order), `parallel_tool_calls`, `text.format`, `reasoning.effort`, `text.verbosity`, and compaction.
- Keep tool definitions and their order stable. Disable tools with `tool_choice: "none"` or `allowed_tools` instead of removing them.

## Structured outputs

- Responses: `text: { format: { type: "json_schema", strict: true, schema: ... } }`. JSON mode (`json_object`) is the older, weaker form; prefer Structured Outputs.
- "Remove output schema definitions from the prompt where possible. Use Structured Outputs instead."
- Strict mode requires `additionalProperties: false` on every object and every property listed in `required`. Express optional fields as a union with `null`.
- Responses normalizes schemas to strict mode where possible. Chat Completions is non-strict by default.
- The model always tries to fit the schema, which produces hallucinated values for unrelated input. Tell it what to return when the input does not fit.
- Refusals and truncation are still possible.
- The schema can be changed mid-conversation with `configuration_update` on GPT-6 and later.
- Nesting depth and property count limits were not verified.

## Tools

- Clear names and parameter descriptions; enums to prevent invalid states; do not make the model fill arguments you already know; merge functions always called in sequence. Aim for fewer than 20 functions available at the start of a turn.
- "Put most tool-specific guidance in the tool descriptions themselves", and keep cross-tool policy in the developer message. Descriptions should state what the tool does, when to use it, important return fields, and error behavior.
- Examples in tool descriptions "may hurt performance for reasoning models". Add them only to fix a recurring failure.
- `tool_choice`: `auto`, `required`, a forced function, `none`, or `allowed_tools`. `parallel_tool_calls: false` forces at most one call.
- `tool_search` with `defer_loading` for large tool surfaces.
- **Custom (freeform) tools** let the model send raw text such as code or SQL instead of JSON arguments, optionally constrained by a Lark or regex grammar. Keep grammars small, and describe the grammar in the tool description.
- **Built-in tools** include web search, file search, code interpreter, hosted shell, `apply_patch`, computer use, and MCP. OpenAI's argument for preferring them: they are in-distribution for the models' training. For file edits, use the exact `apply_patch` implementation.
- Custom tools that wrap terminal commands work best when the name, arguments, and output match the underlying command.
- **Programmatic tool calling** (GPT-5.6 and later) has the model write code that calls tools in a hosted runtime. Use it for bounded filter, join, rank, and aggregate stages, and spell out routing per task.

**Tool preambles.** OpenAI models are trained to emit short user-visible messages before or between tool calls, and their frequency and content are promptable. Current recommendation:

```
Before any tool calls for a multi-step task, send a short user-visible update that acknowledges the request and states the first step. Keep it to one or two sentences.
```

Then sparse, outcome-based updates at major phase changes. Do not ask the model to narrate routine tool calls. Preambles depend on `phase` being preserved.

## Prompt formatting conventions

- Markdown and XML together: Markdown headers and lists for sections and hierarchy, XML tags to delimit inserted content such as documents and examples, with attributes for metadata.
- Developer message section order: Identity, Instructions, Examples, Context. Context is usually best near the end because it varies between requests.
- Examples: wrap in tags with IDs pairing input and expected response, and show a diverse range.
- The GPT-5 through GPT-5.4 guides used named XML blocks for behaviors (`<persistence>`, `<output_contract>`, `<tool_persistence_rules>`). The guides from GPT-5.5 on use plain prose paragraphs and short labeled sections. Neither is wrong; the newer style is leaner.
- Long context: the only explicit positional rule is from the GPT-4.1 guide (instructions at both the beginning and end, or above the context if only once). No current guide restates it, so whether it holds for GPT-5.5 and later is unverified.
- Caching overrides layout: stable instructions, tools, examples, and reference material first; dynamic content last.

## Behavior by model

Quirks flip between consecutive releases. Identify the exact model.

### GPT-6.2 Astra and Sol (current)

- More concise and direct by default. Revisit "be concise" instructions when migrating.
- When intent is unclear, the model may propose a next step and wait for confirmation. Persistence text:

```
Bias towards action, and persist until you've completed the task the user asked for. Avoid stopping to end the turn while the task is incomplete or if there is an authorized next step you can take.

Only stop to clarify with the user if there is significant change in task scope, you are concretely blocked, have a decision that the user needs to resolve, or before irreversible or destructive actions.

Make reasonable, reversible assumptions to carry work forward and state them if it progresses the task within scope.
```

- Final answers on long tasks leak working shorthand:

```
Treat your final answer as the user's first look at your work, and not as a continuation of intermediate commentary. Do not carry over working shorthand, jargon, or abbreviations from your reasoning, tool calls, or instructions to subagents and automations.
```

- Higher effort helps the model persist through final checks on long tasks.
- Coding: skip new tests "unless requested, required by the repo, or needed to catch a specific regression existing tests would miss". "Avoid unnecessary indirection and abstraction."
- An asynchronous question tool lets the model ask and keep working on parts that do not depend on the answer.
- In Codex: keep `AGENTS.md` lean, limited to requirements and conventions Codex cannot infer from the code, tests, or docs.

### GPT-6 Astra, GPT-6.1 Sol, GPT-6.1 Terra, GPT-6 Luna

- **Asks more questions** than GPT-5.6. Counter with: "You should infer the user's intent and task scope from the instructions and prior conversation context. Your job is to bias towards action and carry the user's intended task to completion." And for approvals: "Before asking the user clarifying questions, you should complete the work that is already authorized from context and necessary to make the proposed action concrete and reviewable."
- "Do not introduce unsolicited warnings, disclaimers, approval flows, or safety/compliance checklists due to hypothetical risk."
- **Sensitive to context files.** Unclear or conflicting guidance in a skill file can make the model pause and block work early. Audit skills and other files the model can read.
- **Heavy formatting by default** (lists, tables, Markdown). Prose instruction: "Default to using clear, concise paragraphs, each developing one main idea. Use lists only when the information is genuinely parallel, sequential, or easier to compare."
- **Recurring phrases.** OpenAI ships a snippet that names words and patterns to avoid: "Bottom Line:" in conclusions, "delve", "foster", "leverage", and contrastive "X, not Y" framing.
- **Under-delegates** to subagents. "If at any point you can parallelize work by delegating tasks to another agent, you should do so using collaboration tools if it could save time or improve quality."
- **Over-tests** small changes. "Do not write tests for reversible, low-impact changes that mirror the implementation."

### GPT-5.6 Sol, Terra, Luna

- "State each instruction once." Repeated approval rules cause unnecessary approval requests.
- Conflicting rules create more instability than missing detail.
- "Use ALWAYS, NEVER, must, and only for true invariants such as safety rules, required fields, or actions that should never happen. For judgment calls prefer decision rules."
- Autonomy policy: "For requests to answer, explain, review, diagnose, or plan, inspect the relevant materials and report the result. Do not implement changes unless the request also asks for them." And: "Require confirmation for external writes, destructive actions, purchases, or a material expansion of scope."
- More concise than GPT-5.5; broad brevity instructions can make it too brief. Use: "Lead with the conclusion. Include the evidence needed to support it, any material caveat, and the next action. Omit secondary detail and repetition."
- Describe the writing choices that define a tone; labels like "friendly" are ambiguous.
- Avoid blanket language rules such as "always respond in the user's language".
- Retrieval: "If a tool returns empty, partial, or suspiciously narrow results, try one or two meaningful fallbacks before concluding that no result exists." "Absence of evidence should not automatically become a factual 'no.'"

### GPT-5.5

- Treat it as a new model family to tune for, not a drop-in replacement. It interprets prompts literally and thoroughly.
- "Avoid step-by-step process guidance unless the exact path matters."
- Default style is efficient and task-oriented. Conversational products need an explicit personality. Separate personality from collaboration style.
- "Ask for clarification only when the missing information would materially change the answer or create meaningful risk, and keep any question narrow."
- Stopping: "Use the minimum evidence sufficient to answer correctly, cite it precisely, then stop."
- Retrieval budget: "For ordinary Q&A, start with one broad search using short, discriminative keywords."

### GPT-5.4 and smaller variants

- Strong at long-horizon persistence and block-structured prompts with an explicit contract. Weak spots: tool routing early in a session, skipping prerequisites, stopping after partial coverage.
- "If the user's intent is clear and the next step is reversible and low-risk, proceed without asking."
- At effort `none`, prompted planning helps: ask the model to outline its steps before answering.
- Small models are more literal. Put critical rules first, use numbered steps and decision rules instead of relying on "you MUST", and prefer closed outputs such as labels, enums, and fixed templates.

### GPT-5, GPT-5.1, GPT-5.2 (deprecated or older; archived guides)

- GPT-5 gathers context thoroughly by default. Contradictory or vague instructions are more damaging than on earlier models, because it spends reasoning reconciling them. Thoroughness prompts carried over from older models cause repeated searches.
- GPT-5 does not format final answers in Markdown by default in the API.
- GPT-5.1 can be excessively concise and end prematurely. GPT-5.2 has lower verbosity and a conservative grounding bias.
- Codex models before `gpt-5.3-codex`: remove all prompting for upfront plans, preambles, or status updates, which can make the model stop abruptly.

## Migration notes

OpenAI's procedure: switch the model first and keep the prompt identical; pin the old effective reasoning effort; run evals; then change one thing at a time. Add only the smallest targeted instruction that fixes a measured regression. Compare the same effort and one level lower.

| Target | Remove or change | Why |
| --- | --- | --- |
| Any reasoning model | "Think step by step", "explain your reasoning" | Reasoning is internal; these are unnecessary and can hinder |
| GPT-5 and later | Contradictory or stale rules; thoroughness prompts | Burns reasoning on reconciliation; causes tool overuse |
| GPT-5.5 | Step-by-step process scripts; unnecessary ALWAYS and NEVER; schema text in the prompt; the current date | Narrows the search space; use Structured Outputs; the model knows the date |
| GPT-5.6 | Repeated rules; examples that do not change behavior; irrelevant tools; generic "be brief" or "be thorough"; repeated "ask first"; implicit effort; reliance on implicit caching of a static prefix | Leaner prompts scored higher; default effort changed; cache breakpoint semantics changed |
| GPT-6 | The assumption that the model will proceed on ambiguity; unaudited skills and `AGENTS.md` | It asks more and follows context files more closely |
| GPT-6.2 | "Be concise"; effort `none` or `minimal`; sampling parameters; stable prompts in top-level `instructions`; any edit of earlier history; Chat Completions tool calling | Already concise; parameters rejected; `instructions` is now appended and uncached; prefix edits drop reasoning |

Tier mapping when moving to the named tiers: flagship to Sol, mini to Terra, nano to Luna. Do not collapse a multi-model design onto Sol.

Known inconsistencies in OpenAI's own docs: the general prompt engineering page still carries GPT-5-era advice ("plan extensively", "explain before each tool call") that conflicts with the newer outcome-first guidance. Prefer the latest-model guide where they disagree.

## gpt-oss and the Harmony format

Open-weight `gpt-oss-120b` and `gpt-oss-20b` must be driven with the Harmony response format and will not work correctly without it.

- Five roles with a conflict hierarchy: `system`, `developer`, `user`, `assistant`, `tool`. The `system` message carries reasoning effort and meta information. The `developer` message is what is normally called the system prompt.
- Output channels: `analysis` (raw chain of thought, not safe to show users), `commentary` (tool calls and preambles), `final`.
- Reasoning effort is `low`, `medium`, or `high`.
- Use a serving stack or library that applies the format; do not hand-build it.

## Sources

- Latest model guide: `https://developers.openai.com/api/docs/guides/latest-model.md` (and per-model pages under `latest-model/`)
- `https://developers.openai.com/api/docs/guides/prompt-engineering.md`
- `https://developers.openai.com/api/docs/guides/reasoning.md` and `https://developers.openai.com/api/docs/guides/reasoning-best-practices.md`
- `https://developers.openai.com/api/docs/guides/prompt-guidance-gpt-5p6.md`
- `https://developers.openai.com/api/docs/guides/prompt-caching.md` and `https://developers.openai.com/api/docs/guides/keep-prefix-unchanged.md`
- `https://developers.openai.com/api/docs/guides/structured-outputs.md` and `https://developers.openai.com/api/docs/guides/function-calling.md`
- `https://developers.openai.com/api/docs/guides/migrate-to-responses.md` and `https://developers.openai.com/api/docs/guides/compaction.md`
- `https://developers.openai.com/api/docs/models/all.md`
- Model Spec: `https://model-spec.openai.com/2026-10-29`
- Harmony: `https://developers.openai.com/cookbook/articles/openai-harmony.md`
