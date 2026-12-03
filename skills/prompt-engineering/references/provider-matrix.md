# Provider Matrix

Side-by-side API behavior for the current flagship models of each lab. Use it to answer "does this setting exist on that model" and to find what must change when a prompt moves between providers.

**Verified: 2026-12-03, from each lab's official documentation.** These facts change with every release. Before relying on a specific cell for a model newer than the ones named here, check the provider's docs (URLs are in each provider file). Cells marked "unverified" could not be confirmed from an official page.

Models covered per row: Anthropic (Claude Fable 5.2, Opus 5.5, Sonnet 5.5, Haiku 5.5), OpenAI (GPT-6.2 Astra and Sol), Google (Gemini 4 Carbon, Neon, Hydrogen), xAI (Grok 4.7), Meta (Muse Wonder 1.0, Spark 1.3, Ember 1.0), Mistral (Large 4), DeepSeek (V4 Pro, Flash), Amazon (Nova 2 Lite), Cohere (Command A+), Alibaba (Qwen4-Max). Older models differ; see the provider file.

## Table of contents

- [Reasoning control](#reasoning-control)
- [Sampling, prefill, and output caps](#sampling-prefill-and-output-caps)
- [Instruction roles](#instruction-roles)
- [Reasoning in conversation history](#reasoning-in-conversation-history)
- [Structured output](#structured-output)
- [Tool choice](#tool-choice)
- [Prompt caching](#prompt-caching)
- [Reading the matrix](#reading-the-matrix)

---

## Reasoning control

| Provider | Parameter | Levels | Default when omitted | Can reasoning be turned off? |
| --- | --- | --- | --- | --- |
| Anthropic | `output_config.effort` (thinking is adaptive) | `low`, `medium`, `high`, `xhigh`, `max` | `high` on Fable 5.2 and Sonnet 5.5; `medium` on Opus 5.5 and Haiku 5.5 | No on Fable 5.2 and Opus 5.5. Sonnet 5.5: `between_tools` removes up-front thinking. Haiku 5.5: `disabled` at `high` or below |
| OpenAI | `reasoning.effort` | `low` to `max` on GPT-6.2; `none` to `max` on GPT-6.1 Terra and GPT-6 Luna | `medium` (stated for Terra and Luna; likely but unverified for GPT-6.2) | No on GPT-6.2 (`none` is rejected). Yes on Terra and Luna |
| Google | `thinking_level` | Carbon: `low`, `medium`, `high`. Neon, Hydrogen: also `xhigh` | Carbon `medium`; Neon and Hydrogen `high` | No on any Gemini 4 model. `thinking_budget` and `minimal` are rejected |
| xAI | `reasoning.effort` | `low`, `medium`, `high`, `xhigh` | `high` (Grok 4.3: `low`) | Only on Grok 4.3 (`none`) |
| Meta | `reasoning.effort` | `minimal`, `low`, `medium`, `high`, `xhigh`, `max` | `max` on Wonder and Ember; `high` on Spark 1.3 | No (`none` returns 400) |
| Mistral | `reasoning_effort` | Large 4: `low`, `medium`, `high`. Small 4: `high` or `none` | `high` on Large 4 | No on Large 4. Yes on Small 4 |
| DeepSeek | `reasoning_effort`, plus `thinking.type` | Real levels `low`, `high`, `max`. `medium` and `xhigh` silently map to `high` | `high`, thinking enabled | Yes |
| Amazon | `reasoningConfig.maxReasoningEffort` | `low`, `medium`, `high` | Reasoning disabled | Off by default |
| Cohere | `thinking.token_budget` | Token budget, no named levels | Thinking on for reasoning models (unverified for Command A+) | Yes (`thinking.type: disabled`) |
| Alibaba | `enable_thinking`, `reasoning_effort` | Qwen4-Max: `low`, `high`, `xhigh`. `medium` silently maps to `high` | `high`, thinking enabled | Yes |

## Sampling, prefill, and output caps

| Provider | `temperature` / `top_p` | Prefilled assistant turn | Does the output cap include reasoning? |
| --- | --- | --- | --- |
| Anthropic | Rejected with 400 on all current models | Rejected with 400 | Yes |
| OpenAI | Rejected on GPT-6.2. On older models, allowed only at effort `none` | Not available | Yes. Reserve at least 25,000 tokens when starting out |
| Google | Ignored with a deprecation warning on Gemini 4; will return 400 later | Rejected. History must not end on a model turn | Yes. Hard cutoff. Carbon: at least 32,768 |
| xAI | Supported. Keep `temperature` 0.7 and `top_p` 0.95; quality drops elsewhere. `stop` and penalties unsupported | Not documented | No. The cap covers the visible answer only |
| Meta | Supported. Leave at defaults (1.0, 1.0); adjust only one. Penalties and `logprobs` unsupported | Not documented | Yes |
| Mistral | Supported (behavior while reasoning is unverified) | `prefix` feature exists (unverified with reasoning) | Not stated |
| DeepSeek | Silently ignored in thinking mode (no error) | Beta prefix completion on the `/beta` endpoint | Not stated. Default cap is 64K in thinking mode, 8K otherwise |
| Amazon | Supported. Error when combined with `high` reasoning effort. Set one of the two, not both | Supported only when reasoning is off | Not stated |
| Cohere | Supported. Range 0 to 1, default 0.3 | Not available as an assistant prefill | Not stated |
| Alibaba | Supported. Defaults change with thinking mode (1.0 thinking, 0.7 non-thinking) | Not documented | Yes (shared cap in thinking mode) |

## Instruction roles

| Provider | Where durable developer instructions go | Notes |
| --- | --- | --- |
| Anthropic | Top-level `system` | Mid-conversation `system` messages inside `messages` are supported on current models and take precedence over earlier ones. Use them to change instructions without editing the prefix |
| OpenAI | A `developer` message as the first item in `input` | On GPT-6.2 the top-level `instructions` field is appended after input, is not cached, and does not persist with `previous_response_id`. Use it only for turn-scoped guidance. In the Model Spec, "system" means OpenAI, ranked above the developer |
| Google | `system_instruction` | Not persisted across turns: resend identical `system_instruction`, `tools`, and config on every request. Do not wrap it in an outer tag |
| xAI | `system` message or `instructions` | Roles may appear in any order. `developer` precedence is undocumented |
| Meta | `developer` message | `system` is accepted and ranked the same as `developer`. Precedence is by role, not position |
| Mistral | `system` | |
| DeepSeek | `system` | In the Responses format, `developer` is treated as `system` on Flash and as `user` on V4 Pro |
| Amazon | `system` | |
| Cohere | `system` | Appended as a "Developer Preamble" after a long default preamble that sets tone and formatting. Override those defaults explicitly |
| Alibaba | `system` | |

## Reasoning in conversation history

| Provider | Rule | What happens if you break it |
| --- | --- | --- |
| Anthropic | Pass thinking blocks back unchanged. Do not edit earlier messages, `system`, or `tools` mid-conversation | 400 on Fable 5.2; possible 400 or dropped blocks on Opus 5.5, Sonnet 5.5, Haiku 5.5 |
| OpenAI | Use `previous_response_id`, or replay every output item including reasoning items in order. Preserve `phase` on assistant items | Reasoning items are dropped after a prefix edit on GPT-6.2; quality and cache suffer. Lost `phase` can end the turn early |
| Google | Thought signatures must round-trip unmodified. Server-managed when using stored interactions | 400 in function-calling flows; degraded quality and malformed function calls elsewhere |
| xAI | Replay encrypted reasoning items unchanged, or chain with `previous_response_id` | No error. Quality and cache hits degrade silently |
| Meta | Replay encrypted reasoning through the Responses endpoint. Preserve `phase` | Quality degrades; replaying commentary as a normal answer before a function call returns 400 |
| Mistral | Always replay the full assistant message including thinking chunks | Quality degrades significantly |
| DeepSeek | With tools: pass back all prior `reasoning_content`. Without tools: not needed, ignored if sent | 400 when missing in a tool conversation |
| Amazon | Reasoning text is redacted | Not applicable |
| Cohere | Unverified | |
| Alibaba | Replayed by default (`preserve_thinking`). Pass it back in full | No error |

Open-weight exception: Gemma 4 requires the opposite. Strip the model's thoughts from previous turns, except within a single tool-calling turn.

## Structured output

| Provider | Schema-constrained output | Plain JSON mode needs "JSON" in the prompt | Notes |
| --- | --- | --- | --- |
| Anthropic | `output_config.format`; `strict: true` on tools | Not applicable | |
| OpenAI | `text.format` with `type: json_schema`, `strict: true` | JSON mode is the older, weaker form | Strict mode requires every field in `required` and `additionalProperties: false`. Responses normalizes to strict where possible; Chat Completions is non-strict by default |
| Google | `response_format` with a JSON schema (Interactions API) | Not applicable | Some keywords are silently ignored: `minLength`, `maxLength`, `uniqueItems`, and others. Over-complex schemas return 400 |
| xAI | `text.format` with `json_schema` | Not applicable | Tool arguments are always strict. Recursive schemas allowed |
| Meta | `text.format` or `response_format` with `json_schema` | Not applicable | Output is constrained, but tool arguments are not guaranteed to validate. Recursive schemas rejected |
| Mistral | `response_format` with `json_schema`, `strict: true` | Yes, described as essential | Mistral prepends a schema sentence to the system prompt |
| DeepSeek | Not available for message output. `strict: true` for tool arguments only (beta) | Yes, plus an example of the format | Failure mode: content that is only whitespace |
| Amazon | Through tool use with forced `toolChoice` | Not applicable | Put a simple schema at the end of the prompt; use a tool for complex schemas |
| Cohere | `response_format` of `json_object` with a `schema` key | Yes. Without it the model can generate until it runs out of context | Not supported together with `documents` |
| Alibaba | `response_format` with `json_schema`, `strict: true` | Yes. The API returns an error if the word is missing | |

## Tool choice

| Provider | Forcing a tool call |
| --- | --- |
| Anthropic | Forced tool use is rejected with 400 on Opus 5.5, Sonnet 5.5, Fable 5.1, and Fable 5.2. Only `auto` and `none` work. Use `auto` with `strict: true`, or structured outputs, and say in the prompt when the tool applies. Haiku 5.5 still accepts it |
| OpenAI | `auto`, `required`, a forced function, `none`, or `allowed_tools`. Tool calling on GPT-6.2 requires the Responses API |
| Google | `auto`, `any`, `none`, `validated`, with optional `allowed_tools` |
| xAI | `auto`, `required`, `none`, or a named function |
| Mistral | `auto`, `any`, `none`. The forcing value is `any` |
| DeepSeek | `required` and named tool choice return 400 in thinking mode |
| Amazon | `toolChoice` with a named tool |

## Prompt caching

| Provider | Style | Details that change prompt layout |
| --- | --- | --- |
| Anthropic | Explicit `cache_control` breakpoints (caching page not re-verified on this date) | 512-token minimum on current models. Changing top-level effort between requests can invalidate the cache; per-message effort does not |
| OpenAI | Automatic, with optional explicit breakpoints on GPT-5.6 and later | Cache writes are billed on GPT-5.6 and later. A static developer message followed by a changing user message is not cached by implicit mode alone: add an explicit breakpoint after the static block. Changing tools, effort, verbosity, or output format changes the prefix |
| Google | Implicit only on Gemini 4. Explicit caching is removed | Request is serialized in a fixed order: thinking level and built-in tools, then function declarations, then the system instruction, then history. Changing `thinking_level` mid-session invalidates everything |
| xAI | Automatic | Cache is per server: set `prompt_cache_key` to one key per conversation |
| Meta | Automatic | Optional `prompt_cache_key` keyed to the shared prefix (application or use case), not per user or conversation |
| Mistral | Automatic | 64-token blocks. Optional `prompt_cache_key` |
| DeepSeek | Automatic | A request hits only if it fully matches a persisted prefix unit; a newly shared prefix takes two requests before the third benefits. Cache hits cost about 2 to 3 percent of misses, so layout matters most here |
| Amazon | Explicit `cachePoint` blocks, plus best-effort implicit | 20K-token ceiling on cached content; 5-minute lifetime |
| Cohere | Unverified | |
| Alibaba | Implicit by default, or explicit Anthropic-style `cache_control` markers (mutually exclusive) | Explicit mode looks back at most 20 content blocks from each marker |

## Reading the matrix

Three patterns hold across almost every row, and are the reason for principles 8 to 10 in `SKILL.md`:

1. Reasoning is on by default and increasingly cannot be turned off. Depth is set by a named level whose meaning is local to the model.
2. Sampling parameters and prefill are disappearing from flagship models. Determinism and format come from instructions and schemas.
3. Conversation history is no longer free to edit. Reasoning artefacts must be carried forward intact, and caches match by prefix.

Two patterns do not hold across rows, and cause most cross-provider porting bugs:

1. Silent versus loud failure. Some providers reject an unsupported value (Anthropic, Google for some parameters), while others accept it and ignore or remap it (DeepSeek, Alibaba, xAI's Responses API). Code that runs without error may not be doing what the prompt author intended. Verify the effective setting, not just the absence of an error.
2. Opposite defaults. The role that carries developer instructions, whether the output cap includes reasoning, how a cache key should be scoped, and whether tool arguments are schema-guaranteed all differ between providers that otherwise look API-compatible.
