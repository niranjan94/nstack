# Prompting Claude Opus 4.8

Behavioral differences and prompting patterns for Claude Opus 4.8: verbosity, effort calibration, tool use, subagents, and frontend defaults.

**Previous-generation model.** This file reflects Anthropic's guide for this model and was spot-checked against the current guide by section heading on 2026-12-03. For current models and the API constraints shared by all Claude models, see `../anthropic.md`.

## Table of contents

- [Positioning](#positioning)
- [Response length and verbosity](#response-length-and-verbosity)
- [Calibrating effort and thinking depth](#calibrating-effort-and-thinking-depth)
- [Tool use triggering](#tool-use-triggering)
- [User-facing progress updates](#user-facing-progress-updates)
- [More literal instruction following](#more-literal-instruction-following)
- [Tone and writing style](#tone-and-writing-style)
- [Controlling subagent spawning](#controlling-subagent-spawning)
- [Design and frontend defaults](#design-and-frontend-defaults)
- [Interactive coding products](#interactive-coding-products)
- [Code review harnesses](#code-review-harnesses)
- [Computer use](#computer-use)

---

## Positioning

Opus 4.8 has particular strengths in long-horizon agentic work, knowledge work, vision, and memory tasks. It performs well out of the box on existing Opus 4.7 prompts. API changes since Opus 4.7 include sampling parameters, the effort default, a 1M context window default, mid-conversation system messages, and refusal stop details.

## Response length and verbosity

Opus 4.8 calibrates response length to how complex it judges the task to be, rather than defaulting to a fixed verbosity: shorter answers on simple lookups, much longer ones on open-ended analysis. To decrease verbosity:

```
Provide concise, focused responses. Skip non-essential context, and keep examples minimal.
```

For specific kinds of verbosity (over-explaining, etc.), positive examples showing the appropriate level of concision are more effective than negative instructions.

## Calibrating effort and thinking depth

Start with `xhigh` for coding and agentic use cases, and a minimum of `high` for intelligence-sensitive use cases:

| Level | Use case |
|-------|----------|
| `max` | Can deliver gains on intelligence-demanding tasks, but diminishing returns and occasional overthinking. Test it. |
| `xhigh` | Best setting for most coding and agentic use cases |
| `high` | Balances token usage and intelligence; minimum for intelligence-sensitive work |
| `medium` | Cost-sensitive use cases trading off some intelligence |
| `low` | Short, scoped tasks and latency-sensitive workloads that are not intelligence-sensitive |

Opus 4.8 respects effort levels strictly, especially at the low end. At `low` and `medium` it scopes work to what was asked rather than going above and beyond -- good for latency and cost, but on moderately complex tasks at `low` there is some risk of under-thinking. If you observe shallow reasoning, raise effort rather than prompting around it. If you must stay at `low` for latency:

```
This task involves multistep reasoning. Think carefully through the problem before responding.
```

Effort is likely more important for this model than for any prior Opus; experiment actively when upgrading.

On Opus 4.8, thinking is off unless you set `thinking: {type: "adaptive"}`. Adaptive thinking triggering is steerable; if the model thinks more often than you'd like (common with large system prompts):

```
Thinking adds latency and should only be used when it will meaningfully improve answer
quality -- typically for problems that require multistep reasoning. When in doubt, respond
directly.
```

At `max` or `xhigh` effort, set a large max output token budget so the model has room to think and act across subagents and tool calls. Start at 64k tokens and tune.

## Tool use triggering

Opus 4.8 tends to favor reasoning over tool calls, which produces better results in most cases. Raising effort is a useful lever to increase tool usage: `high` or `xhigh` show substantially more tool use in agentic search and coding. For more tool use, explicitly instruct when and how to use tools -- e.g., if it isn't using web search, describe why and how it should.

## User-facing progress updates

Opus 4.8 provides regular, higher-quality updates throughout long agentic traces on its own. If you've added scaffolding to force interim status messages ("After every 3 tool calls, summarize progress"), try removing it. If update length or content isn't calibrated to your use case, describe what updates should look like and provide examples.

## More literal instruction following

Opus 4.8 interprets prompts literally and explicitly, particularly at lower effort. It does not silently generalize an instruction from one item to another, and does not infer requests you didn't make. The upside is precision and less thrash -- it generally performs better for API use cases with carefully tuned prompts, structured extraction, and pipelines needing predictable behavior. If you need an instruction applied broadly, state the scope explicitly ("Apply this formatting to every section, not just the first one").

## Tone and writing style

Opus 4.8 tends toward a direct, opinionated style with minimal validation-forward phrasing and sparing emoji use. If your product relies on a specific voice, re-evaluate style prompts against the new baseline. For a warmer voice:

```
Use a warm, collaborative tone. Acknowledge the user's framing before answering.
```

## Controlling subagent spawning

Opus 4.8 tends to spawn fewer subagents by default (the opposite of Opus 4.6, Opus 5, and Fable 5). The behavior is steerable; give explicit guidance around when subagents are desirable:

```
Do not spawn a subagent for work you can complete directly in a single response (e.g.
refactoring a function you can already see).

Spawn multiple subagents in the same turn when fanning out across items or reading multiple
files.
```

## Design and frontend defaults

Opus 4.8 has strong design instincts with a consistent default house style: warm cream/off-white backgrounds (~`#F4F1EA`), serif display type (Georgia, Fraunces, Playfair), italic word-accents, and a terracotta/amber accent. This reads well for editorial, hospitality, and portfolio briefs but feels off for dashboards, dev tools, fintech, healthcare, or enterprise apps. It appears in slide decks and web UIs.

This default is persistent. Generic instructions ("don't use cream," "make it clean and minimal") shift the model to a different fixed palette rather than producing variety. Two approaches work reliably:

1. **Specify a concrete alternative.** The model follows explicit specs precisely -- palette hexes, typography, corner radii, layout structure, motion.
2. **Have the model propose options before building.** Breaks the default and gives users control. If you previously relied on `temperature` for design variety, use this instead:

```
Before building, propose 4 distinct visual directions tailored to this brief (each as: bg hex
/ accent hex / typeface -- one-line rationale). Ask the user to pick one, then implement only
that direction.
```

Opus 4.8 needs less anti-"AI slop" prompting than previous models. This short snippet suffices alongside the variety approaches above:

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

Opus 4.8 tends to use more tokens in interactive, multi-turn settings than in autonomous single-turn runs, primarily because it reasons more after user turns. This improves long-horizon coherence and instruction following but costs tokens. To maximize both performance and token efficiency: use `xhigh` or `high` effort, add autonomous features like an auto mode, and reduce required human interactions -- which means specifying task, intent, and constraints upfront in the first turn. Ambiguous prompts conveyed progressively over many turns reduce token efficiency and sometimes performance.

## Code review harnesses

Opus 4.8 finds bugs meaningfully better than prior models (higher recall and precision). But if your review harness was tuned for an earlier model, you may initially see *lower* recall. This is a harness effect: when a prompt says "only report high-severity issues," "be conservative," or "don't nitpick," Opus 4.8 follows it faithfully -- same depth of investigation, fewer findings converted into reports, especially lower-severity ones. Precision rises while measured recall falls.

Recommended language:

```
Report every issue you find, including ones you are uncertain about or consider low-severity.
Do not filter for importance or confidence at this stage - a separate verification step will
do that. Your goal here is coverage: it is better to surface a finding that later gets
filtered out than to silently drop a real bug. For each finding, include your confidence
level and an estimated severity so a downstream filter can rank them.
```

This works even without an actual second step, but moving confidence filtering out of the finding step helps. If you want single-pass self-filtering, be concrete about the bar rather than qualitative: "report any bugs that could cause incorrect behavior, a test failure, or a misleading result; only omit nits like pure style or naming preferences." Validate recall/F1 gains against a subset of your evals.

## Computer use

Computer use works across resolutions up to 2576px / 3.75MP. Sending images at 1080p balances performance and cost; 720p or 1366x768 are lower-cost options with strong performance for cost-sensitive workloads. Experimenting with effort settings also helps tune behavior.
