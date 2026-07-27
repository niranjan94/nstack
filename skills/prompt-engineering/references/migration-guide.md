# Migration Guide

Guidance for migrating prompts between Claude generations, up through Opus 5, Sonnet 5, and the Fable 5 / Mythos 5 family.

## Table of contents

- [Per-model guidance files](#per-model-guidance-files)
- [General migration to the current generation](#general-migration-to-the-current-generation)
- [budget_tokens across models](#budget_tokens-across-models)
- [Migrating to Claude Opus 5 from Opus 4.8](#migrating-to-claude-opus-5-from-opus-48)
- [Migrating to Claude Sonnet 5 from Sonnet 4.6 or earlier](#migrating-to-claude-sonnet-5-from-sonnet-46-or-earlier)
- [Migrating to Claude Fable 5 / Mythos 5](#migrating-to-claude-fable-5--mythos-5)
- [Sonnet 4.5 to 4.6](#sonnet-45-to-46)
- [Vision capabilities](#vision-capabilities)

---

## Per-model guidance files

Four models behave distinctly enough to warrant dedicated guidance, bundled in this skill:

- `prompting-fable-5.md` -- Fable 5 / Mythos 5: effort levels, instruction following, long-run progress claims, memory systems, `reasoning_extraction` refusals
- `prompting-opus-5.md` -- Opus 5: response verbosity, over-verification, task scoping, subagent damping, thinking-disabled artifacts
- `prompting-opus-4-8.md` -- Opus 4.8: effort calibration, tool-use triggering, literal instruction following, design defaults, code review harnesses
- `prompting-sonnet-5.md` -- Sonnet 5: adaptive-thinking default, effort mapping, new tokenizer, sampling parameter removal

## General migration to the current generation

Key changes when migrating from earlier generations:

1. **Be specific about desired behavior** -- describe exactly what you'd like in the output.

2. **Frame instructions with modifiers** -- instead of "Create an analytics dashboard", use "Create an analytics dashboard. Include as many relevant features and interactions as possible. Go beyond the basics to create a fully-featured implementation."

3. **Request features explicitly** -- animations and interactive elements should be explicitly requested.

4. **Update thinking configuration** -- current models use adaptive thinking (`thinking: {type: "adaptive"}`) with the `effort` parameter instead of manual `budget_tokens`. See the table below and `thinking-reasoning.md` for per-model defaults.

5. **Migrate away from prefilled responses** -- no longer supported starting with the Claude 4.6 models and Mythos Preview (returns a 400 error). See `output-formatting.md` for alternatives.

6. **Tune anti-laziness prompting** -- previous prompts encouraging thoroughness or aggressive tool use may cause overtriggering. Dial back forceful language ("CRITICAL: You MUST..." -> "Use this tool when...").

## budget_tokens across models

`budget_tokens` is being retired. Migrate any prompt that sets it toward adaptive thinking plus `effort`:

| Models | `budget_tokens` status |
|--------|------------------------|
| Sonnet 4.5 and earlier | Supported (manual extended thinking) |
| Opus 4.6, Sonnet 4.6 | Functional but deprecated; prefer adaptive thinking |
| Opus 4.7, Opus 4.8, Opus 5, Sonnet 5, Fable 5, Mythos 5 | Returns a 400 error; use `effort` for depth and `max_tokens` for a hard ceiling |

## Migrating to Claude Opus 5 from Opus 4.8

Opus 5 performs well out of the box on existing Opus 4.8 prompts. Changes worth making:

1. **Thinking is on by default.** Requests without a `thinking` field run with adaptive thinking. Disabling thinking is only possible at effort `high` or lower, and running disabled risks visible-output artifacts (tool calls as text, internal XML tags) -- prefer thinking on at lower effort. See `prompting-opus-5.md`.
2. **Remove verification and double-check instructions.** Opus 5 verifies and self-corrects unprompted; carried-over instructions cause over-verification and wasted tokens. Remove rather than rewrite.
3. **Prompt for conciseness explicitly.** Default responses run longer, and effort does not reliably shorten visible output (it controls thinking). Add length calibration for both conversation and written deliverables.
4. **Re-run an effort sweep.** `low` and `medium` produce strong quality at a fraction of the cost; effort defaults carried over from prior models are probably wrong.
5. **Damp subagent spawning** if cost-sensitive -- Opus 5 delegates more readily.
6. **1M token context window** is now both the default and maximum.
7. **Review-harness recall:** ask for full coverage and filter downstream; conservative reporting instructions are followed literally. See `tool-use.md`.

## Migrating to Claude Sonnet 5 from Sonnet 4.6 or earlier

1. **Adaptive thinking is on by default** (Sonnet 4.6 ran without thinking when the field was omitted). To disable: `thinking: {type: "disabled"}`. If you ran 4.6 with thinking off, try thinking on at lower effort instead.
2. **Manual extended thinking is removed** -- `budget_tokens` returns a 400 error.
3. **Sampling parameters are not accepted** -- `temperature`, `top_p`, or `top_k` at non-default values return a 400 error. Remove them; steer tone and variety via the system prompt (e.g., propose-N-design-directions for frontend variety).
4. **New tokenizer: ~30% more tokens for the same text.** Revisit `max_tokens` limits tuned for 4.6 -- they may truncate equivalent output. `max_tokens` caps thinking plus response text.
5. **Effort mapping:** Sonnet 5 at `medium` is comparable to 4.6 at `high`; Sonnet 5 at `high` is comparable to 4.6 at `max`. Benchmark by observed thinking length, not effort name.
6. **More agentic by default** -- reaches for tools and self-verification loops more readily; with thinking disabled, tool triggering drops.

## Migrating to Claude Fable 5 / Mythos 5

1. **Adaptive thinking only, always on.** Thinking output is summarized-only; no extended thinking budgets.
2. **Longer turns.** Requests can run many minutes at higher effort; autonomous runs for hours. Adjust client timeouts, streaming, and progress UX; consider async check-ins over blocking.
3. **Handle refusals.** Safety classifiers target offensive cybersecurity, biology/life-sciences content, and reasoning extraction; benign work can trigger them. Configure fallback to Opus 4.8 and handle `stop_reason: "refusal"`.
4. **Audit for show-your-thinking instructions.** Prompts telling the model to echo or explain its internal reasoning as response text can trigger `reasoning_extraction` refusals. Read structured `thinking` blocks instead.
5. **Refactor prescriptive skills and prompts.** Instructions written for prior models are often too prescriptive and can degrade output; test whether default behavior is better before porting them.
6. **Start harder.** Assign tasks above what you'd give prior models; testing only simple workloads undersells the capability range.

See `prompting-fable-5.md` for the full pattern catalog (progress grounding, memory systems, send-to-user tool, parallel subagents).

## Sonnet 4.5 to 4.6

Sonnet 4.6 defaults to effort level `high` (Sonnet 4.5 had no effort parameter). You may experience higher latency with the default; `medium` suits most applications, `low` for high-volume or latency-sensitive workloads. Set a large max output token budget (64k recommended) at medium or high effort.

`budget_tokens` still works on 4.6 but is deprecated -- prefer adaptive thinking:

```python
client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=64000,
    thinking={"type": "adaptive"},
    output_config={"effort": "high"},
    messages=[{"role": "user", "content": "..."}],
)
```

Adaptive thinking is particularly worthwhile for autonomous multi-step agents, computer use agents, and bimodal workloads (mix of easy and hard tasks where adaptive skips thinking on simple queries).

**When to use Opus instead:** for the hardest, longest-horizon problems (large-scale migrations, deep research, extended autonomous work), reach for Opus 5 or Fable 5.

## Vision capabilities

The current Opus models have improved vision, especially with multiple images, and these gains carry over to computer use. They can analyze videos by breaking them into frames.

- **Crop tools give consistent uplift.** Give Claude a crop tool or skill so it can "zoom" into relevant regions. Fable 5 is explicitly trained to use bash and crop tools on flipped, blurry, or noisy images.
- **Opus 5:** strong on charts, documents, diagrams, and UI replication. Re-validate prompt-side vision workarounds tuned for prior models -- they may no longer be needed. Iterative analyze-crop-verify tool loops are a more cost-effective lever than thinking alone.
- **Computer use:** works up to 2576px / 3.75MP; 1080p balances performance and cost, 720p or 1366x768 for cost-sensitive workloads.

For frontend design defaults and the anti-"AI slop" snippet, see the per-model files (`prompting-opus-4-8.md`, `prompting-sonnet-5.md`).
