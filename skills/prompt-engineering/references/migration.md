# Migration

How to move a working prompt to a newer model from the same provider, or to a different provider. The method is the same for both; the checklists differ.

## Table of contents

- [Method](#method)
- [What to strip from older prompts](#what-to-strip-from-older-prompts)
- [Audit everything that reaches the model](#audit-everything-that-reaches-the-model)
- [API changes that break requests](#api-changes-that-break-requests)
- [Changes that fail silently](#changes-that-fail-silently)
- [Porting between providers](#porting-between-providers)
- [Per-provider migration notes](#per-provider-migration-notes)

---

## Method

Anthropic, OpenAI, and Google publish the same procedure in different words.

1. **Change the model first and keep the prompt identical.** Make only the API changes needed for the request to succeed.
2. **Pin the reasoning level to the old effective behavior**, then set it explicitly. Defaults move between generations in both directions. If the old model ran with no reasoning by default and the new one defaults to medium, the comparison is not like for like.
3. **Run your evaluations** before touching the prompt. Use real cases, especially ones that failed before.
4. **Change one thing at a time.** If the model, the effort level, the prompt, and the tools all change together, you cannot tell which change caused a difference.
5. **Try removing before adding.** New models usually need less scaffolding. Delete an old instruction, re-run, and keep the deletion if nothing regressed.
6. **Add the smallest instruction that fixes a measured regression**, and measure its token cost as well as its effect.
7. **Sweep the reasoning level.** Test the default, one level below, and one above. Newer models often hold quality at a lower level.
8. **Ship prompt changes to new conversations**, not to conversations already in progress.

Do not rewrite a working prompt stack all at once, and do not skip straight to a rewrite because the model is new.

Several labs ship migration tooling for coding agents (Anthropic's `/claude-api migrate`, OpenAI's docs skill, Google's API skill). These handle API changes well and do not replace steps 3 to 7.

## What to strip from older prompts

Instructions written to push older models tend to cause the opposite problem on current ones. Candidates for removal, each of which should be tested:

| Old instruction | Why it now hurts |
| --- | --- |
| "Think step by step", "plan before answering", "explain your reasoning" | Reasoning is native. Redundant at best; on some providers, asking for reasoning in the output triggers refusals |
| "CRITICAL", "YOU MUST", all-caps rules, repeated warnings | Over-application: one rule dominates, tools fire constantly |
| "Be thorough", "leave nothing out", "always search" | Over-exploration, repeated searches, long latency |
| "Be concise" on an already concise model | Answers become too thin |
| Long anti-markdown or anti-bullet blocks | Suppress structure the content needs on models that already format lightly |
| Step-by-step procedures for tasks the model can plan | Narrow the search space and make output mechanical |
| "Double-check your answer", "add a verification step" | Over-verification on models that check their own work. Still needed on some models at low effort |
| "Summarize progress every N tool calls" | Unnecessary where the model reports on its own, and noisy |
| Instructions not to think | Do not work reliably, and can cause internal markup to leak |
| Standing instructions to delegate, or never to delegate | Subagent appetite changed; retest |
| Token budgets or countdowns shown in the prompt | Cause early wrap-up or spending to the number |
| Schema definitions in the prompt | Redundant with schema-constrained output |
| The current date | Injected by some platforms. Still needed on others when a search tool is present |
| Repeated "ask first" rules | Approval requests for safe actions |
| Workarounds for a specific old model's quirks | The quirk is gone; the workaround remains as noise |

The pattern behind the table: every instruction encodes an assumption about what the model gets wrong. Check whether the assumption still holds.

## Audit everything that reaches the model

The system prompt is only part of what the model reads. Review all of it:

- System or developer prompt.
- Tool names, descriptions, and parameter descriptions.
- Output schemas, including field descriptions and any `reasoning` fields.
- Few-shot examples, including any that show reasoning.
- Skills, instruction files such as `AGENTS.md`, and rule directories.
- Memory files and notes the agent has accumulated.
- Harness-injected text: reminders, budget notices, continuation messages.
- Subagent briefs and the subagent tool description.

Newer models follow these more closely, so a stale or conflicting line that an older model skimmed past can now change behavior. Look specifically for contradictions between layers.

## API changes that break requests

Check each of these against the target model. The matrix has current status per provider.

- **Sampling parameters.** `temperature`, `top_p`, `top_k`, penalties, and `logprobs` are rejected or ignored on most current flagships. Remove them and replace their purpose: explicit rules and schemas for determinism, an options-first prompt for variety.
- **Reasoning configuration.** Token budgets for thinking have been replaced by named effort levels on Anthropic, OpenAI, and Google. Do not convert a budget to a level by formula.
- **Disabling reasoning.** Not possible on several current flagships. A prompt written for a non-reasoning model needs review, not only a config change.
- **Prefill.** Rejected on current Claude and Gemini models. See `output-control.md` for replacements.
- **Forced tool choice.** Rejected on most current Claude models and on DeepSeek in thinking mode.
- **Output cap.** Reasoning shares the cap on most providers. Raise small caps. A newer tokenizer may also produce more tokens for the same text.
- **Endpoint.** Tool calling with reasoning requires the Responses-style API on current OpenAI and xAI models. Chat Completions is deprecated or limited there.
- **Role names.** `developer` versus `system`, and where durable instructions must be placed.
- **Response shape.** Responses may begin with reasoning blocks, and content may be a list of typed items instead of a string. Select by type, not by position.
- **Refusals.** Some models return a refusal as a normal response with a distinct stop reason. Handle it explicitly.
- **Timeouts.** Hard requests can take many minutes. Raise client timeouts or use streaming or background mode.
- **Tool versions.** Built-in tools such as computer use are versioned and older versions are rejected.
- **Caching.** Mechanics and billing change between generations: explicit caching removed on Gemini 4, cache writes billed on recent OpenAI models.

## Changes that fail silently

These do not raise errors and are easy to miss:

- **Default reasoning level changed.** Same code, different depth, different cost.
- **Effort names remapped.** A level the model does not support is silently mapped to another on some providers.
- **Sampling parameters ignored.** The request succeeds and the setting does nothing.
- **Reasoning dropped from history.** Custom history handling that worked on the old model now discards reasoning, and quality degrades over long sessions with no error.
- **Instruction placement semantics changed.** A field that used to hold the system prompt is now treated as turn-scoped and uncached (OpenAI's top-level `instructions` on GPT-6.2).
- **Default verbosity or initiative flipped.** Style instructions now over-correct.
- **Tokenizer changed.** Costs and truncation shift for identical text.
- **Image resolution default changed.** Token use rises with no code change.

After a migration, verify the effective configuration, not just the absence of errors: check reported reasoning tokens, cache hit counts, and stop reasons on real requests.

## Porting between providers

A prompt tuned for one lab's model will run on another's and will usually underperform until tuned. xAI's guidance puts it directly: spend comparable effort tuning for the new model before comparing scores.

**Carry over unchanged:**

- The task description, goal, success criteria, and constraints.
- Domain context and reference material.
- Examples, after checking they do not contain reasoning traces or provider-specific markup.
- The delimiter scheme. Markdown headings and XML-style tags both work across current frontier models.

**Translate:**

- **Instruction role and placement.** System prompt on Claude, first `developer` message on OpenAI and Meta, `system_instruction` on Gemini.
- **Reasoning level.** There is no equivalence table between providers. Start at the target provider's recommended default and sweep.
- **Structured output.** Parameter shape and supported schema subset differ. Re-validate the schema.
- **Tool definitions.** Field names and nesting differ slightly. Strictness guarantees differ: always on for xAI, opt-in for OpenAI and Anthropic, not guaranteed for Meta tool arguments.
- **History handling.** Rebuild according to the target provider's rules for reasoning artefacts. Do not replay one provider's reasoning items to another.
- **Caching.** Explicit breakpoints versus automatic, cache key scoping, and what the provider serializes first.
- **Output cap.** Whether it includes reasoning.

**Re-derive by testing:**

- **Behavioral snippets.** Persistence, scope, verbosity, and delegation instructions were tuned to counter one model's tendencies. The new model may err the other way. Remove them all, observe the new model's defaults, and add back only what is needed.
- **Emphasis.** A prompt softened for one model may need firmer structure on a smaller model, and the reverse.
- **Tool description length and detail.**
- **Whether examples help.**

**Remove:**

- Provider-specific markup that has meaning on the source model: special tokens, channel names, tool-call tag names, and tags that mimic the model's own wire format.
- References to the old model's name, features, or tool names.
- Workarounds for the old provider's API limits.

**Compatibility endpoints** deserve suspicion. Several providers accept OpenAI-style or Anthropic-style requests, but parameter support is partial: some fields are ignored, some are remapped, and reasoning often cannot be carried across turns. A request that succeeds through a compatibility layer may be running in a reduced mode. Prefer the provider's native API for anything agentic.

**Multi-model systems.** When mapping a tiered design to another provider, map tier to tier (flagship, mid, small) instead of collapsing everything onto one model. The provider files list each lab's tiers.

## Per-provider migration notes

Each provider file has a migration section with the generation-specific changes:

- `providers/anthropic.md`: to Claude Opus 5.5, Sonnet 5.5, Haiku 5.5, and Fable 5.2.
- `providers/openai.md`: across GPT-5.x and GPT-6.x, including the reasoning default flips.
- `providers/google.md`: Gemini 2.5 to 3 to 4.
- `providers/xai.md`, `providers/meta.md`, `providers/others.md`: retirements and renamed families.
