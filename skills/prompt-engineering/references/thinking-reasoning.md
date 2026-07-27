# Thinking and Reasoning

Guidance on configuring and steering Claude's thinking capabilities, including adaptive thinking, per-model defaults, the effort parameter, and overthinking control.

## Table of contents

- [Adaptive thinking](#adaptive-thinking)
- [Per-model thinking defaults](#per-model-thinking-defaults)
- [Extended thinking and budget_tokens deprecation](#extended-thinking-and-budget_tokens-deprecation)
- [Effort parameter](#effort-parameter)
- [Controlling overthinking](#controlling-overthinking)
- [Prompting thinking behavior](#prompting-thinking-behavior)
- [Manual chain-of-thought](#manual-chain-of-thought)

---

## Adaptive thinking

Current models use adaptive thinking (`thinking: {type: "adaptive"}`), where Claude dynamically decides when and how much to think, calibrating on two factors:

- **Effort parameter** -- higher effort elicits more thinking
- **Query complexity** -- harder queries trigger deeper reasoning

On easier queries that don't require thinking, the model responds directly. In internal evaluations, adaptive thinking reliably drives better performance than manual extended thinking, so prefer it for workloads that need agentic behavior: multi-step tool use, complex coding, and long-horizon agent loops.

```python
client.messages.create(
    model="claude-opus-4-8",
    max_tokens=64000,
    thinking={"type": "adaptive"},
    output_config={"effort": "high"},  # or max, xhigh, medium, low
    messages=[{"role": "user", "content": "..."}],
)
```

The triggering behavior is promptable. If Claude thinks more often than you'd like (common with large or complex system prompts):

```
Thinking adds latency and should only be used when it will meaningfully improve
answer quality -- typically for problems that require multistep reasoning. When in doubt,
respond directly.
```

Conversely, if you're running hard workloads at `medium` and seeing under-thinking, raise effort first; prompt for depth directly only if you need finer control.

## Per-model thinking defaults

What happens when you omit the `thinking` parameter differs by model:

| Model | Default when `thinking` omitted | Can thinking be disabled? |
|-------|--------------------------------|---------------------------|
| Opus 4.6, 4.7, 4.8; Sonnet 4.6 | Off | Yes (it's the default) |
| Opus 5 | On (adaptive) | Only at effort `high` or lower |
| Sonnet 5 | On (adaptive) | Yes, via `thinking: {type: "disabled"}` |
| Fable 5, Mythos 5 | Always on | No; adaptive is the only mode |

Two caveats when disabling thinking on the newest models:

- **Opus 5 with thinking disabled** can occasionally write tool calls as plain text (never executed, pollutes agentic history) or leak internal XML tags into visible output. Prefer thinking enabled at `low` effort over disabled at similar cost. See `prompting-opus-5.md` for the mitigation prompt.
- **Sonnet 5 with thinking disabled** is less likely to reach for tools or consider searching; add an explicit tool-use nudge if you rely on tool calls with thinking off.

On Sonnet 5, also note that `max_tokens` caps thinking plus response text, and its new tokenizer produces ~30% more tokens for the same text -- limits tuned for Sonnet 4.6 may truncate output.

## Extended thinking and budget_tokens deprecation

Manual extended thinking with `budget_tokens` is being retired. Where it stands:

- **Opus 4.6 and Sonnet 4.6** -- `budget_tokens` still functions but is deprecated. Prefer adaptive thinking, or use `max_tokens` as a hard ceiling.
- **Opus 4.7, Opus 4.8, Opus 5, Sonnet 5, Fable 5, Mythos 5** -- setting `budget_tokens` returns a **400 error**. There is no manual budget knob; control depth with `effort` and cap total cost with `max_tokens`.
- **Older models** (Sonnet 4.5 and earlier) -- continue using manual `budget_tokens`.

If you need a hard ceiling on thinking costs on a current model, lower the `effort` setting or set `max_tokens` rather than reaching for `budget_tokens`.

### Migration from budget_tokens to adaptive

Before (extended thinking, older models):
```python
client.messages.create(
    model="claude-sonnet-4-5-20250929",
    max_tokens=64000,
    thinking={"type": "enabled", "budget_tokens": 32000},
    messages=[{"role": "user", "content": "..."}],
)
```

After (adaptive thinking):
```python
client.messages.create(
    model="claude-opus-4-8",
    max_tokens=64000,
    thinking={"type": "adaptive"},
    output_config={"effort": "high"},
    messages=[{"role": "user", "content": "..."}],
)
```

If you are not using extended thinking, check the per-model defaults table above -- on Opus 5, Sonnet 5, Fable 5, and Mythos 5, omitting `thinking` now means thinking is on.

## Effort parameter

Controls thinking depth for adaptive thinking:

| Level | Use case |
|-------|----------|
| `max` | Hardest problems, maximum quality; can show diminishing returns and overthinking on Opus 4.8 |
| `xhigh` | Recommended for the hardest coding and agentic work (Opus 4.8's best setting for coding) |
| `high` | Default on Opus 5, Sonnet 5, Sonnet 4.6, and Fable 5; balances token usage and intelligence |
| `medium` | Cost-sensitive applications |
| `low` | High-volume or latency-sensitive workloads |

Model-specific notes:

- **Opus 5:** effort controls *thinking*, not visible response length -- prompt for conciseness separately. `low` and `medium` produce strong quality at a fraction of the cost; use them liberally where quality holds and re-run an effort sweep when migrating.
- **Opus 4.8:** effort matters more than on any prior Opus. Start at `xhigh` for coding/agentic, minimum `high` for intelligence-sensitive work. Set ~64k `max_tokens` at `xhigh`/`max`.
- **Sonnet 5:** `medium` is comparable to Sonnet 4.6 at `high`; `high` is comparable to Sonnet 4.6 at `max`. Benchmark by observed thinking length, not effort name.
- **Fable 5:** `high` default, `xhigh` for capability-sensitive workloads; `medium`/`low` for routine work still often exceed prior models at `xhigh`.

Current models respect effort strictly, especially at the low end: at `low`/`medium` they scope work to what was asked. If you observe shallow reasoning on complex problems, raise effort rather than prompting around it. If you must stay at `low` for latency: "This task involves multistep reasoning. Think carefully through the problem before responding."

## Controlling overthinking

Claude Opus 4.6 and later do significantly more upfront exploration than previous models, especially at higher effort settings. If this is undesirable:

- **Replace blanket defaults with targeted instructions.** Instead of "Default to using [tool]," use "Use [tool] when it would enhance your understanding of the problem."
- **Remove over-prompting.** Tools that undertriggered previously are likely to trigger appropriately now. "If in doubt, use [tool]" will cause overtriggering.
- **Use lower effort** as a fallback.
- **Add explicit commitment guidance:**

```
When deciding how to approach a problem, choose an approach and commit to it. Avoid
revisiting decisions unless you encounter new information that directly contradicts your
reasoning. If you're weighing two approaches, pick one and see it through.
```

For Fable 5 overplanning on ambiguous tasks: "When you have enough information to act, act. Do not re-derive facts already established in the conversation, or narrate options you will not pursue." See `prompting-fable-5.md`.

## Prompting thinking behavior

- **Prefer general instructions over prescriptive steps.** "Think thoroughly" often produces better reasoning than a hand-written step-by-step plan. Claude's reasoning frequently exceeds what a human would prescribe.
- **Multishot examples work with thinking.** Use `<thinking>` tags inside few-shot examples to show the reasoning pattern.
- **Ask Claude to self-check** -- with one big exception. "Before you finish, verify your answer against [test criteria]" catches errors reliably for coding and math on most models. **On Opus 5, don't:** it verifies its own work well without instruction, and verification instructions carried over from older prompts cause over-verification, adding tokens and latency. Remove them when migrating rather than rewriting them.
- **Never instruct Fable 5 to reproduce its reasoning in the response.** That can trigger the `reasoning_extraction` refusal category. Read structured `thinking` blocks instead. See `prompting-fable-5.md`.
- **Guide interleaved thinking:**

```
After receiving tool results, carefully reflect on their quality and determine optimal next
steps before proceeding. Use your thinking to plan and iterate based on this new information,
and then take the best next action.
```

## Manual chain-of-thought

When thinking is off (possible on Opus 4.6-4.8, Sonnet 4.6, Sonnet 5, and Opus 5 at effort `high` or lower), you can still encourage step-by-step reasoning:

```
Think through this problem step by step. Use <thinking> tags for your reasoning and
<answer> tags for your final output.
```

Caveats:

- **On Opus 5, prefer keeping thinking enabled at lower effort instead.** With thinking disabled, the model can occasionally emit internal XML tags into visible output, and this pattern makes it more likely. See `prompting-opus-5.md`.
- When extended thinking is disabled, Claude Opus 4.5 is particularly sensitive to the word "think" and its variants. Consider alternatives like "consider," "evaluate," or "reason through."
