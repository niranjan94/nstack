---
name: pin-github-actions
description: >
  Pin GitHub Actions to commit SHAs with version comments, resolve the current release of any action, and audit and
  update existing workflows. Use this skill every time you create a new GitHub Actions workflow or composite action, or
  add or change a `uses:` line in an existing one, even when the user never mentions pinning or versions, so that every
  action you write is a current release pinned to its commit instead of a version recalled from memory. Also use it
  whenever the user asks about GitHub Actions versions, wants to pin actions to SHAs, check for outdated actions, update
  CI workflows, harden CI supply chain security, or audit workflow dependencies, and when they mention "pin actions",
  "update actions", "latest action versions", "SHA pinning", "actions.lock", or a compromised action.
---

# Pin GitHub Actions

Pin each external action to a full commit SHA with a version comment. This covers two situations: [writing a workflow or adding an action](#writing-a-workflow-or-adding-an-action), where every new `uses:` line should land pinned to a current release, and [auditing a repository](#auditing-a-repository), where existing references are checked, updated, and pinned.

A tag such as `@v4` is mutable. Whoever controls the action's repository, including an attacker who compromises it, can move the tag to different code, and every workflow that references it runs that code on its next run with access to the workflow's secrets. This is how the `tj-actions/changed-files` compromise spread in 2025. A commit SHA cannot be moved. The trailing comment keeps the line readable, and Dependabot and Renovate read it to keep the pin current:

```yaml
uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2
```

## Check for a lockfile first

If `.github/workflows/actions.lock` exists, the repository uses GitHub's workflow dependency lockfile, and the lockfile already pins each action to a commit. Workflow files are meant to keep readable tags there, so do not rewrite them to SHAs. Run the script without `--write` to find the right versions (`target.tag` for each action), put those full version tags in the workflow files, then run `gh actions-lock` to regenerate the lockfile. The lockfile does not cover calls to reusable workflows in other repositories (`jobs.<job_id>.uses`), so those still need a SHA. Pin them with `--only owner/repo`.

If there is no lockfile, continue with SHA pinning. Mention the lockfile to the user as an alternative when you present an audit. It also covers transitive dependencies (the actions that an action calls), which SHA pins in a workflow file cannot.

## The script

Resolving and writing the pins is done by `scripts/pin_actions.py` in this skill's directory. It needs `python3` and an authenticated `gh` CLI. Use it instead of recalling versions or copying SHAs by hand, for two reasons. Version numbers from memory are stale: actions release new majors often, and an old major may run on a deprecated runtime. And a 40-character hash that is transcribed wrong either fails the workflow or pins the wrong code.

With no arguments it scans `.github/workflows/`, `.github/actions/`, and a root `action.yml`. Given file or directory paths, it scans only those. Without `--write` it prints a JSON report and changes nothing.

## Writing a workflow or adding an action

1. **Write the `uses:` lines with a placeholder ref.** Any ref works, because the script replaces it. Use `@latest` when you don't know a real tag:

   ```yaml
   - uses: actions/checkout@latest
   - uses: astral-sh/setup-uv@latest
   ```

   If the repository already uses the same action in another workflow, copy that pinned line instead, so the repository stays on one version of each action.

2. **Pin to the current releases.** For a new file, resolve everything in it:

   ```bash
   python3 <skill-dir>/scripts/pin_actions.py --write --bump-all .github/workflows/new.yml
   ```

   When adding to an existing workflow, limit the change to the action you added so the rest of the file is untouched:

   ```bash
   python3 <skill-dir>/scripts/pin_actions.py --write --only owner/repo --bump owner/repo .github/workflows/ci.yml
   ```

   Releases published in the last 3 days are held back in favor of the previous one, and the entry's `notes` say when that happened.

3. **Check the inputs against the pinned version.** The `with:` inputs you remember may belong to an older major. Read the action's metadata at the commit you just pinned (`target.sha` in the output) and fix any input that was renamed or removed. For a subpath action, the file is `<subpath>/action.yml`.

   ```bash
   gh api "repos/{owner}/{repo}/contents/action.yml?ref={sha}" --jq .content | base64 -d
   ```

4. **Confirm and report.** Check `git diff` to see that every new `uses:` line carries a SHA and a version comment. Tell the user which versions were pinned. If the rest of the repository still has unpinned references, say so and offer an audit. Do not rewrite lines the user did not ask you to touch.

The [special cases](#special-cases) below apply here too.

## Auditing a repository

### 1. Audit

Run from the repository root. Nothing is modified.

```bash
python3 <skill-dir>/scripts/pin_actions.py
```

The JSON has one entry per distinct reference. Key fields:

| Field | Meaning |
| --- | --- |
| `status` | `ok` pinned and current. `pin` same code, needs a SHA. `update` a newer release exists in the same major version. `fix-comment` SHA is right, comment is missing or wrong. `branch` references a branch. `unverified` SHA matches no version tag. `unresolved` lookup failed. |
| `current_version` | The most specific version tag pointing at the commit in use |
| `target` | What `--write` would pin to by default: the newest stable release in the current major that is at least 3 days old |
| `latest`, `major_update_available` | The newest stable release overall, and whether it is a newer major |
| `age_days` | Days since that release was published |
| `comment_matches_sha` | `false` when an existing pin's comment names a version the SHA does not correspond to |
| `skipped` | References left alone, such as `docker://` images |

### 2. Present the findings

Show a table of action, current version, target, latest, and status. Then call out anything that needs a human decision:

- **Major updates available.** Read the release notes before recommending one (`gh release view <tag> -R owner/repo`) and summarize the breaking changes, such as a new minimum runner version or renamed inputs.
- **Very new releases.** A release published in the last few days has had little time for a compromise or a regression to be noticed, so the script holds back anything under 3 days old, the same default Dependabot uses. The entry's `notes` say when this happened. Mention it, and use `--min-age 0` or `--pin` only if the user wants the newer release anyway.
- **`comment_matches_sha: false` or `unverified`.** The pin does not match what its comment claims, or the commit matches no release. It could be a typo, an intentional pin to an unreleased fix, or a commit from a fork. Do not paper over it. Show it and ask.
- **`branch` references** such as `@main`. Ask whether to move to a release. A few actions are published as branches by design, `dtolnay/rust-toolchain@stable` for example. Pin those to the branch's current commit with `--pin owner/repo=<branch>`.
- **`unresolved`.** Usually a private or renamed repository, or a typo.

Ask for all of these decisions in one message. If nothing needs a decision, go straight to applying.

### 3. Apply

```bash
python3 <skill-dir>/scripts/pin_actions.py --write [options]
```

| Option | Effect |
| --- | --- |
| (none) | Pin every action to the newest stable release within its current major version |
| `--keep-versions` | Pin at the exact versions in use, with no updates |
| `--bump owner/repo` | Allow that action to move to its latest release across a major version. `--bump-all` does this for every action |
| `--pin owner/repo=ref` | Pin that action to an exact tag, or to the current head of a branch |
| `--skip owner/repo` | Leave that action untouched |
| `--only owner/repo` | Limit the run to that action |
| `--min-age DAYS` | Change the 3-day cooldown for new releases. `0` disables it |
| `path ...` | Scan only these files or directories |

The output gains a `changes` list of before and after lines. Entries with status `branch`, `unverified`, or `unresolved` are never changed unless a `--pin` or `--bump` names them. Quoting, indentation, line endings, and any extra text in a trailing comment are preserved.

### 4. Verify and report

Review `git diff` to confirm that only `uses:` lines changed, then run the audit once more. Everything that was meant to be pinned should now be `ok`. Report how many references were pinned, which versions changed, and what was left alone and why.

Then check for follow-ups and mention the ones that apply:

- **Keeping pins current.** Pins go stale without automation. If the repository has no `.github/dependabot.yml` entry for the `github-actions` ecosystem and no Renovate config, suggest adding one.
- **Enforcement.** The repository and organization Actions settings have a "Require actions to be pinned to a full-length commit SHA" policy, which makes unpinned references fail.

### 5. Offer a commit

Offer to commit the change and show the proposed message. Use Conventional Commits unless the repository follows another convention: `ci: pin github actions to commit SHAs`, or `ci: update and pin github actions to commit SHAs` when versions changed, with a body listing the actions and versions. Commit only after the user agrees.

## Special cases

- **Reusable workflows that verify their own ref.** The SLSA generators under `slsa-framework/slsa-github-generator` must be referenced as `@vX.Y.Z`. Pinning them to a SHA breaks provenance verification. Pass `--skip slsa-framework/slsa-github-generator` and tell the user why it stays on a tag.
- **Container actions** (`uses: docker://image:tag`). The script skips them. They can be pinned by image digest (`docker://image@sha256:...`). Mention this and leave them unless the user asks.
- **Local actions** (`./path` or `$/path`) run the repository's own code and need no pin. A local composite action's own `uses:` lines are scanned like any workflow.
- **Subpath actions** such as `github/codeql-action/init@v3` resolve against the repository named by the first two path segments. The script handles this.
- **Pre-releases** are never chosen as a target. Use `--pin` to select one deliberately.

## Without the script

If `python3` is unavailable, resolve each reference directly. This returns the commit for any tag, annotated or lightweight, and for branches:

```bash
gh api repos/{owner}/{repo}/commits/{ref} --jq .sha
gh api repos/{owner}/{repo}/releases --jq '.[] | select(.prerelease or .draft | not) | .tag_name'
```

Without `gh`, `git ls-remote --tags https://github.com/{owner}/{repo}` lists tags. For an annotated tag, use the SHA on the line ending in `^{}`, which is the commit. The other line is the tag object, which is not a commit and must not be used as the pin. Copy each SHA with care and resolve it a second time after editing to confirm it.
