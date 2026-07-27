# Thinking and Reasoning

Guidance on configuring and steering Claude's thinking capabilities, including adaptive thinking, extended thinking, effort parameter, and overthinking control.

## Table of contents

- [Adaptive thinking](#adaptive-thinking)
- [Extended thinking and budget_tokens deprecation](#extended-thinking-and-budget_tokens-deprecation)
- [Effort parameter](#effort-parameter)
- [Controlling overthinking](#controlling-overthinking)
- [Prompting thinking behavior](#prompting-thinking-behavior)
- [Manual chain-of-thought](#manual-chain-of-thought)

---

## Adaptive thinking

Claude Opus 4.6, Opus 4.7, Opus 4.8, and Sonnet 4.6 use adaptive thinking (`thinking: {type: "adaptive"}`), where Claude dynamically decides when and how much to think. On Claude Fable 5 and Mythos 5, thinking is always on and adaptive is the only mode. Claude calibrates its thinking based on two factors:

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

On Opus 4.6 through 4.8 and Sonnet 4.6, thinking is off when you omit the `thinking` parameter. On Fable 5 and Mythos 5, thinking is always on whether or not you set it.

The triggering behavior is promptable. If Claude thinks more often than you'd like:

```
Extended thinking adds latency and should only be used when it will meaningfully improve
answer quality -- typically for problems that require multi-step reasoning. When in doubt,
respond directly.
```

## Extended thinking and budget_tokens deprecation

Manual extended thinking with `budget_tokens` is being retired. Where it stands:

- **Opus 4.6 and Sonnet 4.6** -- `budget_tokens` still functions but is deprecated. Prefer adaptive thinking, or use `max_tokens` as a hard ceiling.
- **Opus 4.7, Opus 4.8, Fable 5, Mythos 5** -- setting `budget_tokens` returns a **400 error**. There is no manual budget knob; control depth with `effort` and cap total cost with `max_tokens`.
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

If you are not using extended thinking, no changes are required. On Opus 4.6 through 4.8 and Sonnet 4.6, thinking is off when the `thinking` parameter is omitted. On Fable 5 and Mythos 5, thinking is always on.

## Effort parameter

Controls thinking depth for adaptive thinking:

| Level | Use case |
|-------|----------|
| `max` | Hardest problems, maximum quality |
| `xhigh` | Very demanding tasks that need more reasoning than `high` |
| `high` | Complex tasks requiring deep reasoning (Sonnet 4.6 default) |
| `medium` | Most applications, good balance |
| `low` | High-volume or latency-sensitive workloads |

Available levels and per-model availability vary -- confirm against the effort documentation for the specific model. If a model is thinking more aggressively than you want, lowering `effort` is the first lever to reach for; `max_tokens` provides a hard ceiling on total output.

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

## Prompting thinking behavior

- **Prefer general instructions over prescriptive steps.** "Think thoroughly" often produces better reasoning than a hand-written step-by-step plan.
- **Multishot examples work with thinking.** Use `<thinking>` tags inside few-shot examples to show the reasoning pattern.
- **Ask Claude to self-check.** "Before you finish, verify your answer against [test criteria]." Catches errors reliably for coding and math.
- **Guide interleaved thinking:**

```
After receiving tool results, carefully reflect on their quality and determine optimal next
steps before proceeding. Use your thinking to plan and iterate based on this new information,
and then take the best next action.
```

## Manual chain-of-thought

When thinking is disabled, you can still encourage step-by-step reasoning:

```
Think through this problem step by step. Use <thinking> tags for your reasoning and
<answer> tags for your final output.
```

Note: When extended thinking is disabled, Claude Opus 4.5 is particularly sensitive to the word "think" and its variants. Consider using alternatives like "consider," "evaluate," or "reason through."
