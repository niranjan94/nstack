# nstack

My personal collection of skills I use with AI Agents. 

## Skills

| Skill | Description |
|-------|-------------|
| [babysit-pr](skills/babysit-pr/SKILL.md) | Watch a PR through CI and review bots, fix the real findings, and report when it is ready |
| [file-pr](skills/file-pr/SKILL.md) | File a concise PR that leads with the problem, sketches the change as a diff, shows evidence, and states the merge risk |
| [full-send](skills/full-send/SKILL.md) | Say "full send" to take a change to a merged PR unattended: proof, second-model review, PR, CI, merge |
| [full-stop](skills/full-stop/SKILL.md) | Say "full stop" for the same flow, stopping when the PR is ready for you to merge |
| [guided-learning](skills/guided-learning/SKILL.md) | Socratic learning companion that guides toward understanding instead of giving answers, with optional progress tracking |
| [leaving-comments](skills/leaving-comments/SKILL.md) | Write and post short, specific comments on GitHub issues and PRs on your behalf, with drafts for replies that need your approval |
| [pin-github-actions](skills/pin-github-actions/SKILL.md) | Pin GitHub Actions to commit SHAs with version comments when writing or changing workflows, and audit and update existing ones, using a bundled resolver script |
| [postgres-explorer](skills/postgres-explorer/SKILL.md) | Explore and query PostgreSQL databases via psql in a session that is read-only from the first statement |
| [prompt-engineering](skills/prompt-engineering/SKILL.md) | Model-agnostic prompt engineering guide for frontier models from OpenAI, Anthropic, Google, xAI, Meta, and others |
| [review-loop](skills/review-loop/SKILL.md) | Say "review loop" to have a second model review a change in a bounded loop until its real findings are settled: Gemini Neon for simple changes, GPT Sol for complex or risky ones |
| [test-audit](skills/test-audit/SKILL.md) | Audit a test suite, then cut junk tests, repair false guards, and fill real gaps after you approve the report. Runs only when you invoke it by name |

### PR workflow

The PR skills call each other, so install them together: `full-send` runs `full-stop`, which uses `review-loop`, `file-pr`, and `babysit-pr`. `babysit-pr` uses `leaving-comments`.

They need:

- An authenticated [GitHub CLI](https://cli.github.com) (`gh`).
- A way to reach Gemini Neon and GPT Sol for `review-loop`, either through [T3 Code](https://github.com/pingdotgg/t3code) or the `agy` and `codex` CLIs.
- `python3` for the PR watcher in `babysit-pr`, when used outside T3 Code.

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

## Credits

The PR workflow skills are adapted from [tstack](https://github.com/t3dotgg/tstack) by Theo Browne. The PR body in `file-pr` also draws on `pr` from [mattpocock/skills](https://github.com/mattpocock/skills) and `show-me` from [humanlayer/skills](https://github.com/humanlayer/skills). Their license notices are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

[MIT](LICENSE)
