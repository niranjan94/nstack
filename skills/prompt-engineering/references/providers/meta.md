# Meta (Muse, Llama)

Provider-specific facts for Meta's models. The current family is Muse, from Meta Superintelligence Labs. Llama is legacy.

**Verified: 2026-12-03** against dev.meta.ai, ai.meta.com, and Meta's GitHub repositories. Doc pages carry no dates.

**What exists.** There is no general prompting guide for the hosted Muse models. Guidance is spread across API protocol pages, the reasoning page, and cookbook recipes. The two open-weight Muse models do have dedicated prompting guides, and those contain the most concrete prompt-writing advice Meta publishes.

## Table of contents

- [Lineup](#lineup)
- [API checklist for hosted Muse](#api-checklist-for-hosted-muse)
- [Prompt guidance](#prompt-guidance)
- [Agents and coding](#agents-and-coding)
- [Open-weight Muse: template and tokens](#open-weight-muse-template-and-tokens)
- [Llama (legacy)](#llama-legacy)
- [Where Meta differs from common advice](#where-meta-differs-from-common-advice)
- [Sources](#sources)

---

## Lineup

**Hosted, through the Meta Model API.** All always reason; `none` returns 400.

| Model ID | Role | Default effort |
| --- | --- | --- |
| `muse-wonder-1.0` (preview) | Most capable. Complex software engineering, long-horizon agents, orchestration | `max` |
| `muse-spark-1.3` | Agentic and coding at scale. Recommended for new work | `high` |
| `muse-ember-1.0` | Efficient execution: sub-agents, tool loops, routing, bulk processing | `max` |

All have a context of about 1M tokens. `muse-spark-1.2` is recommended for audio input.

**Open-weight Muse.**

| Model | Size | Reasoning |
| --- | --- | --- |
| Muse Spark Open | 816B mixture of experts, 42B active, 1M context | Always on. `low`, `medium`, `high`, `xhigh` (default) |
| Muse Glimmer | 30B dense, 128K context | Always on. `low`, `medium`, `high` (default), `xhigh` |

**Llama (legacy, non-reasoning).** Llama 4 Scout and Maverick, Llama 3.3, 3.2, 3.1. No Llama 5 appears in Meta's docs.

For harnesses built around three tiers, Meta maps top tier to `muse-wonder-1.0`, middle to `muse-spark-1.3`, and small to `muse-ember-1.0`.

## API checklist for hosted Muse

- **Endpoints.** Three wire formats over one backend: OpenAI-compatible Responses (recommended for agents), OpenAI-compatible Chat Completions, and Anthropic-compatible Messages. Responses is the only one that carries reasoning between calls. On the Messages format, a thinking budget is accepted but not translated into effort, and disabling thinking returns 400.
- **Effort.** `minimal`, `low`, `medium`, `high`, `xhigh`, `max`. "Use the lowest level that gives you acceptable results." For agentic coding on Muse Wonder, start at `high` and save `xhigh` and `max` for the hardest problems. Note the defaults are `max` on Wonder and Ember, so set a level explicitly.
- **Output cap includes reasoning.** "If the model spends most of the budget on reasoning, the visible response may be truncated."
- **Sampling.** "Muse Spark is tuned to run at the default sampling settings (`temperature: 1.0`, `top_p: 1.0`) and performs best there. Leave both unset unless you have a specific reason to change them, and adjust only one." To make output more focused or repeatable, prefer clearer instructions, and a seed for best-effort reproducibility, over lowering temperature. Penalties are unsupported and `logprobs` returns 400.
- **Roles.** `developer` is the highest-precedence role you can set. `system` is accepted for compatibility and ranks the same, so prefer `developer`. Precedence works by role, not position. Meta's mental model: `developer` is the function definition and `user` is the arguments.
- **Hidden context.** Every prompt includes Meta-injected steering context: a hidden system prompt, a default developer message, and scaffolding for built-in tools.
- **`instructions`** on Responses is equivalent to a developer message, applies to the current request only, and must be resent with `previous_response_id`, as must tools and effort.
- **Reasoning replay.** Raw reasoning is never returned. Replay encrypted reasoning with the `include` parameter, or use `previous_response_id`. The two cannot be combined in one request. Stateless encrypted replay is the recommended path for agents.
- **Message phase.** Assistant messages may carry `phase: "commentary"` for a preamble before a tool call. Preserve and resend it. Replaying commentary as a normal answer directly before a function call returns 400.
- **Structured output.** JSON schema with constrained decoding, so output is guaranteed to conform. Recursive schemas are rejected. Limits: depth 10, 5,000 properties, 1,000 enum values.
- **Tool arguments are not guaranteed** to validate against the schema. Always parse and validate them.
- **Tools.** OpenAI-style function tools. Responses also supports freeform custom tools, built-in web search, and tool search with deferred loading, which appends deferred tools at the end of context and preserves the cache prefix. No automatic truncation: requests over the context limit fail.
- **Caching.** Automatic prefix caching. "Your main control is order: put stable content first, such as system prompt, instructions, and examples, and put variable content last." An optional `prompt_cache_key` should identify the shared prefix, such as an application or use case, not a user or request. This is the opposite of xAI's per-conversation key.

## Prompt guidance

**System prompt template from the Muse Spark Open guide.** Meta notes that the model "pays more attention to the beginning of the system prompt, so put the rules that must always hold first":

```
You are [specific role].

## Objective
Produce [precise user-visible outcome].

## Priority rules
1. [Highest-severity invariant]
2. [Second priority]
3. [Tie-breaker]

## Scope check
Before detailed analysis, determine if in scope. If out of scope, return [exact behavior].

## Decision procedure
1. Identify [signals].
2. Apply rules in priority order.
3. Resolve ambiguity via [explicit criterion].
4. Do not infer [unsupported info].

## Tools
Use native tool calls. Use [tool] when [condition]. Do not invent results.

## Output
Return exactly: {"decision":"...","confidence":0.0,"evidence":["..."],"explanation":"..."}

## Completion
Stop when all fields supported. If evidence unavailable, return [explicit unknown].
```

The priority-ordered rules with an explicit tie-breaker, the scope check, and the completion rule are a good skeleton for any model. The emphasis on the very start of the system prompt may relate to this model's architecture, which uses sliding-window attention in most layers; do not generalize it to "everything important first" on other models.

"You don't need to describe your tools in the system prompt. Pass them in `tools`."

**From the Muse Glimmer guide:**

- "Be specific about the task. 'You are a Python code reviewer' outperforms 'You are a helpful assistant.'"
- "State constraints upfront: output format, length limits, tone."
- "Avoid meta-instructions about how the model works internally."
- On reasoning: "You don't prompt this into existence: it's built into the format."
- "Lower isn't automatically worse: where the environment validates the answer or the caller can retry cheaply, extra reasoning adds little."
- Cutting the token limit too low clips the model mid-reasoning before it reaches the answer.
- Do not run it greedy: a temperature of 0 overrides the published settings.

**From the cookbook:**

- "A tight page of principles beats an exhaustive spec: over-specifying every function signals the model needs hand-holding and can actually hurt results."
- "Describe the what and the feel; let the model own the how. The acceptance criteria double as the model's own definition of done."
- One-shot build prompt shape: role, tech stack, assets, mechanics, deliverable, acceptance criteria. Lead with constraints, make acceptance criteria explicit, constrain the technology and free the implementation.

**Formatting.** Meta shows Markdown `##` headings with numbered rules. No page recommends XML tags for user-authored structure. XML-like tags appear in the open-weight models' own wire format for tool calls and results, which is a reason to avoid reusing those tag names in user content for those models.

**Media.** Place each piece of media where it belongs relative to the text that refers to it.

## Agents and coding

- Put the largest model on the main loop and the efficient model on sub-agents and background tasks.
- Agent loop guards: maximum iterations, a token budget, and stuck detection, for example stopping after the same tool call with the same arguments repeats three times. An objective check such as a test defines "done".
- Give the model sight: a browser tool to inspect rendered output, and error screenshots.
- Meta's coding agent reads `AGENTS.md` and `CLAUDE.md`, with deeper files taking precedence. Memory files load even in untrusted workspaces, which makes them an injection surface.
- Subagent definitions: a description that says what the agent does and what to give it, and a prompt that says what to focus on, what to produce, and how to report back.
- Manage conversation length yourself, with a sliding window that always keeps developer instructions, or periodic summaries.

## Open-weight Muse: template and tokens

Always use the model's chat template through the tokenizer. Hand-building the string is error-prone.

- Turn format: `<|start|>role<|message|>content<|eot|>`, beginning with `<|begin_of_text|>`.
- `<|eom|>` ends a message while the turn continues. **Never use it as a stop token.** `<|eot|>` ends the turn.
- Assistant turns are addressed to a recipient: `to=self` for private reasoning, `to=commentary` for progress updates (Spark Open only), `to=<tool_name>` for a tool call, `to=user` for the final answer.
- The template merges your system prompt into its own system block along with default lines, tool definitions, reasoning strength, and a recipient list. Set the current date through a template argument.
- **Reasoning strength is a line in the system block.** Spark Open uses numbers (`low` 8, `medium` 32, `high` 256, `xhigh` 512), and a line such as `Reasoning strength: 256.` in the prompt takes precedence over the API parameter. Glimmer uses level names through a template argument.
- Tool calls use Meta's native format. Serving stacks with the matching parsers convert it to OpenAI-style tool calls. Spark Open supports parallel calls, with results returned in call order. Glimmer supports one tool call per turn.
- Sampling: Spark Open at temperature 1.0 and top_p 1.0. Glimmer at temperature 1.0, top_p 0.95, top_k 64.

## Llama (legacy)

- Llama 4 uses `<|header_start|>role<|header_end|>` turn headers and `<|eot|>`. Llama 3.1 to 3.3 use `<|start_header_id|>role<|end_header_id|>` and `<|eot_id|>`. Use the chat template.
- Llama 4 zero-shot tool calling defines functions as JSON in the system or user message, and the model replies with a Python-like list of calls.
- These are non-reasoning models. Meta's Llama guide still teaches chain-of-thought prompting, self-consistency, and role prompts, and its recommended tool-calling system prompt is heavily rule-based with capitals and correct and incorrect examples. That guidance fits these models and is superseded for Muse.
- Meta suggests a system prompt for Llama 4 that names unwanted moralizing phrases explicitly to reduce false refusals and preachy language.

## Where Meta differs from common advice

| Common advice | Meta position |
| --- | --- |
| Lower temperature for determinism | Leave sampling at defaults; prefer clearer instructions |
| The system role is the top authority | `system` has no extra precedence; prefer `developer` |
| Instructions must come first in the message list | Precedence is by role, not position (hosted) |
| Add "think step by step" | Muse always reasons; control depth with effort |
| More reasoning is always better | Use the lowest level that gives acceptable results |
| Describe your tools in the system prompt | Not needed; pass them as tools |
| Be exhaustive in specs | A tight page of principles beats an exhaustive spec |
| Strict mode guarantees valid tool arguments | Not on Meta; always validate |
| Use a per-user cache key | Key by shared prefix |

## Sources

- `https://dev.meta.ai/docs/models`, `choose-a-model`, `reasoning`
- `https://dev.meta.ai/docs/protocols/responses`, `chat-completions`, `messages`
- `https://dev.meta.ai/docs/structured-output`, `tool-calling`, `prompt-caching`
- `https://dev.meta.ai/docs/muse-spark-open/prompting` and `https://dev.meta.ai/docs/muse-glimmer/prompting`
- `https://dev.meta.ai/docs/cookbook/one-shot-game-dev` and `basic-agent-loop`
- Llama: `https://dev.meta.ai/llama/docs/model-cards-and-prompt-formats/llama4` and `https://github.com/meta-llama/llama-models`
