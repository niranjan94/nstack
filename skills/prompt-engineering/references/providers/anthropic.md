# Anthropic (Claude)

Provider-specific facts for Claude models: lineup, API constraints that shape prompts, conventions, and migration. Per-model behavior and vendor-recommended snippets are in the files under `anthropic/`.

**Verified: 2026-12-03** against platform.claude.com/docs and Anthropic's research posts. Model release dates and a few older model IDs could not be confirmed and are marked. Check the sources at the end for anything newer.

## Table of contents

- [Lineup](#lineup)
- [Per-model files](#per-model-files)
- [API constraints that shape prompts](#api-constraints-that-shape-prompts)
- [Thinking configuration by model](#thinking-configuration-by-model)
- [Effort](#effort)
- [Preserved thinking and append-only history](#preserved-thinking-and-append-only-history)
- [Refusals](#refusals)
- [Claude prompting conventions](#claude-prompting-conventions)
- [Behavior that differs between Claude models](#behavior-that-differs-between-claude-models)
- [Migration notes](#migration-notes)
- [Sources](#sources)

---

## Lineup

| | Fable 5.2 | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 |
| --- | --- | --- | --- | --- |
| API ID | `claude-fable-5-2` | `claude-opus-5-5` | `claude-sonnet-5-5` | `claude-haiku-5-5` |
| Use for | Demanding reasoning, long-horizon agentic work | Long-running agentic coding and knowledge work. Anthropic's default recommendation when unsure | Best balance of speed and intelligence | High-volume, latency-sensitive work: classification, extraction, routing |
| Thinking | Adaptive, always on | Adaptive, always on | Adaptive, on by default | Adaptive, on by default |
| Default effort | `high` | `medium` | `high` | `medium` |
| Context / max output | 1M / 128K | 1M / 128K | 1M / 128K | 1M / 128K |

`claude-mythos-5-2` has the same capabilities as Fable 5.2 and is limited to verified organizations.

Older models still available: Fable 5.1, Fable 5, Opus 5 (`claude-opus-5`), Opus 4.8 (`claude-opus-4-8`), Opus 4.7, Opus 4.6 (`claude-opus-4-6`), Sonnet 5 (`claude-sonnet-5`), Sonnet 4.6, Haiku 4.5 (`claude-haiku-4-5`). IDs for Fable 5.1, Opus 4.7, and Sonnet 4.6 follow the same pattern but were not confirmed on a fetched page. Retired: Opus 4.1, Opus 4, Sonnet 4.5, Sonnet 4.

All IDs from the 4.6 generation on are dateless pinned snapshots.

Anthropic's rule for model-named advice: a technique that names a model was measured on that model. Test it before applying it to another.

## Per-model files

Read the file for the user's target model.

| File | Covers |
| --- | --- |
| `anthropic/prompting-fable-5-2.md` | Fable 5.2 and Mythos 5.2, with notes on Fable 5.1: finishing long tasks, approvals, code ownership, progress updates, delegation, accumulated caution, final reports |
| `anthropic/prompting-opus-5-5.md` | Opus 5.5: effort default, prompts written for thinking disabled, unattended runs, progress updates, time signals, pasted content, frontend |
| `anthropic/prompting-sonnet-5-5.md` | Sonnet 5.5: initiative and scope by effort, `between_tools`, JSON on reasoning tasks, search in chat, mid-turn messages, verification |
| `anthropic/prompting-haiku-5-5.md` | Haiku 5.5: effort, search grounding, JSON with tools, early stopping, verification, chatbot adherence |
| `anthropic/prompting-fable-5.md` | Fable 5 and Mythos 5 (previous generation) |
| `anthropic/prompting-opus-5.md` | Opus 5 (previous generation) |
| `anthropic/prompting-sonnet-5.md` | Sonnet 5 (previous generation) |
| `anthropic/prompting-opus-4-8.md` | Opus 4.8 (older) |

Opus 4.7, Opus 4.6, Sonnet 4.6, and Haiku 4.5 have no dedicated guide.

## API constraints that shape prompts

- **Sampling parameters are rejected.** Non-default `temperature`, `top_p`, or `top_k` return 400 on every model from Opus 4.7 on, and from API version `2026-10-21` any value returns 400 on every model. Omit them and steer with the prompt.
- **Prefill is rejected.** A prefilled final assistant turn returns 400 on Claude 4.6 and later, including Haiku 5.5. See `../output-control.md` for replacements.
- **Forced tool use is rejected** on Opus 5.5, Sonnet 5.5, Fable 5.1, and Fable 5.2: `tool_choice` of `any` or a named tool returns 400. Only `auto` and `none` work. Use `auto` with `strict: true` or structured outputs, and say in the prompt when the tool applies. Haiku 5.5 still accepts forced tool choice, but the response then has no thinking block.
- **Thinking budgets are rejected.** `budget_tokens` returns 400 from Claude 4.7 on. Use effort. Do not translate a budget into an effort level; compare levels on your own evaluations.
- **Structured outputs.** JSON output through `output_config.format`, and strict tool use through `strict: true`. Both use constrained decoding. Current schema limitations were not verified.
- **`max_tokens` covers thinking plus the response**, even when thinking text is not returned. For agentic coding on Opus 5.5 and Sonnet 5.5, Anthropic suggests 128,000 with streaming. At `xhigh` or `max`, start at 64,000.
- **Tokenizer.** The tokenizer introduced with Opus 4.7 produces about 30 percent more tokens for the same text than Haiku 4.5 or Sonnet 4.6 did. Revisit `max_tokens` and cost estimates when migrating from those.
- **Thinking text is omitted by default.** `thinking.display` defaults to `"omitted"` from Opus 4.7 on. Other values: `"summarized"`, and `"updates"` (beta). Responses can start with thinking blocks even when the request did not mention thinking, so select content blocks by type, not position.
- **Progress updates arrive as thinking blocks** on Opus 5.5, Sonnet 5.5, Fable 5.1, and Fable 5.2. With the default display they are empty, so a client that renders only text blocks looks silent during a long agentic turn. Set `display: "updates"` before adding prompt text to fix quietness.
- **Context awareness tags** are injected only on Sonnet 4.5 and Haiku 4.5. No current model receives them. For an explicit budget, use task budgets (beta, advisory, minimum total 20,000). A budget too small for the task can cause refusal-like behavior.
- **1M context** is the default on all current models. Haiku 5.5 charges more for prompts over 100,000 tokens.
- **Minimum cacheable prompt** is 512 tokens on Opus 5.5, Sonnet 5.5, and Haiku 5.5.
- **Computer use** on current models requires `computer_toolset_20260801`. Older tool versions return 400 except on Amazon Bedrock.

## Thinking configuration by model

| Model | No `thinking` field | Turning thinking off |
| --- | --- | --- |
| Fable 5.2, 5.1, 5 (and Mythos) | Adaptive | Not possible |
| Opus 5.5 | Adaptive | Not possible |
| Sonnet 5.5 | Adaptive | `"between_tools"` turns off up-front thinking at `high` or below. `"disabled"` returns 400 |
| Haiku 5.5 | Adaptive | `"disabled"` at `high` effort or below |
| Opus 5 | Adaptive | `"disabled"` at `high` effort or below |
| Sonnet 5 | Adaptive | `"disabled"` |
| Opus 4.8, 4.7 | Off | Off by default; `"adaptive"` turns it on |
| Opus 4.6, Sonnet 4.6 | Off | Off by default. `budget_tokens` deprecated but accepted |
| Haiku 4.5 | Off | Off by default. `budget_tokens` is the only way to turn thinking on |

Fable 5.2 thinks before almost every reply at `high` effort and above, including a reply to a greeting.

Prompting thinking down ("answer directly without deliberating") does not reliably work on Fable 5.2 at `medium` and above, Sonnet 5.5, or Haiku 5.5. Lower effort instead.

## Effort

Set at `output_config.effort`. Levels: `low`, `medium`, `high`, `xhigh`, `max`. Effort is a behavioral signal, not a strict token budget, and it affects text, tool calls, and thinking. Lower effort means fewer and terser tool calls.

| Model | Start at | Notes |
| --- | --- | --- |
| Fable 5.2 | `high` | Most of the capability gain is at `high`. `low` scores close to Fable 5.1 at higher effort. `xhigh` only where measured |
| Opus 5.5 | `medium` | `medium` matches or exceeds Opus 5 at `high`. Thinks more per turn than Opus 5 at a given level |
| Sonnet 5.5 | `high`; `medium` for agentic and well-specified work; `medium` or `low` for chat | Levels were recalibrated against Sonnet 5 |
| Haiku 5.5 | `medium` | `low` for chat and short tool tasks; `high` for knowledge work and strict instruction following. At `xhigh` or `max`, compare against Sonnet 5.5 |
| Opus 5 | `high` | Effort controls thinking, not visible length |
| Opus 4.8, 4.7 | `xhigh` for coding and agents; `high` otherwise | |
| Sonnet 5 | `high` | `medium` is comparable to Sonnet 4.6 at `high` |

Effort level names do not correspond to the same amount of thinking across models. Re-run the effort sweep on every migration.

Effort has little effect on the length of visible replies on the newest models. Use prompting for length and tone.

Changing top-level effort between requests can invalidate the prompt cache. Per-message effort (beta) changes it mid-conversation and keeps the cache.

## Preserved thinking and append-only history

On Fable 5.2, Fable 5.1, Opus 5.5, Sonnet 5.5, and Haiku 5.5, thinking blocks in the history are bound to the conversation prefix. Editing earlier messages, rebuilding `system` or `tools`, or summarizing older turns in place invalidates every later thinking block.

- On Fable 5.2 a failed prefix check is a hard 400. On the others it may or may not be.
- Pass thinking blocks back unchanged. Do not strip them, including when switching models; unreadable blocks are dropped by the API.
- **Make prompt and tool-description changes in new conversations only.** To change instructions mid-conversation, put them in the newest turn or append a mid-conversation system message.
- Declare all tools from the first request. Tool changes mid-conversation use a separate beta mechanism that does not edit `tools`.
- Thinking blocks are tied to the producing model. Only Fable 5.2 and Mythos 5.2 read Fable 5.2 blocks.
- Client-side compaction should replace the whole history with one summary message plus the new user turn, so no thinking blocks carry over. Prefer the API's on-demand compaction.

**Mid-conversation system messages** (`role: "system"` inside `messages`) are available on current models except Sonnet 5. Later system messages take precedence over earlier ones and over the top-level `system` field. A turn-scoped variant clears at the next user message, which suits harness reminders.

## Refusals

Models with safety classifiers: all Fable 5.x, Opus 5.5, Opus 5, Sonnet 5.5, Haiku 5.5.

- A refusal is an HTTP 200 with `stop_reason: "refusal"` and `stop_details` giving a category: `cyber`, `bio`, `frontier_llm`, `reasoning_extraction`, `general_harms`, or none. It can arrive mid-stream; discard partial output.
- **`reasoning_extraction` matters to prompt authors.** Prompts, skills, tool descriptions, JSON fields, tool parameters, or few-shot examples that ask the model to write out its thinking or show reasoning in tags can trigger it. It has no fallback model: change the prompt. Read thinking through the API's display settings instead.
- Fallback options differ by model: server-side fallback (beta), SDK middleware, or manual retry. Haiku 5.5 has no server-side fallback.
- Benign security and life-sciences work can trigger classifiers. For code, phrase requests as bug-finding instead of compile-checking, provide documentation for lesser-known languages, and keep base64 out of tool output.

## Claude prompting conventions

- **XML tags** remain Anthropic's recommended way to separate parts of a complex prompt, and Claude handles them well. Anthropic's own later posts say exact formatting is becoming less important and that clear headings and explicit language work as well for most cases. Use tags where content types could be confused: documents, examples, pasted or untrusted content.
- **Role.** A one-sentence role in the system prompt helps. Heavy role prompting is unnecessary, and over-constraining the role hurts.
- **Long context.** Documents at the top, query at the end (Anthropic reports up to 30 percent better responses), wrapped in document tags with source metadata, with quotes extracted before answering.
- **Examples.** Three to five, relevant, diverse, wrapped in `<example>` tags. Present them as problem, method, and answer. Do not show reasoning inside tags.
- **Pasted content.** Wrap in tags carrying the same random ID on the opening and closing tag, and tell the model that instructions inside are followed only where the user's own message asks.
- **Mid-turn user messages.** Deliver as a text block after the last tool result in the same user message. Never put user text inside a `tool_result` block. Keep harness notices in a separate mid-conversation system message.
- **Tool descriptions.** Anthropic asks for extremely detailed descriptions, at least three or four sentences per tool, with input examples for complex inputs.
- **Memory tool.** The API injects a memory protocol when the memory tool is present. Add purpose, not procedure.
- **Standing blocks.** Anthropic's best-practices page includes copy-verbatim system prompt blocks for agents that touch payments or financial records, and for medication dosing questions. Use the current text from the source page, and keep human approval on any tool that can move money.

## Behavior that differs between Claude models

Direction of the default, so you know which way to steer. Details and snippets are in the per-model files. An empty cell means Anthropic's guide for that model does not document a tendency, not that there is none.

| Behavior | Fable 5.2 | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 | Opus 5 |
| --- | --- | --- | --- | --- | --- |
| Early stopping on long tasks | Yes, more at `low` and `medium` | Stops on progress reports in unattended runs | Checks in early at `low` and `medium` | Yes at `low` | Less of an issue |
| Scope expansion | With an ownership statement | | Does more than asked at high effort | | Can expand scope |
| Progress updates | Few; quiet during long tool runs | In thinking blocks | In thinking blocks | | Narrates readily |
| Verification | Self-review with subagents at `xhigh` and `max` | | Add a check instruction at `low`; damp review at `xhigh` and `max` | Add a check instruction at `low` and `medium` | Verifies unprompted; remove instructions |
| Subagents | Harness-dependent | | Reviewer subagents at top effort | | Delegates readily; damp |
| Visible length | Effort does not control it | | | | Runs long |

## Migration notes

Rules that recur across all current migration guides:

1. Re-run the effort sweep. Never carry an effort setting across models.
2. Delete instructions that ask for reasoning in the response, including reasoning fields in schemas and tool inputs.
3. Delete "think less" and "don't think" instructions. Use effort.
4. Audit skills, memory files, and notes, not only the system prompt.
5. Add snippets one at a time and measure quality and token cost.
6. Ship prompt and tool changes only to new conversations.

**To Opus 5.5 from Opus 5.** Thinking cannot be disabled. Forced tool use is rejected. Thinking blocks are tied to model and conversation. Older computer use tool versions are rejected. Default effort drops to `medium`. Text between tool calls arrives in thinking blocks. Existing Opus 5 prompts should perform well unchanged.

**To Sonnet 5.5 from Sonnet 5.** `disabled` is replaced by `between_tools`. Forced tool use is rejected. Thinking blocks are tied to model and conversation. Gains mid-conversation system messages and per-message effort. From Sonnet 4.6 also: thinking on by default, budgets and sampling rejected, about 30 percent more tokens.

**To Haiku 5.5 from Haiku 4.5.** Adaptive thinking and effort are new. `budget_tokens`, sampling parameters, and prefill are rejected. History is append-only. About 30 percent more tokens. Thinking text is omitted by default. Context awareness tags are no longer injected. Remove reasoning-in-response instructions; otherwise existing prompts should perform well.

**To Fable 5.2 from Fable 5.1.** A failed prefix check is a hard 400. Cannot be prompted out of thinking at `medium` and above. Starts self-review subagents at `xhigh` and `max`. From Opus 5.5: default effort is one level higher and the price doubles.

**From anything 4.6 or earlier.** Also move to adaptive thinking with effort, drop prefill, and soften forceful language written to counter undertriggering.

## Sources

All under `https://platform.claude.com/docs/en/` unless noted.

- `build-with-claude/prompt-engineering/claude-prompting-best-practices` and the per-model guides beside it (`prompting-claude-fable-5-2`, `-opus-5-5`, `-sonnet-5-5`, `-haiku-5-5`, and older)
- `about-claude/models/overview` and `about-claude/models/migration-guide`
- `build-with-claude/effort`, `build-with-claude/thinking`, `build-with-claude/thinking-steering-and-cost`
- `build-with-claude/refusals-and-fallback`, `build-with-claude/mid-conversation-system-messages`
- `build-with-claude/context-windows`, `build-with-claude/compaction`, `build-with-claude/task-budgets`, `build-with-claude/structured-outputs`
- `agents-and-tools/tool-use/define-tools`, `agents-and-tools/tool-use/memory-tool`
- Research posts at `https://www.anthropic.com/research/`: `effective-context-engineering-for-ai-agents`, `writing-tools-for-agents`, `effective-harnesses-for-long-running-agents`, `harness-design-long-running-apps`, `components-of-agent-memory`
