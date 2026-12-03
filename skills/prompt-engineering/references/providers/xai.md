# xAI (Grok)

Provider-specific facts for Grok models.

**Verified: 2026-12-03** against docs.x.ai (which now titles itself "SpaceXSI Docs") and x.ai news posts.

**What exists.** xAI publishes no general prompt engineering guide for its text models. Its Best Practices Guide is almost entirely API configuration, with one paragraph on wording. There are detailed prompting guides for the realtime voice model and the image model, cookbook pages on caching and prompt injection, and an open-source system prompt for xAI's own coding agent. So this file is mostly an API checklist; for prompt wording, the general guidance in `SKILL.md` applies.

## Table of contents

- [Lineup](#lineup)
- [API checklist](#api-checklist)
- [Wording guidance](#wording-guidance)
- [Formatting conventions](#formatting-conventions)
- [Agents and coding](#agents-and-coding)
- [Where xAI differs from common advice](#where-xai-differs-from-common-advice)
- [Sources](#sources)

---

## Lineup

| Model ID | Context | Reasoning |
| --- | --- | --- |
| `grok-4.7` | 500K | Always on. `low`, `medium`, `high` (default), `xhigh` |
| `grok-4.6` | 500K | Always on. Same levels, default `high` |
| `grok-4.5` | 500K | Always on. `low`, `medium`, `high` (default). `xhigh` is treated as `high` |
| `grok-4.3` | 1M | `none`, `low` (default), `medium`. The only current model where reasoning can be turned off |

`grok-4.7` is the flagship, recommended for general use including code. Its knowledge cutoff is May 2026, and it has no knowledge of current events without search tools.

Retired and redirected to `grok-4.3`: the Grok 4.1 Fast and Grok 4 Fast models, `grok-4-0709`, and `grok-3`. `grok-code-fast-1` is retired, and its prompt engineering guide no longer resolves.

A multi-agent research model exists where the effort setting selects the number of agents, not reasoning depth.

## API checklist

- **Use the Responses API.** Chat Completions is deprecated. It has no field for encrypted reasoning, so every multi-turn or tool-calling conversation through it discards the model's earlier thinking.
- **Set effort explicitly on every request.** Defaults run from `low` to `high` depending on the model. `none` on anything but `grok-4.3` returns 400.
- **Replay encrypted reasoning unchanged**, or chain with `previous_response_id`. Dropping it does not fail: "the API returns 200, and results can get worse." Three common ways code drops it: flattening the response to its output text, filtering or reordering items, and rebuilding history in Chat Completions format. `grok-4.6` and `grok-4.5` return encrypted reasoning only when asked through the `include` parameter.
- **Sampling.** "Set `temperature` to 0.7 and `top_p` to 0.95, and don't deviate far from these values. Grok models don't respond well to other sampling settings." Values above the caps are silently reduced.
- **Unsupported.** `presence_penalty` and `frequency_penalty` are unsupported. `stop` is unsupported on reasoning models. `n` above 1 is rejected. Chat Completions returns 400 for these; Responses accepts and ignores them.
- **Output cap.** `max_output_tokens` caps only the visible answer. Reasoning and function-call tokens do not count toward it. This is the opposite of most providers.
- **Timeouts.** At least 900 seconds, with streaming preferred.
- **System prompt.** Roles can appear in any order. The `instructions` field is an alternate way to set the system prompt and cannot be combined with `previous_response_id`. Whether a `developer` input role is accepted, and how it ranks, is unverified.
- **Structured outputs.** `text.format` with a JSON schema. Broad schema support including recursion. "Since the schema is defined separately, the prompt can focus on the task without explicitly specifying the required fields in the output JSON."
- **Tools.** OpenAI-style function tools, up to 1,000 per request, parallel calls on by default. Tool arguments always conform to the schema: strict mode is implicitly always on. Built-in server-side tools include web search, X search, code execution, and MCP.
- **Caching.** Automatic prefix caching. Cache entries are per server, so always set `prompt_cache_key` with one key per conversation. Never modify earlier messages. Encrypted reasoning is part of the cached prefix, and omitting it is the most common cause of cache misses.
- **Timestamps.** Putting the current time at the top of the system prompt made the same chat cost 2.2 to 2.9 times as much in xAI's runs. Put it at the top of the latest user message.
- **Compaction.** A compact endpoint returns one opaque item that replaces prior history and preserves system prompts and reasoning. Do not prune it.

## Wording guidance

The only direct statement for text models:

> Grok reasoning models reason before they answer, so state the task, constraints, and output format directly. If you tuned a prompt for another model, spend comparable effort tuning it for Grok before you compare scores.

From the voice model's migration notes, the clearest statement of xAI's attitude to prompt length (stated for the voice model only): simplify the system prompt, ask Grok to generalize the existing prompt instead of porting it verbatim, and remove workaround prompting written for other models.

Voice-model-specific tips that should not be generalized: prefer short bullets, guide with sample phrases, and capitalize key rules sparingly, since every rule added to a critical section dilutes the others.

## Formatting conventions

- **Text models: nothing official.** No recommendation on XML versus Markdown.
- **Voice model: Markdown, prescribed.** Second person, with `##` sections in a fixed order (role and persona, objective, conversation flow, guardrails, voice and style). The stated reason is closeness to the training distribution.
- **xAI's own coding agent prompt** uses XML-style section tags with bullets inside, and wraps the user request in a tag. This shows Grok handles tagged sections well; it is not a published recommendation.
- **Context placement.** Static first, volatile last, with caching as the stated motive.
- **Untrusted content.** The injection cookbook wraps fetched pages in tags and tells the model tool output is data, and notes that an attack can close the tag itself and add text claiming to be from the user. It pairs tagging with per-step tool limits, argument validation, and human confirmation.

## Agents and coding

- Send every output item back unchanged, then tool results. Use a cache key per session and compact every N turns or past a token threshold.
- xAI's coding agent loads `AGENTS.md`, `CLAUDE.md`, and a rules directory, with deeper files taking precedence. "Short, specific instructions are followed more reliably than long ones."
- Themes from xAI's own coding agent system prompt, useful as model-tuned examples:
  - Confirm before destructive or shared-system actions.
  - "Claim that something is done, fixed, tested, or addressed only when tool output supports the claim."
  - "Keep changes scoped to what was asked."
  - Do reversible local work in the current turn instead of asking.
  - Write final messages "for a reader who has NOT seen your tool calls", and lead with the answer.
  - Avoid canned, model-like phrases such as "delve", "foster", and "leverage".
  - Verify UI changes in a browser before finishing.
- Evals: write measurable success criteria, use production logs, use the cheapest reliable grader, and run each item several times.

Grok 4.7 is described as working longer on difficult tasks and checking its own work more carefully.

## Where xAI differs from common advice

| Common advice | xAI position |
| --- | --- |
| Use temperature 0 for deterministic work | Keep 0.7 and 0.95; quality usually drops elsewhere |
| Use stop sequences | Rejected on reasoning models |
| Put the date at the top of the system prompt | Measured at 2.2 to 2.9 times the cost. Put it in the latest user message |
| Trim old turns client-side | Breaks the cache and loses reasoning. Append only, or use the compaction endpoint |
| Repeat the JSON schema in the prompt | The schema is enforced separately |
| Chat Completions is the portable default | Deprecated; results understate what the models can do |
| Use a cache key per shared prefix | Use one per conversation, because the cache is per server |

## Sources

- `https://docs.x.ai/developers/model-capabilities/text/best-practices`
- `https://docs.x.ai/developers/models` and `https://docs.x.ai/developers/grok-4-7`
- `https://docs.x.ai/developers/model-capabilities/text/reasoning` and `structured-outputs`
- `https://docs.x.ai/developers/tools/function-calling`
- `https://docs.x.ai/developers/advanced-api-usage/prompt-caching/best-practices`, `troubleshooting-reasoning`, and `context-compaction`
- `https://docs.x.ai/cookbook/examples/prompt-caching` and `prompt-injection-defenses`
- Full-text export: `https://docs.x.ai/llms-full.txt`
- Coding agent prompt: `https://github.com/xai-org/grok-build`
