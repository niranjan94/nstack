# Prompting Claude Sonnet 5

Behavioral differences and prompting patterns for Claude Sonnet 5: effort, adaptive thinking defaults, tool use, and migration from Claude Sonnet 4.6.

**Previous-generation model.** This file reflects Anthropic's guide for this model and was spot-checked against the current guide by section heading on 2026-12-03. For current models and the API constraints shared by all Claude models, see `../anthropic.md`.

## Table of contents

- [Positioning](#positioning)
- [Response length and verbosity](#response-length-and-verbosity)
- [Calibrating effort and thinking depth](#calibrating-effort-and-thinking-depth)
- [Tool use triggering](#tool-use-triggering)
- [User-facing progress updates](#user-facing-progress-updates)
- [More literal instruction following](#more-literal-instruction-following)
- [Tone, style, and sampling parameters](#tone-style-and-sampling-parameters)
- [Design and frontend defaults](#design-and-frontend-defaults)
- [Interactive coding products](#interactive-coding-products)
- [Code review harnesses](#code-review-harnesses)
- [Computer use](#computer-use)

---

## Positioning

Sonnet 5 has particular strengths in coding and agentic tasks. It performs well out of the box on existing Sonnet 4.6 prompts. API changes from Sonnet 4.6: adaptive thinking on by default, sampling parameters not accepted, manual extended thinking removed, and a new tokenizer.

## Response length and verbosity

Sonnet 5 calibrates response length to task complexity rather than a fixed verbosity: shorter answers on simple lookups, longer on open-ended analysis. To decrease verbosity:

```
Provide concise, focused responses. Skip non-essential context, and keep examples minimal.
```

Positive examples showing appropriate concision are more effective than negative instructions.

## Calibrating effort and thinking depth

Effort defaults to `high` (same as Sonnet 4.6). Raise to `xhigh` for the hardest coding and agentic tasks:

| Level | Use case |
|-------|----------|
| `max` | Absolute maximum capability, no constraints on token spending |
| `xhigh` | Recommended for the hardest coding and agentic use cases |
| `high` | The default; balances token usage and intelligence for most use cases |
| `medium` | Cost-sensitive use cases trading off some intelligence |
| `low` | Short, scoped tasks and latency-sensitive workloads that are not intelligence-sensitive |

**Cross-model mapping when migrating:** Sonnet 5 at `medium` is comparable in intelligence to Sonnet 4.6 at `high`; Sonnet 5 at `high` is comparable to Sonnet 4.6 at `max`. When benchmarking, match by observed thinking length rather than effort name.

Sonnet 5 respects effort levels strictly, especially at the low end. At `low` and `medium` it scopes work to what was asked. If you observe shallow reasoning on complex problems, raise effort rather than prompting around it. If you must stay at `low` for latency:

```
This task involves multistep reasoning. Think carefully through the problem before responding.
```

**Adaptive thinking is on by default** -- requests without a `thinking` field run with adaptive thinking (a change from Sonnet 4.6, where the same requests ran without thinking). To turn thinking off entirely, pass `thinking: {type: "disabled"}`. If you previously ran Sonnet 4.6 with thinking off, try thinking on at lower effort levels instead.

Thinking triggering is steerable if the model emits thinking blocks more often than you'd like:

```
Thinking adds latency and should only be used when it will meaningfully improve answer
quality, typically for problems that require multistep reasoning. When in doubt, respond
directly.
```

Manual extended thinking (`thinking: {type: "enabled", budget_tokens: N}`) returns a 400 error on Sonnet 5. Use adaptive thinking with effort.

**max_tokens headroom:** `max_tokens` is a hard limit on total output (thinking plus response text). At `high`/`xhigh`/`max` effort, leave headroom; a tight budget can produce a response that is almost entirely thinking followed by a truncated answer and `stop_reason: "max_tokens"`. Also, Sonnet 5 uses a **new tokenizer producing approximately 30% more tokens for the same text**, so `max_tokens` limits tuned for Sonnet 4.6 may truncate equivalent output.

## Tool use triggering

Sonnet 5 is more agentic than Sonnet 4.6 by default: it reaches for tools and runs self-verification loops more readily. With thinking disabled, it is *less* likely to reach for tools or consider searching -- if you rely on tool calls with thinking off, add an explicit nudge in the system prompt. Effort is also a lever: `high` or `xhigh` show substantially more tool usage in agentic search and coding. For specific tools (e.g., web search), clearly describe why and how the model should use them.

## User-facing progress updates

Sonnet 5 provides regular, higher-quality updates throughout long agentic traces on its own. Remove scaffolding that forces interim status messages ("After every 3 tool calls, summarize progress"). If updates aren't calibrated to your use case, describe what they should look like and give examples.

## More literal instruction following

Sonnet 5 interprets prompts literally and explicitly, particularly at lower effort. It does not silently generalize an instruction across items or infer requests you didn't make. Upside: precision and predictable pipeline behavior. If you need broad application, state the scope explicitly ("Apply this formatting to every section, not just the first one").

## Tone, style, and sampling parameters

Prose style may shift from Sonnet 4.6; re-evaluate style prompts against the new baseline. For a warmer voice:

```
Use a warm, collaborative tone. Acknowledge the user's framing before answering.
```

**Setting `temperature`, `top_p`, or `top_k` to a non-default value returns a 400 error on Sonnet 5.** This constraint is new for Sonnet-class models. Remove these parameters when migrating and use system-prompt instructions to guide tone and variety instead.

## Design and frontend defaults

Sonnet 5 may settle into a consistent default visual style on open-ended frontend briefs, which can feel off for dashboards, dev tools, fintech, healthcare, or enterprise apps. Generic instructions ("don't use that color") shift it to a different fixed palette rather than producing variety. Two reliable approaches:

1. **Specify a concrete alternative** -- explicit palette hexes, typography, layout, and motion specs are followed precisely.
2. **Have the model propose options before building.** Because `temperature` is not accepted, this is the recommended way to get meaningfully different design directions across runs:

```
Before building, propose 4 distinct visual directions tailored to this brief (each as: bg hex
/ accent hex / typeface, plus a one-line rationale). Ask the user to pick one, then implement
only that direction.
```

To steer away from the "AI slop" aesthetic, include a short directive in the system prompt:

```
<frontend_aesthetics>
NEVER use generic AI-generated aesthetics like overused font families (Inter, Roboto, Arial,
system fonts), cliched color schemes (particularly purple gradients on white or dark
backgrounds), predictable layouts and component patterns, and cookie-cutter design that lacks
context-specific character. Use unique fonts, cohesive colors and themes, and animations for
effects and micro-interactions.
</frontend_aesthetics>
```

## Interactive coding products

Token usage differs between autonomous single-turn agents and interactive multi-turn ones. To maximize performance and token efficiency: use `xhigh` or `high` effort, add autonomous features like an auto mode, and reduce required human interactions -- specify task, intent, and constraints upfront in the first turn. Ambiguous prompts conveyed progressively over many turns reduce token efficiency and sometimes performance.

## Code review harnesses

If your review harness was tuned for an earlier model, you may initially see lower recall on Sonnet 5. This is a harness effect, not a capability regression: prompts saying "only report high-severity issues," "be conservative," or "don't nitpick" are followed faithfully -- same investigation depth, fewer findings reported. Recommended language:

```
Report every issue you find, including ones you are uncertain about or consider low-severity.
Do not filter for importance or confidence at this stage - a separate verification step will
do that. Your goal here is coverage: it is better to surface a finding that later gets
filtered out than to silently drop a real bug. For each finding, include your confidence
level and an estimated severity so a downstream filter can rank them.
```

For single-pass self-filtering, be concrete about the bar: "report any bugs that could cause incorrect behavior, a test failure, or a misleading result; only omit nits like pure style or naming preferences." Validate recall/F1 gains against a subset of your evals.

## Computer use

Sonnet 5 supports the `computer_20251124` tool version. Computer use works across resolutions up to 2576px / 3.75MP; 1080p balances performance and cost, with 720p or 1366x768 as lower-cost options. Effort settings also help tune behavior.
