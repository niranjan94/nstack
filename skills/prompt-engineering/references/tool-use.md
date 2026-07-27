# Tool Use

Guidance on prompting Claude to use tools effectively, including action bias, parallel execution, proactive vs conservative modes, per-model triggering, and code review harnesses.

## Table of contents

- [Explicit action instructions](#explicit-action-instructions)
- [Proactive vs conservative action](#proactive-vs-conservative-action)
- [Parallel tool calling](#parallel-tool-calling)
- [Tool-use triggering by model](#tool-use-triggering-by-model)
- [Overtriggering on current models](#overtriggering-on-current-models)
- [Code review harnesses](#code-review-harnesses)

---

## Explicit action instructions

Claude's latest models follow instructions precisely. If you say "can you suggest some changes," Claude may provide suggestions rather than making changes, even if acting is what you intended.

Be explicit about whether you want action or advice:

Less effective (Claude will only suggest):
```
Can you suggest some changes to improve this function?
```

More effective (Claude will act):
```
Change this function to improve its performance.
```

Or:
```
Make these edits to the authentication flow.
```

## Proactive vs conservative action

### Proactive (default to action)

```xml
<default_to_action>
By default, implement changes rather than only suggesting them. If the user's intent is
unclear, infer the most useful likely action and proceed, using tools to discover any
missing details instead of guessing. Try to infer the user's intent about whether a tool
call (e.g., file edit or read) is intended or not, and act accordingly.
</default_to_action>
```

### Conservative (default to advice)

```xml
<do_not_act_before_instructions>
Do not jump into implementation or change files unless clearly instructed to make changes.
When the user's intent is ambiguous, default to providing information, doing research, and
providing recommendations rather than taking action. Only proceed with edits, modifications,
or implementations when the user explicitly requests them.
</do_not_act_before_instructions>
```

## Parallel tool calling

Claude's latest models excel at parallel tool execution -- running multiple speculative searches, reading several files at once, executing bash commands simultaneously (which can even bottleneck system performance).

### Maximize parallelism

```xml
<use_parallel_tool_calls>
If you intend to call multiple tools and there are no dependencies between the tool calls,
make all of the independent tool calls in parallel. Prioritize calling tools simultaneously
whenever the actions can be done in parallel rather than sequentially. For example, when
reading 3 files, run 3 tool calls in parallel to read all 3 files into context at the same
time. Maximize use of parallel tool calls where possible to increase speed and efficiency.
However, if some tool calls depend on previous calls to inform dependent values like the
parameters, do NOT call these tools in parallel and instead call them sequentially. Never
use placeholders or guess missing parameters in tool calls.
</use_parallel_tool_calls>
```

### Reduce parallelism

```
Execute operations sequentially with brief pauses between each step to ensure stability.
```

## Tool-use triggering by model

Baseline triggering differs across the current lineup; know which direction you're steering from:

- **Opus 4.8** favors reasoning over tool calls, which produces better results in most cases. To get *more* tool use, raise effort (`high`/`xhigh` show substantially more tool usage in agentic search and coding) and explicitly describe when and how specific tools should be used.
- **Sonnet 5** is more agentic than Sonnet 4.6 by default: it reaches for tools and runs self-verification loops more readily. With thinking disabled it is less likely to reach for tools; add an explicit nudge if you rely on tool calls with thinking off. Effort is also a lever here.
- **Opus 5 and Fable 5** trigger tools and subagents readily; the common adjustment is damping, not encouragement. See `prompting-opus-5.md` and `prompting-fable-5.md`.

If the model isn't using a specific tool (e.g., web search), the fix is usually descriptive, not forceful: clearly explain in the tool description or system prompt why and when that tool helps.

## Overtriggering on current models

The current models are more responsive to system prompts than previous ones (this began with Opus 4.5). Prompts designed to reduce undertriggering on tools or skills may now cause overtriggering.

The fix: dial back aggressive language.

- Instead of: "CRITICAL: You MUST use this tool when..."
- Use: "Use this tool when..."

Normal, conversational prompting works better with these models than forceful directives.

## Code review harnesses

Opus 4.8, Opus 5, and Sonnet 5 all find bugs better than prior models, yet harnesses tuned for earlier models often measure *lower* recall after upgrading. This is a harness effect, not a capability regression: when a review prompt says "only report high-severity issues," "be conservative," or "don't nitpick," these models follow it faithfully -- same investigation depth, but fewer findings converted into reports, especially lower-severity ones. Precision rises while measured recall falls.

Recommended prompt language:

```
Report every issue you find, including ones you are uncertain about or consider low-severity.
Do not filter for importance or confidence at this stage - a separate verification step will
do that. Your goal here is coverage: it is better to surface a finding that later gets
filtered out than to silently drop a real bug. For each finding, include your confidence
level and an estimated severity so a downstream filter can rank them.
```

This works even without an actual second step, but moving confidence filtering out of the finding stage often helps. If your harness has a separate verification, deduplication, or ranking stage, tell the model explicitly that its job at the finding stage is coverage rather than filtering.

If you want single-pass self-filtering instead, be concrete about where the bar is rather than using qualitative terms like "important": "report any bugs that could cause incorrect behavior, a test failure, or a misleading result; only omit nits like pure style or naming preferences."

Iterate against a subset of your evals to validate recall or F1 gains. On Opus 5, review accuracy holds at lower effort settings, which supports a fast pass at review time and a more thorough pass later.
