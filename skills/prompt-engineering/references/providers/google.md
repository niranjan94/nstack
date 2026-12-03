# Google (Gemini, Gemma)

Provider-specific facts for Gemini models: lineup, API controls, behavior, vendor-recommended snippets, and migration. Gemma's open-weight prompt format is at the end.

**Verified: 2026-12-03** against aistudio.google.com/docs, ai.google.dev, and the Gemini Enterprise Agent Platform docs (formerly Vertex AI). Items marked unverified could not be confirmed on a fetched page.

**Important caveat.** Google has not published a prompting guide specific to Gemini 4. Its prompt guide's model section is still titled "Gemini 3". Gemini 4 guidance is spread across "what's new" pages, developer guides, and the caching page. Behavioral advice below that comes from the Gemini 3 section is labeled as such; applying it to Gemini 4 is an inference, not a Google statement.

## Table of contents

- [Lineup](#lineup)
- [Thinking level](#thinking-level)
- [Thought signatures](#thought-signatures)
- [Sampling parameters](#sampling-parameters)
- [System instructions](#system-instructions)
- [Structured output](#structured-output)
- [Function calling](#function-calling)
- [Built-in tools](#built-in-tools)
- [Caching and prompt order](#caching-and-prompt-order)
- [Long context and output limits](#long-context-and-output-limits)
- [Media](#media)
- [Prompt formatting conventions](#prompt-formatting-conventions)
- [Behavior and snippets](#behavior-and-snippets)
- [Where Google's guidance is inconsistent](#where-googles-guidance-is-inconsistent)
- [Migration notes](#migration-notes)
- [Gemma 4 prompt format](#gemma-4-prompt-format)
- [Sources](#sources)

---

## Lineup

Gemini 4 no longer uses the Pro and Flash names.

| Role | Model ID | Default thinking | Levels |
| --- | --- | --- | --- |
| Top reasoning (the former "Pro" slot) | `gemini-4-carbon` | `medium` | `low`, `medium`, `high` |
| Mid tier | `gemini-4-neon` | `high` | `low`, `medium`, `high`, `xhigh` |
| Fast default (the former "Flash" slot) | `gemini-4-hydrogen` | `high` | `low`, `medium`, `high`, `xhigh` |

All three have a 1M-token window shared by input, thinking, and output.

- `gemini-4-argon` is deprecated and routes to Carbon from 2026-12-15.
- There is no Gemini 4 Flash-Lite. The current small model is `gemini-3.5-flash-lite` (default thinking `minimal`).
- Previous generation still listed: `gemini-3.8-flash`, `gemini-3.6-flash`, `gemini-3.1-pro-preview`. Gemini 2.5 Pro and Flash are deprecated and auto-route.
- Computer use is a built-in tool on the general models, no longer a separate model.
- Specialized: `gemini-decision-1` for classification and routing, and managed agent and deep research models.
- Deep Think status under Gemini 4 is unverified.

The Interactions API is now the default interface. `generateContent` is legacy but supported. Thought signatures, structured output, and multi-turn state are handled differently on the two.

## Thinking level

Single control: `thinking_level`. Google describes it as the main control over quality, latency, and token use.

- **Thinking cannot be disabled on any Gemini 4 model.** `minimal` is not supported; the lowest level is `low`.
- **`thinking_budget` is gone** for Gemini 4. One page says it returns 400 and another says a warning. Remove it.
- **Defaults differ inside the family.** Carbon defaults to `medium` and caps at `high`. Neon and Hydrogen default to `high` and add `xhigh`. Set the level explicitly.
- `xhigh` can cause overthinking or exhaust `max_output_tokens` on simpler prompts such as text or JSON extraction.
- Google's selection method: run your evaluations at every level, then pick the lowest that meets your quality bar.
- **`max_output_tokens` caps thinking plus visible output**, as a hard infrastructure cutoff that does not change how the model allocates thinking. To reduce cost or latency, lower `thinking_level` instead of setting a small cap. On Carbon, raise any explicit cap to at least 32,768.
- **Keep `thinking_level` constant within a session.** It is the first thing serialized, so changing it invalidates the entire cache.
- Thought summaries are off by default. You are billed for full thought tokens, not the summary.
- Prompt-side nudges still exist: asking the model to think less for lengthy outputs, or "Think very hard before answering" at extra token cost.

## Thought signatures

Thought signatures are encrypted representations of the model's reasoning, required for reasoning continuity across turns.

- **Stateful Interactions API** (`store: true` with a previous interaction ID): the server manages them. Nothing to do.
- **Stateless Interactions API**: resend all thought blocks exactly as received, including signatures on built-in tool call and result blocks. Missing signatures on some steps return 400.
- **`generateContent` with client-managed history**: with parallel function calls, only the first call part carries the signature. Omitting it in the active turn, duplicating it onto sibling calls, or interleaving call and response turns returns 400. Pass back every signature in its original part across all previous turns.
- Stripping earlier signatures or substituting placeholders removes reasoning context, degrades quality, and can cause `MALFORMED_FUNCTION_CALL` finish reasons.
- Gemini 3 was lenient about duplicates; Gemini 4 is strict.
- Official SDKs handle signatures automatically if you append the full model response to history.

Consequences: summarizing or trimming model turns is no longer free. Preserved thoughts accumulate in multi-turn context, so Google advises against overly low compaction thresholds in coding harnesses.

## Sampling parameters

- Gemini 4 and Gemini 3.6 and later ignore custom `temperature`, `top_p`, and `top_k` with a deprecation warning, and will return 400 in a future release. Remove them.
- `frequency_penalty`, `presence_penalty`, and `candidate_count` above 1 return 400 on Gemini 4.
- Google's replacement levers: reasoning depth through `thinking_level`, output format through a response schema, and for determinism "a system instruction with explicit rules for your specific use case".
- On early Gemini 3, the advice was to keep temperature at the default 1.0, because lowering it could cause looping or degraded performance.

## System instructions

- Parameter: `system_instruction`. It is not persisted across turns. Resend identical `system_instruction`, `tools`, and generation config on every follow-up.
- Keep it static: no timestamps, IDs, user questions, file contents, or tool logs.
- Do not wrap the whole instruction in an outer tag such as `<system_instruction>`. The API already treats the string as a system instruction.
- Role definitions, critical behavioral constraints, and output format requirements belong here or at the very start of the user prompt.

## Structured output

- Interactions API: a top-level response format with a JSON schema. `generateContent`: `response_schema` in config. SDKs accept Pydantic and Zod models.
- Constrained decoding against a subset of JSON Schema. Supported: the basic types, `enum`, `format` for dates and times, numeric bounds, array item rules, `required`, `additionalProperties`, `anyOf`, and `$ref` including recursion.
- **Silently ignored, with no error:** `minLength`, `maxLength`, `minProperties`, `maxProperties`, `uniqueItems`, `contains`, `minContains`, `maxContains`. Validate these client-side.
- Over-complex schemas are rejected with 400. Fixes: move rules into field descriptions or the system instruction, flatten nesting, trim enums and `anyOf`, shorten property names.
- Can be combined with built-in tools and function calling on Gemini 3 and 4 (preview).
- Do not prompt the model to emit raw-text JSON tool calls with no tools declared. That can return `MALFORMED_FUNCTION_CALL`. Declare tools natively or use structured output.

## Function calling

- Modes: `auto`, `any`, `none`, `validated`, with an optional allowed-tools restriction.
- Tool declarations are not stored with an interaction. Send the same tools array on every request.
- Keep the active set to 10 to 20 tools. Beyond roughly 20 to 30, use tool search with deferred loading.
- Every function result must carry the call ID and matching name, one result per call, in the same order.
- Put images, PDFs, and files returned by tools inside the function result, not beside it, to prevent thought leakage.
- If the platform needs to attach an instruction to a tool result, append it to the end of the function response text after two newlines, not as a separate part.
- **Do not require structured text before a tool call.** Requiring XML, YAML, or JSON immediately before a call can cause malformed function calls. Google's preferred fix is a dedicated `update` function for working notes with fields such as `previous_step`, `plan`, and `next_step`. Alternatives: Markdown headers for the notes, or no required pre-tool text.
- Prefilled model turns are not supported, and history cannot end with a model turn.
- Parallelism is model-dependent: Hydrogen batches read and search calls, while one Carbon guide recommends sequential tool turns in multi-step loops.
- For tool overuse, lower the thinking level or add: "You have a limited action budget of tool calls. Use them efficiently."

## Built-in tools

- **Google Search grounding.** Enable whenever the model may need obscure or recent facts. Billed per executed query, including intermediate ones.
- **Code execution.** Enable whenever the model needs arithmetic, counting, or calculation. Python only. Enabling it can cause regressions in unrelated output such as creative writing, so enable it per task.
- **URL context.** Up to 20 public URLs. Put full URLs with protocol in the prompt.
- **Computer use, file search, maps, tool search, remote MCP.**

## Caching and prompt order

- Gemini 4 supports **implicit caching only**. Explicit caching is removed and must be deleted from code.
- Minimum prefix 4,096 tokens, 95 percent discount, best-effort lifetime up to 24 hours.
- **Fixed serialization order**, where the first differing token breaks the cache for everything after it:
  1. `thinking_level`, the structured-output mode flag, and built-in tools.
  2. Function declarations.
  3. `system_instruction`.
  4. History and user input, with the JSON schema and grounding context injected just before the latest user turn.
- Note that tools are serialized before the system instruction. Changing tools invalidates the cached system instruction too.
- Cache breakers: changing `thinking_level` mid-session, mutating or reordering tools, volatile values in the system instruction, reordering JSON keys or files, omitting tools or the system instruction on follow-ups, and stripping signatures in stateless mode.
- Rule for prompt writing: static material first in a fixed order, volatile material such as timestamps and the question in the final user content block.

## Long context and output limits

- "In most cases, especially if the total context is long, the model's performance will be better if you put your query / question at the end of the prompt."
- After a large block of data, use a transition phrase such as "Based on the information above..."
- Single-fact retrieval from long context is strong; retrieving several facts at once is less accurate.
- If the model does not need tokens, do not pass them.
- The model does not follow very large length targets.
- For agents, long context introduces noise and latency. Use subagent delegation, periodic state summaries, and memory files.
- Default output cap is 65,536 tokens. Longer output needs background mode. Raise client timeouts to 15 to 20 minutes for hard prompts.

## Media

- Resolution per content item: `low`, `medium`, `high`, `ultra_high`. Recommended: images `high`, PDFs `medium`, general video `low`, text-heavy video `high`, computer use `ultra_high`.
- For a single-image prompt, put the image first.
- If output about an image is generic, ask the model to describe the image before the task.
- Gemini 4 accepts Office documents directly and multimodal content inside function results.

## Prompt formatting conventions

- "Employ clear delimiters to separate different parts of your prompt. XML-style tags or Markdown headings are effective. Choose one format and use it consistently within a single prompt." Google states no preference between the two.
- Tags are the recommended boundary between instructions and user data.
- Agent system instructions are shown with role, rules, and tool usage blocks.
- **Few-shot.** The base guide says to always include few-shot examples and that prompts without them are likely to be less effective. It also warns that too many examples cause overfitting. Keep formatting identical across examples, including tags, whitespace, and separators. The prompt health checklist is more conditional: use examples when the task is complex, needs a specific format, or has a nuanced tone.
- Input and output prefixes inside the user turn (such as `Order:` and `Output:`) are still taught. A prefilled model turn is rejected on Gemini 4.
- Replace relative qualifiers with measurable ones.
- A "recap" of key constraints and the response format at the end is suggested for long prompts.
- Remove language that tries to influence performance with emotional appeals, flattery, or artificial pressure. Google says it no longer helps and in many cases makes results worse.

## Behavior and snippets

### Gemini 3 section of the prompt guide (inherited for Gemini 4)

- "Be precise and direct: State your goal clearly and concisely. Avoid unnecessary or overly persuasive language."
- **Terse by default.** "By default, Gemini 3 models provide direct and efficient answers. If you need a more conversational or detailed response, you must explicitly request it." For more detail: "All questions should be answered comprehensively with details, unless the user requests a concise response specifically."
- It "may over-analyze verbose or overly complex prompt engineering techniques used for older models". Simplify.
- It is generally not necessary to have the model outline, plan, or detail reasoning steps in the response.
- Planning scaffold from Google's template: plan, execute, validate against the task, format.
- If few-shot examples include reasoning, the reasoning must come before the answer.

### Agentic system instruction

Google publishes a researcher-evaluated template that opens "You are a very strong reasoner and planner. Use these critical instructions to structure your plans, thoughts, and responses." and proceeds through nine numbered rules covering logical dependencies, risk assessment, hypothesis exploration, adaptability, information sources, precision, completeness, persistence, and inhibiting a response until reasoning is done. Notable lines:

- "Prefer calling the tool with the available information over asking the user, unless ..."
- "Verify your claims by quoting the exact applicable information (including policies) when referring to them."
- On transient errors, retry unless an explicit retry limit has been reached.

It was evaluated on Gemini. The dimensions transfer; the text should be re-tested elsewhere. Take the full template from the prompt guide in the sources.

Other agent guidance: return structured errors (status, error code, message, remediation hint) in the function result instead of failing, and "don't rely on prompt instructions alone to gate destructive actions"; enforce approval in the orchestrator.

### Gemini 3 Flash clauses

Not restated for Gemini 4; whether Hydrogen needs them is unverified.

- Date awareness: "For time-sensitive user queries that require up-to-date information, you MUST follow the provided current time (date and year) when formulating search queries in tool calls. Remember it is 2026 this year."
- A strict grounding block that restricts answers to the provided context and requires stating when the answer is not there.

### Sycophancy and overclaiming (documented for Gemini 3.5 Flash)

```
Keep your responses concise. Provide a summary of your work when you end your turn. Ground your response in the work you did. Keep your tone professional and avoid overconfident language, bragging, or overclaiming success. AVOID using superlatives such as "perfectly", "flawlessly", "100% correct", "Summary of Accomplishments" etc. to summarize your work for the user. Be humble. AVOID over-the-top politeness or complimenting the user excessively. Format your responses in github-style markdown.
```

### Gemini 4 Carbon working patterns

From Google's Carbon developer guide (2026-11-10):

1. Align on intent before long runs: ask the model to surface clarifying questions about edge cases and success criteria up front, then let it run to completion, pausing before irreversible steps.
2. Give the model a way to verify its work: tests, logs, screenshots, or a verification script with a recorded baseline that every change is tested against.
3. Use multimodal references, and a design document for visual consistency.
4. Orchestrator pattern: Carbon at `medium` or `high` as lead and verifier, cheaper models as parallel subagents.
5. Reflection prompt: "Investigate our current session to see where things stalled or required extra steps, and analyze why. Propose updates to our AGENTS.md or custom skills so we can improve our flow and take a more direct path next time."

Per-model claims from the what's-new pages: Hydrogen flags missing context instead of guessing and batches read and search calls; Neon reduces redundant file reads and both overreach and under-service; Carbon spends more thinking tokens per turn.

## Where Google's guidance is inconsistent

- The guide says step-by-step reasoning instructions are generally unnecessary, yet its own Gemini 3 template ends with "Remember to think step-by-step before answering".
- "Always include few-shot examples" sits beside advice to keep prompts concise and a warning about overfitting.
- The guide still suggests raising temperature when the model returns a fallback response, which cannot work on Gemini 3.6 and later.
- Google warns against pressure and persuasion, while its own recommended clauses use "MUST", "AVOID", and bold. The line it draws is against emotional manipulation, not against emphasis on constraints.

When these conflict, prefer the model-specific and more recent page.

## Migration notes

**Gemini 2.5 to 3.** `thinking_budget` becomes `thinking_level`. Remove low temperature settings. Remove hand-written chain-of-thought scaffolding and shorten prompts. Add explicit verbosity instructions if the product relied on longer default answers. Thought signatures become mandatory in function-calling flows.

**Within Gemini 3.x.** Default thinking moved from `high` to `medium` on Flash. Thought preservation is on by default. Sampling parameters are ignored from 3.6.

**Gemini 3.x to 4.**

| Change | Why |
| --- | --- |
| Remove sampling parameters, penalties, and multiple candidates | Ignored or 400 |
| Remove `thinking_budget` and `minimal`; set a level explicitly | Unsupported; defaults differ per model |
| Remove prefilled model turns | Rejected |
| Remove prompts that elicit raw-text JSON tool calls | Malformed function calls |
| Remove required structured text before tool calls | Malformed function calls |
| Remove explicit caching; restructure static-first | Unsupported; implicit caching is prefix-matched |
| Move volatile values out of the system instruction | Cache invalidation |
| Raise or remove low output caps | Thinking shares the cap |
| Preserve all thought signatures | Strict validation and quality loss |
| Keep `thinking_level` constant within a session | Changing it invalidates the cache |
| Raise client timeouts or use background mode | Hard prompts take minutes |

Switching between Gemini 4 models needs only a model ID change and a check of the thinking default.

Google's process advice: make code changes first, evaluate before changing prompts, then improve prompts against evals.

## Gemma 4 prompt format

Open-weight, separate from the Gemini API. Chat templates in common frameworks apply this automatically; hand-formatting matters only when calling a tokenizer directly.

- New control tokens: turns open with `<|turn>` and close with `<turn|>`. Roles are `system`, `user`, `model`. Gemma 1 to 3 use the older `<start_of_turn>` format.
- A native system role is new in Gemma 4.
- Tools have dedicated declaration, call, and response tokens.
- Thinking is a boolean enabled by a token in the system turn, with output in a thought channel.
- **Opposite rule from Gemini on history:** strip the model's thoughts from previous turns before sending history back, except within a single tool-calling turn, where thoughts must be kept between function calls.

## Sources

- Prompt guide: `https://aistudio.google.com/docs/prompting-strategies`
- `https://aistudio.google.com/docs/thinking`, `thought-signatures`, `structured-output`, `function-calling`, `caching`, `long-context`, `media-resolution`
- `https://aistudio.google.com/docs/models`, `choosing-a-model`, `changelog`
- Carbon developer guide: `https://aistudio.google.com/learn/gemini-4-carbon-developer-guide`
- Agent Platform: `https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/start/get-started-with-gemini-4`, `.../models/migrate`, `.../models/prompts/prompt-design-strategies`
- Agentic prompts: `https://docs.cloud.google.com/gemini/docs/discover/engineer-agentic-prompts`
- Gemma: `https://ai.google.dev/gemma/docs/core/prompt-formatting-gemma4`
