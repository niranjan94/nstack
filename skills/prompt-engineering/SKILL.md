---
name: prompt-engineering
description: >
  Comprehensive guide to prompt engineering for Claude's latest models (Fable 5 / Mythos 5, Opus 5,
  Opus 4.8, Sonnet 5, Haiku 4.5). Use this skill whenever the user asks about writing, improving, or
  debugging prompts for the Claude API, building system prompts, optimizing tool use, configuring
  thinking/effort, structuring agentic systems, or migrating prompts between any Claude model versions.
  Also trigger when the user mentions "prompt engineering", "system prompt", "few-shot examples", "prompt
  optimization", "Claude API prompting", "prompt best practices", "adaptive thinking", "effort", "xhigh
  effort", "structured outputs", "over-verification", "subagent spawning", "code review recall", or asks
  how to get better results from Claude -- even if they don't use those exact terms.
---

# Prompt Engineering for Claude

This skill covers prompt engineering techniques for Claude's latest models: the Claude Fable 5 / Mythos 5 family, Claude Opus 5, Claude Opus 4.8, Claude Sonnet 5, and Claude Haiku 4.5. Use it to help users write, improve, debug, or migrate prompts for the Claude API.

The general principles below apply across all current models. Four models have behavior distinct enough to warrant dedicated per-model guidance, bundled as reference files in this skill (see below). Anthropic's docs follow the same structure: model-specific guidance first, general techniques second, migration last.

## How to use this skill

The core principles below cover the most common prompting patterns. For deeper dives, read the relevant reference file:

**Per-model guidance** (read when the user targets a specific model):

- `references/prompting-fable-5.md` -- Fable 5 / Mythos 5: effort levels, long runs, grounded progress claims, memory systems, parallel subagents, send-to-user tool, `reasoning_extraction` refusals
- `references/prompting-opus-5.md` -- Opus 5: response verbosity, over-verification, task scoping, subagent damping, self-correction, thinking-disabled artifacts
- `references/prompting-opus-4-8.md` -- Opus 4.8: effort calibration, tool-use triggering, literal instruction following, design house style, code review harnesses
- `references/prompting-sonnet-5.md` -- Sonnet 5: adaptive-thinking-on default, effort mapping from Sonnet 4.6, new tokenizer, sampling parameter removal

**Topic guidance** (read based on the user's question):

- `references/output-formatting.md` -- Communication style, verbosity control, progress updates, markdown control, LaTeX, prefill migration
- `references/tool-use.md` -- Explicit action prompts, parallel tool calling, tool-use triggering by model, code review harnesses
- `references/thinking-reasoning.md` -- Adaptive thinking, per-model thinking defaults, effort parameter, overthinking control
- `references/agentic-systems.md` -- Long-horizon reasoning, state tracking, subagent orchestration, safety, research patterns
- `references/migration-guide.md` -- Migrating between Claude model generations, `budget_tokens` status, tokenizer and sampling changes

Read these on demand. Do not load all of them upfront.

---

## Core principles

### 1. Be clear and direct

Claude responds best to explicit instructions. Think of it as a brilliant new employee who lacks context on your norms. The more precisely you explain what you want, the better the result.

**Golden rule:** If a colleague with minimal context would be confused by your prompt, Claude will be too.

- Be specific about desired output format and constraints
- Use numbered lists or bullet points when order or completeness matters
- If you want "above and beyond" behavior, explicitly request it

**Example -- creating an analytics dashboard:**

Less effective:
```
Create an analytics dashboard
```

More effective:
```
Create an analytics dashboard. Include as many relevant features and interactions as possible. Go beyond the basics to create a fully-featured implementation.
```

### 2. Add context and motivation

Explaining *why* behind your instructions helps Claude generalize and deliver more targeted responses.

Less effective:
```
NEVER use ellipses
```

More effective:
```
Your response will be read aloud by a text-to-speech engine, so never use ellipses since the text-to-speech engine will not know how to pronounce them.
```

Claude is smart enough to generalize from the explanation -- it will likely avoid other TTS-unfriendly punctuation too. This matters even more on Fable 5, which performs measurably better when it understands the intent behind a request: "I'm working on [the larger task] for [who it's for]. They need [what the output enables]. With that in mind: [request]."

### 3. Use examples (few-shot prompting)

Examples are one of the most reliable ways to steer output format, tone, and structure. 3-5 well-crafted examples dramatically improve accuracy and consistency.

Make examples:
- **Relevant** -- mirror the actual use case
- **Diverse** -- cover edge cases; vary enough to avoid unintended pattern-matching
- **Structured** -- wrap in `<example>` tags (multiple in `<examples>`) so Claude distinguishes them from instructions

For style and verbosity steering, positive examples showing the communication you want tend to be more effective than instructions about what not to do.

### 4. Structure with XML tags

XML tags help Claude parse complex prompts unambiguously. Wrap each content type in its own tag (e.g., `<instructions>`, `<context>`, `<input>`) to reduce misinterpretation.

- Use consistent, descriptive tag names
- Nest tags when content has natural hierarchy (e.g., `<documents>` containing `<document index="n">`)

### 5. Give Claude a role

A role in the system prompt focuses behavior and tone:

```python
client.messages.create(
    model="claude-opus-5",
    max_tokens=1024,
    system="You are a helpful coding assistant specializing in Python.",
    messages=[{"role": "user", "content": "How do I sort a list of dictionaries by key?"}],
)
```

### 6. Long context prompting (20k+ tokens)

When working with large documents:

- **Put longform data at the top** of your prompt, above queries and instructions. Queries at the end can improve response quality by up to 30%.
- **Wrap documents in XML** with metadata:
  ```xml
  <documents>
    <document index="1">
      <source>annual_report_2023.pdf</source>
      <document_content>{{ANNUAL_REPORT}}</document_content>
    </document>
  </documents>
  ```
- **Ground responses in quotes** -- ask Claude to quote relevant parts before answering. This cuts through noise in long documents.

### 7. Model self-knowledge

For apps that need Claude to identify itself or use specific model strings:

```
The assistant is Claude, created by Anthropic. The current model is Claude Opus 5.
```

For LLM-powered apps needing model strings:

```
When an LLM is needed, please default to Claude Opus 5 unless the user requests
otherwise. The exact model string for Claude Opus 5 is claude-opus-5.
```

Available model IDs: `claude-fable-5`, `claude-opus-5`, `claude-opus-4-8`, `claude-sonnet-5`, `claude-haiku-4-5-20251001`.

---

## Quick-reference prompt patterns

These are copy-pasteable prompt snippets for common needs. For the full context and alternatives, see the relevant reference file.

### Encourage proactive action (tool use)

```xml
<default_to_action>
By default, implement changes rather than only suggesting them. If the user's intent is unclear,
infer the most useful likely action and proceed, using tools to discover any missing details
instead of guessing.
</default_to_action>
```

See `references/tool-use.md` for the conservative alternative.

### Maximize parallel tool calling

```xml
<use_parallel_tool_calls>
If you intend to call multiple tools and there are no dependencies between the tool calls,
make all of the independent tool calls in parallel. Prioritize calling tools simultaneously
whenever the actions can be done in parallel rather than sequentially. Never use placeholders
or guess missing parameters in tool calls.
</use_parallel_tool_calls>
```

### Minimize overengineering

```xml
Avoid over-engineering. Only make changes that are directly requested or clearly necessary.
Keep solutions simple and focused:
- Don't add features, refactor code, or make "improvements" beyond what was asked.
- Don't add docstrings, comments, or type annotations to code you didn't change.
- Don't add error handling for scenarios that can't happen.
- Don't create helpers or abstractions for one-time operations.
```

### Constrain task scope (Opus 5, Fable 5)

```
Deliver what was asked, at the scope intended. Make routine judgment calls yourself, and check
in only when different readings of the request would lead to materially different work. If the
request seems mistaken or a better approach exists, say so in a sentence and continue with the
task as asked rather than quietly narrowing, widening, or transforming it.
```

### Ground progress claims in long runs (Fable 5)

```
Before reporting progress, audit each claim against a tool result from this session. Only
report work you can point to evidence for; if something is not yet verified, say so
explicitly. Report outcomes faithfully: if tests fail, say so with the output; if a step was
skipped, say that; when something is done and verified, state it plainly without hedging.
```

In Anthropic's testing this nearly eliminated fabricated status reports, even on tasks designed to elicit them.

### Minimize hallucinations in agentic coding

```xml
<investigate_before_answering>
Never speculate about code you have not opened. If the user references a specific file,
you MUST read the file before answering. Investigate and read relevant files BEFORE
answering questions about the codebase. Never make claims about code before investigating.
</investigate_before_answering>
```

### Prevent hard-coding and test-fixation

```
Write a high-quality, general-purpose solution using standard tools. Do not hard-code values
or create solutions that only work for specific test inputs. Implement the actual logic that
solves the problem generally. If the task is unreasonable or tests are incorrect, inform me
rather than working around them.
```

### Guide thinking behavior

```
After receiving tool results, carefully reflect on their quality and determine optimal next
steps before proceeding. Use your thinking to plan and iterate based on this new information.
```

To reduce excessive thinking:
```
Thinking adds latency and should only be used when it will meaningfully improve
answer quality -- typically for problems that require multistep reasoning. When in doubt,
respond directly.
```

See `references/thinking-reasoning.md` for adaptive thinking configuration and effort parameter guidance.

### Autonomy and safety balance

```
Consider the reversibility and potential impact of your actions. Take local, reversible
actions freely, but for actions that are hard to reverse, affect shared systems, or could
be destructive, ask the user before proceeding.
```

See `references/agentic-systems.md` for the full version with examples.

### Context window management (agentic systems)

```
Your context window will be automatically compacted as it approaches its limit, allowing
you to continue working indefinitely. Do not stop tasks early due to token budget concerns.
Save progress and state before the context window refreshes. Be as persistent and autonomous
as possible.
```

### Frontend design quality

```xml
<frontend_aesthetics>
NEVER use generic AI-generated aesthetics like overused font families (Inter, Roboto, Arial,
system fonts), cliched color schemes (particularly purple gradients on white or dark
backgrounds), predictable layouts and component patterns, and cookie-cutter design that lacks
context-specific character. Use unique fonts, cohesive colors and themes, and animations for
effects and micro-interactions.
</frontend_aesthetics>
```

Current models need less of this than earlier ones; for open-ended briefs, having the model propose 3-4 distinct visual directions before building reliably breaks its default house style. See the per-model files for design defaults.

---

## Key behavioral notes for current models

These behavioral traits of the current generation affect prompt design:

1. **Length calibrated to task, not fixed** -- most current models give shorter answers on simple lookups and longer ones on open-ended analysis, and may skip verbal summaries after tool calls. **Opus 5 is the exception:** its user-facing responses run longer than prior models', and effort does not reliably shorten visible output. Prompt explicitly for conciseness. See `references/prompting-opus-5.md`.
2. **Prefilled responses no longer supported** -- starting with the Claude 4.6 models and Claude Mythos Preview, prefilling the last assistant turn returns a 400 error. Use structured outputs, XML tags, or direct instructions instead. See `references/output-formatting.md`.
3. **Thinking defaults vary by model** -- Opus 4.6 through 4.8 and Sonnet 4.6: thinking off unless set. Opus 5 and Sonnet 5: adaptive thinking on by default (Opus 5 can disable it only at effort `high` or lower). Fable 5 / Mythos 5: always on, adaptive only. `budget_tokens` returns a 400 error on Opus 4.7+, Opus 5, Sonnet 5, Fable 5, and Mythos 5. See `references/thinking-reasoning.md`.
4. **Literal instruction following** -- "can you suggest changes" yields suggestions, not edits. Review prompts saying "only report high-severity issues" reduce measured recall because the model actually obeys them; ask for full coverage and filter downstream. Prompts that previously fought undertriggering may now cause overtriggering, so dial back "MUST use this tool" language.
5. **Verification is built in on the newest models** -- Opus 5 verifies and self-corrects without being told. Remove "double-check your answer" and "add a final verification step" instructions when migrating to it; they compound with built-in behavior and waste tokens.
6. **Subagent instincts differ by model** -- Opus 4.6, Opus 5, and Fable 5 delegate readily (Opus 5 may need damping; Fable 5 handles parallel subagents dependably and benefits from async orchestration); Opus 4.8 spawns fewer by default and needs encouragement. See `references/agentic-systems.md`.
7. **Overengineering tendency** -- may add abstractions, extra files, or flexibility that wasn't requested, especially at higher effort. Use the minimize-overengineering pattern above.
8. **Old scaffolding can hurt** -- skills and prompts written for prior models are often too prescriptive for Fable 5 and can degrade output quality. Forced interim status messages ("summarize after every 3 tool calls") are unnecessary on Opus 4.8 and Sonnet 5. Re-evaluate carried-over instructions rather than porting them wholesale.

---

## Applying this skill

When helping a user with prompts:

1. **Understand their goal** -- what model, what task, what integration (API, Claude Code, chat)?
2. **Diagnose the issue** -- is the output too verbose? Wrong format? Not using tools? Hallucinating? Over-verifying? Refusing?
3. **Apply the relevant principle** -- start with core principles, then check the per-model file for their target model, then topic references for the specific domain.
4. **Show, don't just tell** -- provide a concrete rewritten prompt, not just abstract advice. Explain what changed and why.
5. **Consider the model** -- techniques differ between Fable 5, Opus 5, Opus 4.8, Sonnet 5, and Haiku 4.5. Effort recommendations, thinking defaults, and subagent behavior all vary. Check the per-model reference files and `references/migration-guide.md`.
