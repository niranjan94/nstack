---
name: file-pr
description: Write and file a concise pull request that leads with the problem, shows evidence, and states the merge risk. Use this whenever the user asks to file, open, or create a PR, or to write or rewrite a PR title or body, and whenever another skill needs a PR filed.
metadata:
  credits:
    - source: t3dotgg/tstack
      author: Theo Browne
      license: MIT
      url: "https://github.com/t3dotgg/tstack"
    - source: mattpocock/skills (pr)
      author: Matt Pocock
      license: MIT
      url: "https://github.com/mattpocock/skills"
    - source: humanlayer/skills (show-me)
      author: Dex Horthy
      license: MIT
      url: "https://github.com/humanlayer/skills"
---

# File PR

## Before filing

- Check whether the branch already has a PR. If it does, update that one.
- Read the whole diff against the base branch and confirm it matches the goal, with nothing unrelated in it.
- If the repository has a PR template, use its headings and fit the content below into them.

## Title

The title usually becomes the commit message. Use Conventional Commits (`type(scope): subject`) unless the repository's recent merged PRs follow another convention. Say why the change matters, not which mechanism you used:

- Weak: `perf(server): negotiate permessage-deflate on the websocket`
- Better: `perf(server): cut websocket frame size by 70% with gzip`

## Body

Use this template:

```markdown
## Summary

<the problem, then the fix, in one or two plain sentences>

<diff sketch, plus a diagram or tree if it helps>

## Evidence

- **Before:** <screenshot/output/failing test run>
  **After:** <screenshot/output/passing test run>

## Merge Danger

**Door:** <one-way or two-way>

<optional: description>

**Blast Radius:** <one-word description>

<optional: potential ramifications of merge>
```

Skip all preambles, keep prose brief, and do not hard-wrap it. Use the user's domain language from `GLOSSARY.md` if there is one.

### Summary

Open with the problem as the user would describe it, based on their original request, then say what is different now. Do not list what was changed, since the diff already shows that.

- Weak: "Removed implicit workspace carry-over from every new thread entry point. Deleted `buildContextualThreadOptions` and the v1 sidebar's seed-context machinery."
- Better: "The 'new worktree' default was ignored when starting a thread from an existing worktree. Now your preference always applies."

Then show the change. Every PR gets at least a diff sketch, however small the change: a few lines in a `diff` block that show the behavior or structure before and after, not a paste of the real diff. Add another view from the list below only when the sketch alone does not make the key point clear, and keep each one as small as possible.

- Show logic or an algorithm as pseudocode:

```text
on(save)
  if content is unchanged
    return cached result
  write new content
  return fresh result
```

- Show runtime control flow as a call tree:

```text
submitForm
  createSession
    persistPrompt
    launchAgent
  navigateToSession
```

- Show UI structure as a component tree, including state and module boundaries that matter:

```text
<SessionPage> (apps/example/src/routes/session.tsx)
  useSessionEvents()
  <SessionToolbar>
    <RunSkillButton> (packages/ui)
```

- Show file responsibility or a broad refactor as a shallow file tree:

```text
src/
├── commands/       # parses user actions
├── sessions/       # owns session state
└── transport/      # sends API requests
```

- Show component interaction, control flow, or data flow with Mermaid:

```mermaid
sequenceDiagram
    participant User
    participant UI
    participant Daemon
    User->>UI: choose command
    UI->>Daemon: send expanded prompt
    Daemon-->>UI: stream result
```

- Use `diff` when the point is what changes and the surrounding shape already exists. Match the diff shape to the topic.

For a component change:

```diff
 <SessionPage>
   useSessionEvents()
   <SessionToolbar>
+    <RunSkillButton />
   <SessionTimeline>
+    <SkillResultCard />
```

For a file-layout change:

```diff
 src/
 ├── commands/
+│   └── show-me.ts       # expands the slash command
 ├── sessions/
-└── transport.ts
+└── transport/
+    ├── client.ts
+    └── stream.ts
```

For a call-tree or call-stack change:

```diff
 submitForm
   createSession
     persistPrompt
+    expandSkillMention
     launchAgent
-  navigateToSession
+  navigateToSession
+    subscribeToEvents
```

For a state or control-flow change:

```diff
 on(save)
-  write content
+  if content is unchanged
+    return cached result
+  write new content
+  invalidate cache
```

- Show the whole block when most of it is new, when omitted context would hide ownership or order, or when the user needs a copyable target shape:

```ts
function expandSkill(command: string): string {
  const skillName = command.slice(1);
  return `use the ${skillName} skill`;
}
```

#### Guidance

Place each visual next to the short text it supports. Keep only the calls, files, props, states, and boundaries needed to answer the user's current question or the options to resolve the current discussion point.

The diff sketch is the minimum. You may add one or more of the others, but it is unlikely you will use all of them. Use your judgement and don't overwhelm the user.

### Evidence

Concrete evidence that the change works. Show a before and after.

Screenshots are S-tier - when the environment is set up for it and the change is visual.

Execution-based evidence is A-tier. Test results, console output. Show the exact test that now fails and passes, using pseudocode.

Only include what you actually ran, and say what remains unverified. If a temporary test proved the change, show that run and say the test was not kept.

### Merge Danger

Describe whether it's a one-way or two-way door. You can walk back through two-way doors, but not one-way doors. A PR that is cheap to roll back is lower risk. Changes that involve destructive actions or hard-to-reverse decisions are one-way doors.

The blast radius is the potential impact or scope of the changes introduced by this PR. Consider all possibilities. Examples are layout shift, breakages for consumers, mobile responsiveness, etc.

For a small PR that is a two-way door with a narrow blast radius, collapse the section to one line under the heading, without the bold labels: "Two-way door, affects only the docs site." Judge this by risk as well as size. A one-way door always gets the full form, even when the diff is one line.

## Filing

- Leave out attribution: no model or harness names, no "Generated with" line, no agent co-author trailers. Keep credit for human contributors.
- Check the title, body, quotes, and screenshots for secrets and private details.
- Open a real PR rather than a draft, so CI and review bots run, unless the user asked for a draft.
- Use the harness's PR tool when it has one (`pull_request_create` in T3 Code), otherwise `gh pr create --body-file <file>`. If that fails because the GraphQL rate limit is used up, go through REST: `gh api repos/<owner>/<repo>/pulls -f title=... -f head=... -f base=... -F body=@<file>`.
- Give the user the PR link. If they also asked you to watch it, continue with `babysit-pr`.
