# Prompting Claude Opus 5

Behavioral differences and prompting patterns for Claude Opus 5: response verbosity, agentic narration, task scoping, subagent delegation, self-correction, and thinking-disabled artifacts.

**Previous-generation model.** This file reflects Anthropic's guide for this model and was spot-checked against the current guide by section heading on 2026-12-03. For current models and the API constraints shared by all Claude models, see `../anthropic.md`.

## Table of contents

- [Positioning and capability improvements](#positioning-and-capability-improvements)
- [Response length and verbosity](#response-length-and-verbosity)
- [User-facing progress updates](#user-facing-progress-updates)
- [Written deliverable length](#written-deliverable-length)
- [Task scope and over-verification](#task-scope-and-over-verification)
- [Controlling subagent spawning](#controlling-subagent-spawning)
- [Self-correction](#self-correction)
- [Running with thinking disabled](#running-with-thinking-disabled)
- [Reasoning in the response](#reasoning-in-the-response)

---

## Positioning and capability improvements

Opus 5 is built for complex agentic coding and enterprise work, with particular strengths in long-horizon agentic tasks. It performs well out of the box on existing Opus 4.8 prompts. API changes from Opus 4.8: thinking is on by default, and disabling thinking is capped at `high` effort.

Improvements most relevant to prompting:

- **Agentic coding:** strongest on difficult tasks (multi-file features, larger refactors, end-to-end feature work). Completes full tasks rather than leaving stubs, and performs best when given the complete task specification up front and left to run.
- **Code review and bug-finding:** high precision and recall; additional findings are mostly real issues. Accuracy holds at lower effort, supporting a fast pass at review time and a thorough pass later. If your review prompt says "only report high-severity issues" or "be conservative," the model follows it literally and reports less -- ask it to report everything and filter in a separate pass (see the review harness guidance in `../../tool-use.md`).
- **Efficiency at lower effort:** `low` and `medium` effort produce strong quality at a fraction of the tokens and latency. Start with the default (`high`), then use `low`/`medium` liberally as the primary cost/latency control wherever quality holds, stepping up to `xhigh` for demanding coding and agentic work. Re-run an effort sweep if you carried defaults over from a prior model.
- **Vision:** strong on charts, documents, diagrams, and UI replication. Re-validate prompt-side vision workarounds tuned for prior models; they may no longer be needed. Vision is strongest when the model can iteratively analyze, crop, and visually verify -- tool use is a more cost-effective lever than thinking alone.
- **Long-context:** 1M token context window as both default and maximum, with consistent instruction following, tool calling, and reasoning throughout.
- **Office and document tasks:** complex multi-sheet spreadsheets with non-trivial formulas, well-structured slide decks. Prompt with any specific styles or templates to follow.
- **Multi-agent coordination:** coordinates subagent teams well (effective writer-verifier patterns, few overwrite conflicts). For cost-sensitive workloads, cap delegation.

## Response length and verbosity

Opus 5's default user-facing responses run longer than prior Opus models'. **The effort parameter controls how much the model thinks, not how much it says** -- lowering effort reduces thinking volume without reliably shortening the visible response. To control response length, prompt for it explicitly:

```
Keep responses focused, brief, and concise. Keep disclaimers and caveats short, and spend
most of the response on the main answer. When asked to explain something, give a high-level
summary unless an in-depth explanation is specifically requested.
```

In a long system prompt, pair this with a short reminder near the end of the prompt:

```
<tone_preference>
Keep outputs reasonably concise.
</tone_preference>
```

## User-facing progress updates

Opus 5 narrates readily during agentic work: it announces what it's about to do, and its per-message output in agentic sessions is often longer than prior models'. To tune narration down, describe the cadence and shape you want:

```
Before your first tool call, say in one sentence what you're about to do. While working, give
a brief update only when you find something important or change direction. When you finish,
lead with the outcome: your first sentence should answer "what happened" or "what did you
find," with supporting detail after it for readers who want it.
```

To tune narration up or change its style, the same lever applies in the other direction: describe what updates should look like and provide examples. Positive examples of the style you want beat instructions about what not to do.

## Written deliverable length

Separate from conversational verbosity, files Opus 5 writes to disk (reports, Markdown documents, summaries) are often longer than on prior models. If your product includes Claude-authored documents, add explicit length calibration:

```
Match the length of written documents to what the task needs: cover the substance, but do not
pad with filler sections, redundant summaries, or boilerplate.
```

## Task scope and over-verification

**Opus 5 verifies its own work without being told.** If your prompt contains explicit verification instructions ("include a final verification step for any non-trivial task," "use a subagent to verify"), remove them: they cause over-verification, and removing them reduces wasted tokens with no loss in quality. The same applies to legacy harness scaffolding that adds separate verification steps.

Opus 5 can also expand the scope of a task, adding steps that weren't requested or applying its own judgment about what the task should be. For narrow tasks, constrain scope explicitly:

```
Deliver what was asked, at the scope intended. Make routine judgment calls yourself, and
check in only when different readings of the request would lead to materially different work.
If the request seems mistaken or a better approach exists, say so in a sentence and continue
with the task as asked rather than quietly narrowing, widening, or transforming it. Finish
the whole task, and stop short of actions that are clearly beyond what was asked.
```

## Controlling subagent spawning

Opus 5 delegates to subagents more readily than prior models. Delegation pays off on genuinely independent, sizeable tracks of work, but multiplies cost and time on small tasks. Give explicit guidance on which scenarios warrant delegation, or set deterministic caps on agent launches:

```
Delegate to a subagent only for large tasks that are genuinely independent and
parallelizable, such as a wide multi-file investigation. Do not delegate work you can finish
yourself in a handful of tool calls, and do not use subagents to verify or double-check your
own work. If one subagent can complete the task, use one rather than several, and keep spawn
counts low.
```

## Self-correction

Opus 5 catches and fixes its own mistakes well without prompting. Avoid instructing re-checks it already performs ("double-check your answer," "re-verify before responding"); like verification instructions, these compound with the model's own behavior and add cost without improving results.

The model also narrates corrections to its earlier statements more than prior models, which can be undesirable in user-facing products. To limit correction narration to corrections that matter:

```
Only correct an earlier statement when the error would change the user's code, conclusions,
or decisions. State corrections plainly and briefly, then continue the task. For slips that
change nothing for the user, make the fix and move on without noting it.
```

## Running with thinking disabled

Opus 5 runs with thinking on by default; thinking can be disabled only at effort `high` or lower. With thinking disabled, two artifacts can occasionally appear in visible output. **The primary mitigation for both is to keep thinking enabled and control cost with lower effort instead** -- for most tasks, thinking enabled at `low` effort beats thinking disabled at similar cost.

- **Tool calls as text.** The model occasionally writes a tool call into its user-facing text instead of emitting a structured `tool_use` block. The turn completes normally and the call never runs; in agentic loops the leaked text stays in history and affects later turns. Most common on tool-heavy workloads like search.
- **Internal XML tags in output.** The model can emit `<thinking>` or other internal XML tags into its visible response. If your system prompt contains a rule instructing the model not to think or not to reason, remove it; that kind of instruction increases tag leakage.

For integrations that must keep thinking disabled, a single combined instruction mitigates both:

```
When you use a tool, you may say a brief sentence first. If no tool can express what the user
asked for, say so instead of guessing. Do not include internal or system XML tags in your
response.
```

Instructions that call out thinking tags by name are less effective than this general form; avoid naming them specifically.

## Reasoning in the response

Prompts, skills, and tool descriptions that ask Opus 5 to write out its thinking or reasoning, verbatim or in a fixed format, might be declined with the `reasoning_extraction` refusal category. Remove such instructions, including reasoning fields in schemas and tool inputs, and read reasoning through the API's thinking display settings instead. See `../anthropic.md`.
