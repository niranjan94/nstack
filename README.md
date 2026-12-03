# nstack

My personal collection of skills I use with AI Agents. 

## Skills

| Skill | Description |
|-------|-------------|
| [guided-learning](skills/guided-learning/SKILL.md) | Socratic learning companion that guides toward understanding instead of giving answers, with optional progress tracking |
| [pin-github-actions](skills/pin-github-actions/SKILL.md) | Audit and pin GitHub Actions to commit SHAs with version comments for supply chain security |
| [postgres-explorer](skills/postgres-explorer/SKILL.md) | Explore and query PostgreSQL databases in strict read-only mode via psql |
| [prompt-engineering](skills/prompt-engineering/SKILL.md) | Model-agnostic prompt engineering guide for frontier models from OpenAI, Anthropic, Google, xAI, Meta, and others |

## Installation

Add this plugin to your Claude Code configuration:

```bash
npx skills@latest add niranjan94/nstack
pnpx skills@latest add niranjan94/nstack
bunx skills@latest add niranjan94/nstack
```

## Adding a new skill

Create a new directory under `skills/` with a `SKILL.md` file:

```
skills/
  my-new-skill/
    SKILL.md
```

Each `SKILL.md` needs YAML frontmatter with `name` and `description` fields, followed by the skill instructions in Markdown.

## License

[MIT](LICENSE)
