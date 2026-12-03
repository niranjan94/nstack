# Reasoning and Effort

How to configure and steer reasoning on models that think before they answer, which now means nearly every flagship model. Provider-neutral. Parameter names, levels, and defaults are in `provider-matrix.md`.

## Table of contents

- [Native reasoning is the default](#native-reasoning-is-the-default)
- [Choosing an effort level](#choosing-an-effort-level)
- [Fix the prompt before raising effort](#fix-the-prompt-before-raising-effort)
- [Steering reasoning with wording](#steering-reasoning-with-wording)
- [Do not ask for reasoning in the output](#do-not-ask-for-reasoning-in-the-output)
- [Output caps and reasoning](#output-caps-and-reasoning)
- [Reasoning with structured output](#reasoning-with-structured-output)
- [Overthinking and over-exploration](#overthinking-and-over-exploration)
- [Self-check and verification instructions](#self-check-and-verification-instructions)
- [Examples and reasoning](#examples-and-reasoning)
- [When reasoning is off or unavailable](#when-reasoning-is-off-or-unavailable)

---

## Native reasoning is the default

Current flagship models from Anthropic, OpenAI, Google, xAI, Meta, Mistral, DeepSeek, and Alibaba all reason before answering by default, and on the top models of most of these labs it cannot be disabled. The reasoning is adaptive: the model spends less on easy inputs and more on hard ones, within a range set by an effort or thinking-level parameter.

What this changes for prompt authors:

- Chain-of-thought scaffolding ("think step by step", "first outline your plan") is redundant. OpenAI, Google, Meta, Amazon, and Microsoft each say to remove it for reasoning models, and several say it can make results worse.
- A general instruction ("think this through carefully") tends to beat a hand-written reasoning procedure when you do need to nudge. The model's own approach is usually better than the one a prompt author would prescribe.
- The main control is now an API parameter, not wording.

## Choosing an effort level

Effort trades quality against latency and cost. It usually affects more than hidden reasoning: at lower levels, models also make fewer and terser tool calls and scope work more tightly to what was asked.

Rules that every lab's guidance agrees on:

1. **Set the level explicitly on every request.** Defaults differ by model, differ inside one family (Gemini 4 Carbon defaults to `medium`, Neon and Hydrogen to `high`), and have flipped between consecutive generations at more than one lab. An omitted parameter means the provider chooses, and that choice changes when the model string changes.
2. **Level names are not comparable across models.** "Medium" on a new model may do more than "high" on its predecessor. Never carry a level across a model change. Never translate a token budget into a level by formula.
3. **Pick the lowest level that passes your evaluations.** Run your test cases at each level. Higher is not automatically better: on routine tasks it adds latency, cost, unrequested extras, and sometimes worse output.
4. **Verify the effective level.** Some providers silently remap names they do not support (asking for `medium` on DeepSeek or Qwen4-Max gets `high`). Check the documented level list.

Typical starting points, to be confirmed by testing:

| Workload | Start at |
| --- | --- |
| Classification, routing, extraction, short lookups, high-volume or latency-sensitive calls | The lowest available level |
| Everyday coding, agentic work, well-specified tasks | The provider's recommended default, often the middle of the range |
| Hard debugging, deep planning, long-horizon agents, research | One level above the default |
| The top one or two levels | Only where your own tests show a gain that justifies the cost |

Changing effort in the middle of a conversation can invalidate the prompt cache. Anthropic and OpenAI provide ways to change it mid-conversation without touching the cached prefix; on Gemini 4, changing the thinking level invalidates the whole cache. See the provider files.

## Fix the prompt before raising effort

When output is weak, the first instinct is to raise effort. OpenAI calls effort a last-mile knob and gives a checklist to run first; it applies to any reasoning model:

- Is there a stated success criterion?
- Do the instructions contradict each other? A reasoning model spends its budget trying to reconcile the conflict.
- Are stopping criteria present, or is the model left to decide when it has done enough?
- Is tool access open-ended with no rule for which tool to use when?
- Is the context the model needs actually in the prompt?

High effort combined with conflicting instructions, weak stop rules, or unbounded tools produces overthinking and worse output, not better.

The reverse also holds: if a task that needs multi-step reasoning comes back shallow at a low level, raise the level instead of writing a long prompt to compensate.

## Steering reasoning with wording

Wording can nudge reasoning, but it is unreliable and getting weaker with each generation.

- Asking for more ("think hard about this before responding") generally works and costs tokens.
- Asking for less ("answer directly without deliberating") no longer works reliably on the newest Claude models at medium effort and above. Anthropic's guidance is that lowering effort is the better first lever because it is calibrated and not sensitive to wording.
- Instructions that tell a model not to think can backfire where thinking is partly disabled, causing internal markup to leak into the visible answer.

Use wording for fine adjustment after the level is set, and test it on the specific model.

## Do not ask for reasoning in the output

Instructions such as "show your reasoning", "explain your thinking step by step", or a required `reasoning` field are a holdover from non-reasoning models. On reasoning models they are redundant, and on some providers they are a compliance problem:

- Anthropic's current models can decline such requests with a `reasoning_extraction` refusal. This covers reasoning requested in the response text, in a JSON field, in a tool parameter, and reasoning shown inside few-shot examples.
- Microsoft's Azure documentation says that attempts to extract a reasoning model's reasoning by means other than the reasoning summary parameter may violate its acceptable use policy.
- OpenAI, xAI, Meta, and Amazon return raw reasoning encrypted, summarized, or redacted.

What to do instead:

- If the application needs to show reasoning, use the provider's reasoning summary or thinking display feature.
- If you need justification for an answer, ask for the evidence, the sources, or a short explanation of the result. "Explain why this is the right classification" is a request about the answer; "write out your reasoning process" is a request for the reasoning.
- Audit everything that reaches the model for these instructions: system prompts, skills, tool descriptions, schemas, and examples.

## Output caps and reasoning

On most providers the maximum output setting covers hidden reasoning plus the visible answer. A cap that was comfortable on a non-reasoning model can be consumed entirely by reasoning, giving an empty or truncated response that still reports a normal or `max_tokens` stop.

- Leave generous headroom, or leave the cap unset where the provider's default is high. Google recommends at least 32,768 on Gemini 4 Carbon; OpenAI suggests reserving at least 25,000 when starting out; Anthropic suggests starting at 64,000 for the top effort levels.
- To reduce cost or latency, lower the effort level. Do not shrink the cap.
- Treat a response that stopped on the token limit as failed even if it parses.
- xAI is the exception: its cap covers only the visible answer.

Newer tokenizers also produce more tokens for the same text (about 30 percent more on current Claude models compared with the previous generation), so caps tuned for an older model may truncate equivalent output.

## Reasoning with structured output

When the output is constrained to a schema, the model has nowhere visible to work things out. It can only reason in its hidden reasoning, and at low effort it may skip that. The result is a syntactically valid answer that is wrong.

- For tasks that need reasoning and return JSON, keep effort at a level where the model actually thinks, or add a short instruction at the end of the system prompt such as "Think the problem through before you answer."
- Do not add a `reasoning` field to the schema as a workaround on providers that restrict reasoning extraction. An `explanation` or `evidence` field that describes the result is fine.
- Splitting into two calls (analyze, then format) works but costs latency and tokens. Use it when you need the intermediate output anyway.

## Overthinking and over-exploration

Signs: long latency on simple requests, repeated searches or file reads, re-deciding settled questions, surveying options that will not be pursued.

In order of preference:

1. Lower the effort level.
2. Add stopping criteria and budgets: what counts as enough evidence, how many searches are reasonable for an ordinary question.
3. Replace blanket instructions with conditional ones. "Use the search tool when the answer depends on information that may have changed" instead of "always search".
4. Remove thoroughness language left over from older models ("be THOROUGH", "leave no stone unturned"). On current models it causes exactly this behavior.
5. Add a commitment instruction:

```
When you have enough information to act, act. Choose an approach and commit to it. Do not revisit a decision unless new information contradicts your reasoning, and do not narrate options you will not pursue.
```

## Self-check and verification instructions

"Before you finish, verify your answer against the criteria" is a long-standing technique. On current models its value depends on the model and the effort level, and it can point in either direction:

- Some models verify their own work unprompted. An added verification instruction compounds with that and wastes tokens. Anthropic documents this for Claude Opus 5.
- Some models skip checks at low effort and need an explicit instruction to run a real one. Anthropic documents this for Claude Sonnet 5.5 and Haiku 5.5.
- At the highest effort levels, some models start extra review rounds on their own and need to be told to stop when the work passes its checks.

So do not carry a verification instruction across models by habit. Check which way the target model errs, at the effort level you will use. When you do ask for verification, make it concrete: name the check to run (tests, type-checker, build, a comparison against a stated criterion), not "double-check your work".

## Examples and reasoning

- Few-shot examples shape how a reasoning model approaches similar problems internally. Present each as a problem, the method to apply, and the expected answer.
- Do not put a worked chain of thought inside tags in the examples. It is unnecessary on reasoning models and can trigger refusals on Anthropic models.
- On non-reasoning models, where examples do include reasoning, the reasoning must come before the answer. A model that states the answer first then rationalizes it.

## When reasoning is off or unavailable

Manual chain of thought still applies in a shrinking set of cases: non-reasoning models (legacy Llama, small open-weight models), providers where reasoning is off by default (Amazon Nova 2), and deployments that disable reasoning for latency.

- Ask the model to reason before it answers, and to mark the final answer so it can be extracted: "Work through the problem, then give the final answer in `<answer>` tags."
- Prefer prompt chaining when you need a clean final label: one call produces the analysis, a second call returns only the answer given that analysis.
- Before disabling reasoning for speed, compare it against reasoning enabled at the lowest effort level. Several labs report that low-effort reasoning beats disabled reasoning at similar cost, and disabled reasoning has side effects on some models: fewer tool calls, skipped tool calls when combined with JSON output, and leaked internal markup.
- A manual chain-of-thought prompt is still reasonable when you need the reasoning to be auditable and the provider redacts native reasoning. Amazon's Nova documentation lists this as a legitimate reason to use it.
