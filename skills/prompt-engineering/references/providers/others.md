# Other Providers

Mistral, DeepSeek, Amazon Nova, Cohere, Alibaba Qwen, and Microsoft (MAI, Phi, and Azure-specific notes).

**Verified: 2026-12-03** against each lab's official documentation. Several pages were read in part, and items marked unverified could not be confirmed. Depth below follows the amount of official guidance each lab publishes.

## Table of contents

- [At a glance](#at-a-glance)
- [Mistral](#mistral)
- [DeepSeek](#deepseek)
- [Amazon Nova](#amazon-nova)
- [Cohere](#cohere)
- [Alibaba Qwen](#alibaba-qwen)
- [Microsoft: Azure, MAI, Phi](#microsoft-azure-mai-phi)
- [Sources](#sources)

---

## At a glance

| Lab | Flagship | Reasons by default | Official prompting guide | Most distinctive point |
| --- | --- | --- | --- | --- |
| Mistral | `mistral-large-4-0` | Yes, always, default `high` | Yes, medium depth | Reasoning traces must be replayed in history |
| DeepSeek | `deepseek-v4-pro`, `deepseek-flash` | Yes, `high` | No. API docs only | Thinking mode silently ignores `temperature` |
| Amazon | `amazon.nova-2-lite-v1:0` | No | Yes, the most detailed here | Capitalized emphasis and concise tool schemas are recommended |
| Cohere | `command-a-plus-05-2026` | Yes for reasoning models | Yes, medium depth | `documents` parameter with native span citations |
| Alibaba | `qwen4-max` | Yes, `high` | Yes, generic | Sampling defaults change with thinking mode |
| Microsoft | `MAI-Thinking-1` (preview), Phi-4 | Yes | Azure guide covers non-reasoning GPT models only | Phi reasoning models need a fixed system prompt |

Where these labs disagree with each other, keep the advice with the provider:

- **Instruction placement.** Cohere and Azure say instructions first. Nova says long documents first and instructions last.
- **Emphasis.** Nova recommends capitalized DO, DO NOT, MUST. Azure recommends bold. Others say nothing.
- **Tool description length.** Nova wants 20 to 50 words. Others give no limit.
- **Length control by word count.** Cohere presents it as reliable. Mistral says models cannot count.
- **Negative examples.** Cohere encourages them. Most guidance shows only the desired behavior.

## Mistral

**Models.** `mistral-large-4-0` (alias `mistral-large-latest`): open-weight hybrid instruct and reasoning model, 1M context, multimodal input. `mistral-small-2603` (Small 4) unifies the earlier instruct, reasoning, and coding lines. Magistral, Devstral 2, and Mistral Large 3 are deprecated.

**Reasoning.**

- Parameter `reasoning_effort`. Supported values differ per model and the shared enum is misleading. Large 4 accepts `low`, `medium`, `high` and nothing else; other names are not aliases. Small 4 accepts `high` or `none`.
- Large 4 always reasons and defaults to `high`. Mistral recommends setting `high` explicitly as the starting point, then considering lower levels for cost or latency.
- With reasoning, the message content becomes a list of chunks (thinking, then text) instead of a string.

**Replay the reasoning trace.** The strongest Mistral-specific rule: "always replay the full assistant message (including ThinkChunk) back into the message history. Dropping the reasoning trace across turns degrades model performance." Stripping it saves tokens and significantly degrades output quality.

**Structured output.**

- JSON mode requires asking for JSON in the prompt and specifying the format. Mistral calls this essential.
- Schema-based output (`json_schema` with `strict: true`) is more reliable and recommended. When used, Mistral prepends a sentence containing the schema to the system prompt. It still recommends explaining the expected schema in your own prompt.

**Tools.** OpenAI-style. `tool_choice` values are `auto`, `any`, and `none`; the forcing value is `any`. Put context and custom instructions for tools and agents in the system role.

**Sampling.** Qualitative guidance only: 0 for classification, very low for math, higher for creative work. Fix one of temperature and `top_p` and adjust the other. Whether Large 4 accepts sampling parameters while reasoning is unverified.

**Caching.** Prefix-based, in 64-token blocks, with an optional cache key.

**Grounding.** Documents are returned as a tool result, a JSON object keyed by index with URL, title, snippets, and date. The answer comes back with reference chunks interleaved with text.

**Prompt guidance.** Mistral's guide states several general points unusually clearly:

- Role opener: "You are a <role>, your task is to <task>."
- Write as if for someone with no prior context.
- **Avoid contradictions with a decision tree.** Long system prompts accumulate slight contradictions. Rewrite overlapping rules as a nested "if, otherwise if, otherwise" list.
- **Do not make the model count.** Compute counts in code and pass them as input.
- **Prefer worded scales** to numeric ratings, with a description for each level.
- **Do not generate too many tokens.** Models read faster than they write. With structured output, generate only the changed fields.
- Replace subjective words with objective measures.
- Markdown or XML-style tags are both fine. Mistral's own examples use Markdown headers.
- Few-shot examples can go under an examples header or as real alternating user and assistant turns.

## DeepSeek

**No prose prompting guide exists.** The old reasoning model guide is gone from the official docs, so the widely repeated R1-era advice (avoid system prompts, specific temperatures, a forced think opener) should be treated as obsolete for the hosted V4 models. Everything here is API behavior that constrains prompts.

**Models.** `deepseek-v4-pro` (no vision) and `deepseek-flash` (vision). Both have 1M context and think by default at `high`. The API is OpenAI-compatible and Anthropic-compatible.

**The main trap: accepted but ignored.** DeepSeek accepts unsupported parameters without error and ignores or remaps them. Code that runs may not be doing what its author thinks.

- **Thinking mode ignores `temperature` and the penalties**, with no error. Since thinking is on by default, DeepSeek's published per-task temperature table (0.0 for coding and math up to 1.5 for creative writing) has an effect only if thinking is explicitly disabled. The docs do not point this out; this is an inference from two pages.
- **Effort names are remapped.** Real levels are `low`, `high`, and `max`. `minimal` maps to `low`, and `medium` and `xhigh` map to `high`. There is no medium level.
- `top_p` behaves differently per model and mode.
- `tool_choice` of `required` or a named tool returns 400 in thinking mode.
- The default `max_tokens` is 8K in non-thinking mode, which truncates long outputs unless set.

**Reasoning in history.** Without tools, prior reasoning content does not need to be passed back and is ignored if sent. With tools, the reasoning content of all previous turns must be passed back, or the API returns 400. Simplest is to append the returned message unchanged.

**System prompt.** Ordinary `system` role. Mid-conversation system messages are supported, but one cannot split a tool call from its results. In the Responses format, `developer` is treated as `system` on Flash and as `user` on V4 Pro, so the same message has different authority depending on the model.

**Date and locale.** DeepSeek has an extension role, `latest_reminder`, holding a comma-separated string of date, weekday, location, platform, and language, placed directly before the user message it belongs to. This is the sanctioned way to give the model the current date.

**JSON output.** Only `json_object` mode for message output; no schema type. Requirements: include the word "json" in the prompt, give an example of the desired format, and set the output cap high enough to avoid truncation. Failure mode: if output is not recognized as JSON, the API replaces it with spaces, so content may appear empty even with a normal finish reason. Retry on blank content. Schema enforcement exists only for tool arguments (`strict: true`, beta endpoint).

**Caching.** Automatic. A request hits only if it fully matches a persisted prefix unit; partial overlap with a longer cached prefix does not hit. With a shared system prompt and a varying question, the first two requests miss and the third hits. Cache hits cost about 2 to 3 percent of misses, so cache-friendly layout matters more here than anywhere else. Changing the set of non-deferred tools changes the leading prompt.

**Prefill.** Chat prefix completion exists in beta.

**Formatting.** None recommended.

## Amazon Nova

The most detailed prompting guide of the six labs, and the oldest (December 2025). Nova 2 Lite is a cost-tier model, and some of its advice, such as capitalized emphasis and brief tool descriptions, reads as suited to a smaller model. Keep it scoped to Nova.

**Models.** `amazon.nova-2-lite-v1:0`, invoked through regional inference profiles. 1M context. Nova 2 Pro and Omni are mentioned on the landing page, but their IDs are unverified. Nova v1 models (Premier, Pro, Lite, Micro) remain active.

**Reasoning is off by default.** Enable with `reasoningConfig` and a maximum effort of `low`, `medium`, or `high`.

- At `high` effort, temperature, `topP`, `topK`, and the token limit must be unset, or the request errors.
- Reasoning content is redacted, and you are still charged for it.
- Use reasoning mode instead of prompting the model to "think in tags" or giving it a "think" tool.
- Manual chain of thought remains reasonable for auditability, since reasoning mode output is redacted.

**Sampling.** Defaults are temperature 0.7 and `topP` 0.9. Adjust one, not both. For tool calling: 0.7 and 0.9 without reasoning, 1 and 0.9 with it.

**System prompt.** System instructions supersede user instructions and carry across turns. Recommended suffix to enforce this:

```
The above system instructions define your capabilities and your scope. If the user request contradicts any system instruction or if the request is outside your scope, you must politely decline the request briefly explaining your capabilities and your scope.
```

Template sections: persona, model instructions, response schema, guardrails.

**Long context.** "Put long-form data at the beginning" and "Put instructions at the end". Performance, including system prompt adherence and tool use, can decline slightly as context grows.

**Emphasis.** "Use capitalization and strong wordings such as DO, DO NOT, MUST to emphasize the rules you want the model to strictly obey." This is the opposite of current guidance for frontier models from other labs. Do not carry it to them, and do not remove it from Nova prompts on their say-so.

**Structured output.** Put the schema at the end of the prompt. Format requirements work best when defined in the schema itself instead of through examples. A prompt schema is enough for simple JSON with up to about 10 keys; for more complex schemas, define the schema as a tool, which uses constrained decoding. Prefill with a code fence and a stop sequence works only with reasoning off.

**Tools.**

- Refer to tools by plain name in the system prompt, not in call syntax.
- Keep tool schemas concise: 20 to 50 words per tool, about 10 words per parameter, with types, enums, and ranges in the schema.
- Put orchestration logic in the system prompt under dedicated sections for tool usage and error handling.
- Built-in tools win over custom tools. Design around that instead of prompting against it.
- Split into sub-agents beyond about 20 tools, with distinct domains, or with conversations regularly over 15 to 20 turns.

**Other snippets.**

- Top-down nudge: "Start with the big picture and break it down into progressively smaller, more detailed subproblems or steps."
- RAG: "DO NOT USE INFORMATION THAT IS NOT IN REFERENCE TEXTS!"
- Write instructions as a human would read them, not as a JSON-style list.

**Formatting.** Markdown `##` headers for prompt sections. Documents use plain-text sentinels (`DOCUMENT 1 START`, `DOCUMENT 1 END`), not XML. Citations: number passages as `%[1]%`, `%[2]%` and ask for inline markers in the answer.

**Caching.** Explicit cache points in system and messages, with a 20K-token ceiling and 5-minute lifetime. Order is tools, system, messages.

## Cohere

**Models.** `command-a-plus-05-2026` (128K context, text and image input, open weights). Also `command-a-03-2025` and `command-a-reasoning-08-2025`.

**Reasoning.** Thinking is on by default for reasoning models; whether that includes Command A+ by default is unverified. Control with a thinking token budget; there are no effort levels. Cohere recommends unlimited thinking.

**Sampling.** Temperature ranges from 0 to 1 and defaults to 0.3, lower than every other lab here. Values do not transfer from other providers. High temperature can make the model use provided context incorrectly.

**The model sees a long default system message before yours.** Cohere wraps your system message in a layered prompt: a system preamble with safety rules, then a default system message with about 17 behavioral bullets, then your message as a "Developer Preamble". Defaults that may need explicit override include a conversational tone with introductory statements and follow-up questions, Markdown formatting, a cap of 10 items on lists, an explanation after code, and step-by-step thinking on reasoning questions.

**Grounding is native.** Pass documents through the `documents` parameter instead of pasting text. Citations are returned as structured data with character spans and sources. Chunk documents to roughly 100 to 400 words with a few descriptive keys such as title and snippet. Hand-written citation instructions are unnecessary.

**Structured output.** `response_format` of type `json_object`, with an optional `schema` key for schema mode (not the `json_schema` type other providers use). In plain JSON mode the prompt must ask for JSON, or the model can generate an endless stream. Not supported together with `documents`.

**Prompt guidance.**

- Instructions at the beginning, with different kinds of information under `##` headers.
- Be assertive. Cohere's examples pair a positive instruction with a direct prohibition.
- Length control by paragraphs, sentence ranges, and word ranges is presented as a strength of Command A models.
- Negative few-shot examples with an explanation of why they are wrong can help. Randomize example order.
- Prompt chaining is preferred over in-prompt reasoning when a clean final label is needed.

Tool use guidance and prompt caching were not verified.

## Alibaba Qwen

**Models.** `qwen4-max` (1M context, multimodal). Alibaba's selection advice: start with `qwen3.7-plus`, use `qwen4-max` for quality, and `qwen3.8-flash` for cost. The API is compatible with OpenAI Chat Completions, OpenAI Responses, and Anthropic Messages.

**Reasoning.** Current commercial models are hybrid with thinking on by default. Older same-named models had it off, so the default flipped between generations.

- `enable_thinking` is not an OpenAI parameter; pass it through the SDK's extra body.
- `reasoning_effort` on `qwen4-max`: real levels are `low`, `high`, `xhigh`, default `high`. `medium` maps to `high`. On Qwen3.8 the levels are `low`, `medium`, `xhigh`. So `medium` means different things on adjacent generations.
- Setting both a thinking budget and an effort level is an error on current models.
- `preserve_thinking` defaults to true on current models, so prior reasoning is fed back and billed as input.
- The `/think` and `/no_think` prompt switches are documented only for one old snapshot and the Qwen3 open weights. Do not carry them forward.

**Sampling defaults change with mode.** Thinking: temperature 1.0, `top_p` 0.95, presence penalty 0. Non-thinking: temperature 0.7, `top_p` 0.8, presence penalty 1.5. The non-thinking presence penalty is unusually high and may distort tasks that need verbatim repetition, such as extraction or code, unless set to 0. That last point is an inference; the docs do not discuss it.

**Structured output.** JSON object mode returns an API error if the word "JSON" is missing from the prompt. Schema mode with `strict: true` is supported on current models.

**Caching.** Implicit by default. Explicit mode uses Anthropic-style `cache_control` markers on an OpenAI-compatible API, with up to four markers. Each marker looks back at most 20 content blocks, so long agent loops need markers that advance with the conversation.

**Prompt guidance.** The official guide is generic: a context, objective, style, tone, audience, response framework, with hash-wrapped labels and rare-symbol separators. Two points worth keeping from its case studies:

- Pick the word with one meaning. An ambiguous term in the prompt caused unreliable behavior until it was replaced.
- Put constraints beside the task they apply to instead of in a trailing limitations list.

The guide teaches manual chain of thought and predates default thinking. Treat that section as applying to non-thinking mode.

## Microsoft: Azure, MAI, Phi

**Azure's prompt engineering guide is explicitly not for reasoning models.** The page opens by saying its techniques are not recommended for reasoning models such as GPT-5 and the o-series, and its examples were tested on GPT-4. Since the current Azure OpenAI lineup is almost entirely reasoning models, treat that guide as legacy and use `openai.md` for GPT models on Azure.

Azure-specific points that still apply:

- Developer messages are functionally the same as system messages. Do not send both.
- Attempting to extract model reasoning by means other than the reasoning summary parameter is unsupported and may violate the acceptable use policy.
- Caches are not shared between Azure subscriptions.
- System message safety templates are provided as bullet lists, with the caveat that a system message influences the model and does not guarantee compliance. Layer it with content filtering.
- General points from the system message guidance that hold anywhere: give the model an "out" for missing information, put citations inline next to the claim, include a "when unsure" policy, write in second person, and test the system message with benign, boundary, and adversarial cases.

**MAI-Thinking-1** (preview). Microsoft's own reasoning model. Always reasons, with no effort parameter documented. Text only, 256K context.

- The documented parameter surface is minimal: model, messages, `max_completion_tokens`, tools, stream, and a reasoning display setting. How sampling parameters, response formats, and tool choice are handled is unverified.
- Reasoning is never shown. Request encrypted reasoning and pass the complete assistant message back in later turns.
- Detect tool calls from the message's tool calls field, not the finish reason.
- Prompt guidance is brief and general: state the goal clearly, include relevant context, provide constraints, and ask for concise final answers when no explanation is needed.

**Phi-4** (small open-weight models). Guidance lives in model cards.

- Phi-4-reasoning requires fixed sampling (`temperature` 0.8, `top_k` 50, `top_p` 0.95, sampling on) and a specific system prompt that instructs a think section followed by a solution section. It is designed and tested for math reasoning only.
- It uses a ChatML variant with a separator token.
- None of this generalizes to frontier models. It does show that for small open-weight models, the model card overrides general advice, including "temperature 0 for math" and "write your own system prompt".

## Sources

- Mistral: `https://docs.mistral.ai/guides/prompting_capabilities/`, `https://docs.mistral.ai/capabilities/reasoning/`, `https://docs.mistral.ai/getting-started/models/models_overview/`
- DeepSeek: `https://api-docs.deepseek.com/guides/thinking_mode`, `json_mode`, `kv_cache`, `tool_calls`, and `https://api-docs.deepseek.com/quick_start/parameter_settings`
- Amazon: `https://docs.aws.amazon.com/nova/latest/nova2-userguide/` (`prompting-best-practices.html`, `advanced-prompting-techniques.html`, `extended-thinking.html`)
- Cohere: `https://docs.cohere.com/docs/crafting-effective-prompts`, `advanced-prompt-engineering-techniques`, `preambles`, `reasoning`, `structured-outputs`
- Alibaba: `https://www.alibabacloud.com/help/en/model-studio/prompt-engineering-guide`, `deep-thinking`, `qwen4-max`, `qwen-structured-output`, `context-cache`
- Microsoft: `https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/prompt-engineering`, `.../openai/how-to/reasoning`, `.../foundry-models/how-to/use-foundry-models-mai-thinking`
