# Migration Guide

Guidance for migrating prompts between Claude generations, up through Opus 4.8, Sonnet 5, and the Fable 5 / Mythos 5 family.

## Table of contents

- [Model-specific guidance pages](#model-specific-guidance-pages)
- [General migration to the current generation](#general-migration-to-the-current-generation)
- [budget_tokens across models](#budget_tokens-across-models)
- [Sonnet migrations (4.5 -> 4.6 -> 5)](#sonnet-migrations-45---46---5)
- [Vision capabilities](#vision-capabilities)
- [Frontend design](#frontend-design)

---

## Model-specific guidance pages

A few models behave distinctly enough that Anthropic maintains dedicated prompting pages. When a user needs tuning beyond the general principles here, point them to the page for their target model:

- **Claude Fable 5 / Mythos 5** -- effort levels, instruction following, long-run progress claims, memory systems, and the `reasoning_extraction` refusal category.
- **Claude Sonnet 5** -- response length, effort/thinking-depth calibration, tool-use triggering, literal instruction following, design and frontend defaults.
- **Claude Opus 4.8** -- response length, effort/thinking-depth calibration, tool-use triggering, literal instruction following, subagent control, design and frontend defaults.

## General migration to the current generation

Key changes when migrating from earlier generations:

1. **Be specific about desired behavior** -- describe exactly what you'd like in the output.

2. **Frame instructions with modifiers** -- instead of "Create an analytics dashboard", use "Create an analytics dashboard. Include as many relevant features and interactions as possible. Go beyond the basics to create a fully-featured implementation."

3. **Request features explicitly** -- animations and interactive elements should be explicitly requested.

4. **Update thinking configuration** -- current models use adaptive thinking (`thinking: {type: "adaptive"}`) with the `effort` parameter instead of manual `budget_tokens`. See the boundary table below.

5. **Migrate away from prefilled responses** -- no longer supported starting with the Claude 4.6 models and Mythos Preview (returns a 400 error). See `output-formatting.md` for alternatives.

6. **Tune anti-laziness prompting** -- previous prompts encouraging thoroughness or aggressive tool use may cause overtriggering. Dial back forceful language ("CRITICAL: You MUST..." -> "Use this tool when...").

## budget_tokens across models

`budget_tokens` is being retired. Migrate any prompt that sets it toward adaptive thinking plus `effort`:

| Models | `budget_tokens` status |
|--------|------------------------|
| Sonnet 4.5 and earlier | Supported (manual extended thinking) |
| Opus 4.6, Sonnet 4.6 | Functional but deprecated; prefer adaptive thinking |
| Opus 4.7, Opus 4.8, Fable 5, Mythos 5 | Returns a 400 error; use `effort` for depth and `max_tokens` for a hard ceiling |

## Sonnet migrations (4.5 -> 4.6 -> 5)

Claude Sonnet 5 has its own dedicated prompting page (see above) covering response length, effort calibration, and tool-use triggering; consult it when moving from Sonnet 4.6 to Sonnet 5. The Sonnet 4.5 to 4.6 guidance below remains valid for that hop.

Sonnet 4.6 defaults to effort level `high` (Sonnet 4.5 had no effort parameter). You may experience higher latency with the default.

### Recommended effort settings

| Setting | Use case |
|---------|----------|
| `medium` | Most applications |
| `low` | High-volume or latency-sensitive workloads |

Set a large max output token budget (64k recommended) at medium or high effort to give room for thinking.

**When to use Opus instead:** For the hardest, longest-horizon problems (large-scale migrations, deep research, extended autonomous work), reach for the current Opus (4.8).

### If not using extended thinking

Continue without it. Explicitly set effort to the appropriate level. At `low` effort with thinking disabled, expect similar or better performance relative to Sonnet 4.5 with no extended thinking.

```python
client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=8192,
    thinking={"type": "disabled"},
    output_config={"effort": "low"},
    messages=[{"role": "user", "content": "..."}],
)
```

### If using extended thinking

Extended thinking continues to be supported with no changes needed. Keep thinking budget around 16k tokens -- most tasks don't use that much, but it provides headroom.

**For coding use cases** (agentic coding, tool-heavy workflows):

Start with `medium` effort. Reduce to `low` if latency is too high. Increase to `high` or switch to Opus 4.8 for higher intelligence.

```python
client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=16384,
    thinking={"type": "enabled", "budget_tokens": 16384},
    output_config={"effort": "medium"},
    messages=[{"role": "user", "content": "..."}],
)
```

**For chat and non-coding use cases:**

Start with `low` effort. Increase to `medium` if more depth is needed.

```python
client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=8192,
    thinking={"type": "enabled", "budget_tokens": 16384},
    output_config={"effort": "low"},
    messages=[{"role": "user", "content": "..."}],
)
```

### When to try adaptive thinking

Consider adaptive thinking instead of `budget_tokens` for:

- **Autonomous multi-step agents** -- coding agents, data analysis pipelines, bug finding. Start at `high` effort, scale down to `medium` if needed.
- **Computer use agents** -- best-in-class accuracy on computer use evaluations.
- **Bimodal workloads** -- mix of easy and hard tasks where adaptive skips thinking on simple queries.

```python
client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=64000,
    thinking={"type": "adaptive"},
    output_config={"effort": "high"},
    messages=[{"role": "user", "content": "..."}],
)
```

## Vision capabilities

The current Opus models (4.5 through 4.8) have improved vision, especially with multiple images, and these gains carry over to computer use. They can analyze videos by breaking them into frames.

Effective technique: give Claude a crop tool or skill. Testing shows consistent uplift when Claude can "zoom" into relevant regions of an image.

## Frontend design

The current Opus models (4.5 through 4.8) excel at building complex web applications with strong frontend design. Without guidance, they may default to generic patterns ("AI slop" aesthetic).

```xml
<frontend_aesthetics>
Avoid generic "AI slop" aesthetics. Make creative, distinctive frontends that surprise
and delight.

Focus on:
- Typography: Choose beautiful, unique fonts. Avoid Arial, Inter, Roboto, system fonts.
- Color & Theme: Commit to a cohesive aesthetic. CSS variables for consistency. Dominant
  colors with sharp accents. Draw from IDE themes and cultural aesthetics.
- Motion: CSS animations, micro-interactions. Staggered reveals on page load.
- Backgrounds: Atmosphere and depth. Layer gradients, geometric patterns, contextual effects.

Avoid: overused font families, purple gradients on white, predictable layouts, cookie-cutter
design. Vary between light/dark themes, different fonts, different aesthetics. Avoid
converging on common choices (Space Grotesk, etc.) across generations.
</frontend_aesthetics>
```
