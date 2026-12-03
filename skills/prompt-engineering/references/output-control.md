# Output Control

How to control what the model writes: length, format, tone, structure, and grounding. Provider-neutral. Parameter shapes are in `provider-matrix.md`.

## Table of contents

- [Defaults differ and change](#defaults-differ-and-change)
- [Verbosity and length](#verbosity-and-length)
- [Formatting](#formatting)
- [Tone and voice](#tone-and-voice)
- [Structured output](#structured-output)
- [Replacing prefill](#replacing-prefill)
- [Progress updates and final reports](#progress-updates-and-final-reports)
- [Grounding and citations](#grounding-and-citations)
- [Scales, counts, and other things models do badly](#scales-counts-and-other-things-models-do-badly)
- [Frontend and visual design](#frontend-and-visual-design)

---

## Defaults differ and change

Every model has a default length, formatting habit, and voice, and these flip between releases. Within one year: OpenAI's GPT-6 Astra leaned on lists and tables and asked many questions, while GPT-6.2 is concise by default; Claude Opus 5 ran long, while Fable 5.1 formats less than its predecessors and writes few progress updates; Gemini 3 answers tersely unless asked otherwise.

Two consequences:

- A style instruction written to correct one model can over-correct the next. "Be concise" on an already concise model makes answers too thin. A long anti-markdown block on a model that already formats lightly suppresses structure the content needs. Re-test style instructions on every model change.
- Do not rely on a default. State the format, length, and voice the product needs.

## Verbosity and length

- **Say what the answer must contain, not just that it should be short.** "Lead with the conclusion. Include the evidence needed to support it, any material caveat, and the next action. Omit secondary detail and repetition." A bare "be brief" gives the model nothing to prioritize and can strip needed content.
- **Use a verbosity parameter where one exists.** OpenAI's `text.verbosity` sets the default level of detail; use the prompt to specify required content and exceptions. On current Claude models, effort has little effect on visible length, so length is a prompt matter. Assume the same elsewhere unless the provider documents otherwise.
- **Show it.** One or two example answers at the right length steer more reliably than adjectives.
- **Calibrate written deliverables separately.** Files a model writes (reports, documents) have their own length tendency:

```
Match the length of written documents to what the task needs. Cover the substance, and do not pad with filler sections, redundant summaries, or boilerplate.
```

- **Keep conciseness and readability apart.** Pushing hard on brevity produces fragments, arrow chains, and invented abbreviations. Ask for selectivity about what to include, in complete sentences.
- **Do not expect exact counts.** Models follow rough targets ("two short paragraphs") better than exact ones ("exactly 150 words"), and very large length targets are not followed at all. Cohere documents word-range control as a strength of its Command A models; treat that as specific to them.

## Formatting

Four techniques, most reliable first:

1. **Say what to do, not what to avoid.** "Write in flowing prose paragraphs" works better than "do not use markdown".
2. **Match the prompt to the output.** A prompt written in heavy markdown gets markdown back. A prompt in plain paragraphs gets prose.
3. **Give a rule with a condition.** For example:

```
Default to clear paragraphs, each developing one idea. Use a list only when the items are parallel, sequential, or easier to compare side by side. In conversational or personal exchanges, keep to plain prose.
```

4. **Name the destination.** Tell the model where the output will be rendered: a chat UI with markdown, a plain-text SMS, a terminal, a speech engine. The model infers the rest.

Other notes:

- Some API models avoid markdown by default and some lean on it. If a renderer depends on it, ask for it; if it will be shown raw, say so.
- Formatting instructions can decay over very long conversations. Restating one in the newest turn is more robust than relying on an instruction far back in the history.
- For plain-text math, ask explicitly, since current models default to LaTeX:

```
Format your response in plain text only. Do not use LaTeX or markup such as \( \), $, or \frac{}{}. Write math with standard characters, for example "/" for division and "^" for exponents.
```

## Tone and voice

- Describe writing choices, not labels. "Friendly" and "empathetic" are ambiguous. "Acknowledge the user's situation in one sentence, then answer. Use contractions. Do not use exclamation marks." is not.
- Separate how the model sounds from how it collaborates (when it asks, assumes, or checks). They need different instructions.
- Current models default to a direct, low-flattery voice. A warm or talkative persona must be requested.
- To remove stock phrases, name them. Both OpenAI and xAI ship lists of phrases to avoid ("delve", "foster", "leverage", a "Bottom line:" closer, contrastive "X, not Y" framing). A short named list works better than "avoid sounding like an AI".
- To reduce overclaiming in agent summaries, ask for a professional register grounded in the work done, without superlatives.

## Structured output

**Use schema-constrained output where the provider offers it.** It removes the need for forceful formatting instructions and for describing the schema in the prompt. Keep the prompt for the task: what each field means, how to decide its value.

Practices that apply on every provider:

- **Write a good schema.** Clear key names, a description on every non-obvious field, enums for closed sets. The schema is part of the prompt.
- **Say what to return when the input does not fit.** A constrained model will always produce something that matches the schema, so irrelevant input yields invented values unless there is an explicit "not applicable" path, such as a nullable field or a status enum.
- **Validate client-side anyway.** Constrained decoding supports a subset of JSON Schema that differs per provider. Some keywords are silently ignored (length and uniqueness constraints on Gemini), tool arguments are not always guaranteed (Meta), and refusals and truncation can still occur.
- **Keep schemas simple.** Deep nesting, large enums, and many optional branches are rejected or degrade quality. Flatten, and move rules into field descriptions.
- **Generate only what is needed.** Output tokens are slower than input tokens. Ask for the changed fields, not a full copy of the record.
- **Check for truncation.** A response that stopped on the token limit is invalid even if it parses.

**Plain JSON mode is weaker and has a trap.** Where only a `json_object` mode is available (DeepSeek message output), or where it is used by choice, the prompt must still contain the word "JSON" and should show the expected shape. Mistral, DeepSeek, Cohere, and Alibaba all document this, with failure modes ranging from an API error to whitespace-only output to runaway generation.

**Without any JSON feature**, ask for the object inside a named tag or as the final thing in the response, and parse the last JSON value. Do not take everything from the first `{` to the last `}`.

**Reasoning tasks with JSON output** need care: see `reasoning-and-effort.md`.

For classification, either request a bare label (cheapest) or a small object with the label, which is more robust to parse.

## Replacing prefill

Prefilling the start of the assistant's turn is rejected on current Claude and Gemini models and was never part of OpenAI's chat APIs. It survives on a few providers (DeepSeek beta, Mistral `prefix`, Amazon Nova with reasoning off). Portable replacements:

| Prefill was used to | Use instead |
| --- | --- |
| Force JSON or another format | Schema-constrained output, or an explicit format instruction |
| Skip the preamble | "Respond directly, without preamble." Or structured output. Strip the occasional stray line in code |
| Continue an interrupted response | Put the partial text in a user message: "Your previous response was interrupted and ended with [text]. Continue from there." |
| Keep a persona or reminder in place | Put the reminder in the latest user turn, or in a mid-conversation system message where supported |
| Force a classification label | A tool or schema with an enum |
| Start the output pattern | Write the opening into the prompt text: "Begin your answer with: ..." |

## Progress updates and final reports

For agents and long tasks, three separate things need a stated shape.

**Updates while working.** Models differ sharply: some narrate constantly, others go silent for long stretches. Describe the cadence:

```
Before you start, say in one line what you are about to do. While working, give a brief update only when you find something important or change direction. Do not narrate routine tool calls.
```

Remove older scaffolding that forces fixed-interval updates ("summarize every three tool calls") unless the model is observed to go quiet. On some APIs, text between tool calls arrives in a separate channel or block type that a client must opt in to display, so a silent UI may be a rendering issue and not a prompting one. Check the provider file before adding prompt text.

**The final message.** After long work, models tend to write as if the reader had watched: shorthand, invented labels, references to steps the user never saw. Anthropic, OpenAI, and xAI all recommend the same correction:

```
Write your final message for a reader who has not seen your tool calls or your reasoning and may be switching in from other work. Put the outcome in the first sentence. Use complete sentences and plain words. Do not use abbreviations or labels you made up during the work. If you need something from the reader, state it as if new.
```

**Content the user must see verbatim mid-task.** For asynchronous agents, give the model a tool whose input is rendered directly to the user, and tell it when to use the tool. Defining the tool without an instruction is usually not enough.

## Grounding and citations

- **Give the model an out.** Tell it what to say when the sources do not contain the answer. Without this, a model asked a question will produce an answer.
- **Ask for quotes first.** For long documents, have the model extract the relevant passages, then answer from them.
- **Put citations inline, next to the claim.** A citation section at the end is a weaker check than a marker on each claim.
- **Restrict to the sources when that is the requirement,** and say so directly: "Answer only from the provided documents. Do not add facts that are not in them."
- **Prefer the provider's native grounding feature where one exists.** Cohere's `documents` parameter returns span-level citations as structured data; Mistral returns reference chunks when documents arrive as tool results; Anthropic, OpenAI, and Google have citation or search-grounding features. Hand-written citation instructions are less reliable than these.
- **Low retrieval results are not a "no".** Tell the model to try one or two meaningful fallbacks before concluding that something does not exist, and not to turn absence of evidence into a negative fact.

## Scales, counts, and other things models do badly

Mistral's guide states several points crisply that hold for any model:

- **Do not make the model count.** Compute lengths and counts in code and pass them in as data. "Split records longer than 100 characters" should become a field holding the character count.
- **Prefer worded scales to numbers.** For rating or judging, define labeled levels ("Very low", "Low", "Neutral", "Good", "Very good") with a description each, and convert to numbers afterwards.
- **Replace subjective words.** "Too long", "interesting", "better" need an objective definition.
- **Tables beat JSON for tabular input**, and cost fewer tokens.
- **Model-reported confidence is weakly calibrated.** Use it for ranking within a batch, not as a probability.

## Frontend and visual design

Models have a recognizable default visual style on open-ended briefs, and it differs by model.

- A generic instruction ("avoid a generic AI look", "make it clean and modern") mostly swaps one default for another.
- **Specify the design concretely**: palette values, typefaces, spacing, layout, motion. Models follow explicit specifications closely.
- **Name the specific patterns to avoid** when you can see them in the output, for example a cream background, italic accent words in headlines, numbered section labels, or pill-shaped buttons.
- **Ask for options first** when you want variety. Sampling temperature is no longer available for this on most flagship models:

```
Before building, propose four distinct visual directions tailored to this brief, each as background color, accent color, typeface, and a one-line rationale. Ask the user to pick one, then implement only that direction.
```

- Give visual references where the model accepts images, and a design tokens file for consistency across a project.
- Ask explicitly for interaction details, animation, and polish if you want them. Literal models build what was asked.
