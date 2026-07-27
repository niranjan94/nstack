# Output and Formatting

Detailed guidance on controlling Claude's output style, format, and structure.

## Table of contents

- [Communication style and verbosity](#communication-style-and-verbosity)
- [User-facing progress updates](#user-facing-progress-updates)
- [Written deliverable length](#written-deliverable-length)
- [Controlling response format](#controlling-response-format)
- [LaTeX output](#latex-output)
- [Document creation](#document-creation)
- [Migrating away from prefilled responses](#migrating-away-from-prefilled-responses)

---

## Communication style and verbosity

Claude's latest models have a more concise and natural communication style:

- **More direct and grounded** -- fact-based progress reports rather than self-celebratory updates
- **More conversational** -- slightly more fluent and colloquial, less machine-like
- **Length calibrated to task** -- shorter answers on simple lookups, longer on open-ended analysis; may skip detailed summaries for efficiency unless prompted

Claude may skip verbal summaries after tool calls, jumping directly to the next action. If you prefer more visibility:

```
After completing a task that involves tool use, provide a quick summary of the work you've done.
```

**Opus 5 is the exception on verbosity:** its default user-facing responses run longer than prior models', and raising or lowering effort does not reliably change visible response length (effort controls thinking, not speech). Prompt explicitly for conciseness:

```
Keep responses focused, brief, and concise. Keep disclaimers and caveats short, and spend
most of the response on the main answer. When asked to explain something, give a high-level
summary unless an in-depth explanation is specifically requested.
```

In a long system prompt, pair that with a short reminder near the end of the prompt (`<tone_preference>Keep outputs reasonably concise.</tone_preference>`).

For all models: positive examples showing the level of concision you want are more effective than negative instructions telling the model what not to do.

## User-facing progress updates

Opus 4.8 and Sonnet 5 provide regular, high-quality updates throughout long agentic traces without scaffolding. If you've added forced interim status messages ("After every 3 tool calls, summarize progress"), try removing them.

Opus 5 narrates readily and its per-message output in agentic sessions is often longer. To tune narration down, describe the cadence and shape you want:

```
Before your first tool call, say in one sentence what you're about to do. While working, give
a brief update only when you find something important or change direction. When you finish,
lead with the outcome: your first sentence should answer "what happened" or "what did you
find," with supporting detail after it for readers who want it.
```

To tune narration up or restyle it, describe what updates should look like and provide examples.

For Fable 5's readability in long agentic sessions (working shorthand leaking into final summaries), see the communication-style addendum in `prompting-fable-5.md`.

## Written deliverable length

Separate from conversational verbosity: files Opus 5 writes to disk (reports, Markdown documents, summaries) are often longer than on prior models. If your product includes Claude-authored documents:

```
Match the length of written documents to what the task needs: cover the substance, but do not
pad with filler sections, redundant summaries, or boilerplate.
```

## Controlling response format

Four effective techniques for steering output formatting:

### 1. Tell Claude what to do, not what to avoid

Instead of: "Do not use markdown in your response"
Try: "Your response should be composed of smoothly flowing prose paragraphs."

### 2. Use XML format indicators

"Write the prose sections of your response in `<smoothly_flowing_prose_paragraphs>` tags."

### 3. Match your prompt style to desired output

The formatting style in your prompt influences Claude's response style. Removing markdown from your prompt reduces markdown in the output.

### 4. Explicit formatting guidance

For detailed control over markdown usage:

```
<avoid_excessive_markdown_and_bullet_points>
When writing reports, documents, technical explanations, analyses, or any long-form content,
write in clear, flowing prose using complete paragraphs and sentences. Use standard paragraph
breaks for organization and reserve markdown primarily for `inline code`, code blocks, and
simple headings. Avoid using **bold** and *italics*.

DO NOT use ordered lists or unordered lists unless: a) you're presenting truly discrete items
where a list format is the best option, or b) the user explicitly requests a list or ranking.

Instead of listing items with bullets or numbers, incorporate them naturally into sentences.
This guidance applies especially to technical writing. NEVER output a series of overly short
bullet points. Your goal is readable, flowing text that guides the reader naturally through
ideas rather than fragmenting information into isolated points.
</avoid_excessive_markdown_and_bullet_points>
```

## LaTeX output

Claude's latest models default to LaTeX for mathematical expressions, equations, and technical explanations. For plain text output:

```
Format your response in plain text only. Do not use LaTeX, MathJax, or any markup notation
such as \( \), $, or \frac{}{}. Write all math expressions using standard text characters
(e.g., "/" for division, "*" for multiplication, and "^" for exponents).
```

## Document creation

Claude's latest models create presentations, animations, and visual documents with strong instruction following, usually producing usable output on the first try:

```
Create a professional presentation on [topic]. Include thoughtful design elements, visual
hierarchy, and engaging animations where appropriate.
```

## Migrating away from prefilled responses

Starting with the Claude 4.6 models and Claude Mythos Preview, prefilled responses (a partial assistant message on the last assistant turn) are no longer supported -- such requests return a 400 error. Earlier models still support prefills, and adding assistant messages elsewhere in the conversation is unaffected. Model intelligence and instruction following have advanced such that most prefill use cases no longer require it. Here's how to migrate common use cases:

### Controlling output formatting

Previously: prefilling `{"` to force JSON output.

Now: Use the [Structured Outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) feature, or simply ask Claude to output in your desired format -- newer models reliably match complex schemas when told to, especially with retries. For classification, use tools with an enum field or structured outputs.

### Eliminating preambles

Previously: prefilling `Here is the requested summary:\n`

Now: "Respond directly without preamble. Do not start with phrases like 'Here is...', 'Based on...', etc." Or direct output into XML tags / use structured outputs. If the occasional preamble slips through, strip it in post-processing.

### Avoiding bad refusals

Previously: prefilling to steer around unnecessary refusals.

Now: Claude is much better at appropriate refusals. Clear prompting in the user message should be sufficient.

### Continuations

Previously: prefilling with partial text to continue from.

Now: Move to the user message: "Your previous response was interrupted and ended with `[previous_response]`. Continue from where you left off." Or retry the request if there is no UX penalty.

### Context hydration and role consistency

Previously: prefilled assistant reminders for context.

Now: Inject reminders into the user turn. For agentic systems, hydrate via tools (exposed based on heuristics like turn count) or during context compaction.
