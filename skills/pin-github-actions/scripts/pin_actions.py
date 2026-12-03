#!/usr/bin/env python3
"""Audit and pin GitHub Actions references to commit SHAs.

Report mode (default) prints JSON and changes nothing. --write rewrites the
`uses:` lines in place. Requires an authenticated `gh` CLI.
"""

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

USES_RE = re.compile(
    r"^(?P<prefix>\s*(?:-\s+)?uses:\s*)(?P<quote>['\"]?)(?P<value>[^'\"\s#]+)(?P=quote)"
    r"(?:\s*#\s*(?P<comment>.*?))?\s*$"
)
VERSION_RE = re.compile(r"^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?$")
COMMENT_VERSION_RE = re.compile(r"^(?:tag=|pin@)?(v?\d+(?:\.\d+){0,2})(?![\w.-])\s*")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


def parse_version(name):
    m = VERSION_RE.match(name or "")
    return tuple(int(p) for p in m.groups() if p is not None) if m else None


def sort_key(parts):
    return (tuple(parts) + (0, 0))[:3] + (len(parts),)


def gh_lines(path, jq):
    out = subprocess.run(
        ["gh", "api", "--paginate", path, "--jq", jq],
        capture_output=True, text=True,
    )
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip().splitlines()[-1] if out.stderr.strip() else "gh api failed")
    return [line.split("\t") for line in out.stdout.splitlines() if line]


def resolve_ref(repo, ref):
    try:
        rows = gh_lines(f"repos/{repo}/commits/{ref}", ".sha")
    except RuntimeError:
        return None
    return rows[0][0] if rows else None


def fetch_repo(repo):
    try:
        tags = {name: sha for name, sha in gh_lines(
            f"repos/{repo}/tags?per_page=100", ".[] | [.name, .commit.sha] | @tsv")}
        releases = {tag: {"prerelease": pre == "true", "published_at": published or None}
                    for tag, pre, published in gh_lines(
                        f"repos/{repo}/releases?per_page=100",
                        '.[] | select(.draft | not) | [.tag_name, .prerelease, (.published_at // "")] | @tsv')}
    except RuntimeError as err:
        return {"error": str(err)}
    return {"tags": tags, "releases": releases}


def read_lines(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read().splitlines(keepends=True)


def discover(root, paths):
    files = set()
    if not paths:
        for pattern in (".github/workflows/**/*.yml", ".github/workflows/**/*.yaml",
                        ".github/actions/**/*.yml", ".github/actions/**/*.yaml",
                        "action.yml", "action.yaml"):
            files.update(p for p in root.glob(pattern) if p.is_file())
    for item in paths:
        p = Path(item).resolve()
        if not p.exists():
            sys.exit(f"path not found: {item}")
        files.update(q for q in (p.rglob("*.y*ml") if p.is_dir() else [p]) if q.is_file())
    return sorted(files)


def scan(files, root):
    refs, skipped = [], []
    for path in files:
        lines = read_lines(path)
        for idx, line in enumerate(lines):
            m = USES_RE.match(line.rstrip("\r\n"))
            if not m:
                continue
            value = m["value"]
            try:
                shown = str(path.relative_to(root))
            except ValueError:
                shown = str(path)
            where = f"{shown}:{idx + 1}"
            if value.startswith(("./", "../", "$/")):
                continue
            if value.startswith("docker://"):
                skipped.append({"uses": value, "location": where,
                                "reason": "container image; pin by digest manually if wanted"})
                continue
            target, _, ref = value.partition("@")
            if not ref or "${{" in value or target.count("/") < 1:
                skipped.append({"uses": value, "location": where, "reason": "not an owner/repo@ref reference"})
                continue
            refs.append({"path": path, "index": idx, "location": where, "action": target,
                         "repo": "/".join(target.split("/")[:2]), "ref": ref,
                         "comment": m["comment"] or None, "match": m})
    return refs, skipped


def release_info(tag, sha, data, now):
    info = {"tag": tag, "sha": sha, "published_at": None, "age_days": None}
    published = data["releases"].get(tag, {}).get("published_at")
    if published:
        when = dt.datetime.fromisoformat(published.replace("Z", "+00:00"))
        info.update(published_at=published, age_days=(now - when).days)
    return info


def analyse(action, repo, ref, comment, data, now, bump, pin, keep, min_age):
    entry = {"action": action, "current_ref": ref, "comment": comment, "notes": []}
    if "error" in data:
        return {**entry, "status": "unresolved", "notes": [data["error"]]}
    tags = data["tags"]
    if not tags:
        return {**entry, "status": "unresolved", "notes": ["repository has no tags"]}

    by_sha = {}
    for name, sha in tags.items():
        parts = parse_version(name)
        if parts:
            by_sha.setdefault(sha, []).append((sort_key(parts), name, parts))

    def best_at(sha):
        found = sorted(by_sha.get(sha, []), key=lambda t: (t[0][3], t[0]))
        return (found[-1][1], found[-1][2]) if found else (None, None)

    stable = [(sort_key(parts), name) for name in tags
              if (parts := parse_version(name)) and not data["releases"].get(name, {}).get("prerelease")]
    if any(key[3] == 3 for key, _ in stable):
        stable = [item for item in stable if item[0][3] == 3]
    stable.sort()

    comment_match = COMMENT_VERSION_RE.match(comment or "")
    comment_parts = parse_version(comment_match[1]) if comment_match else None

    if SHA_RE.match(ref):
        kind, sha = "sha", ref
        version, parts = best_at(sha)
        if comment_parts is None:
            verified = None
        else:
            verified = any(p[: len(comment_parts)] == comment_parts for _, _, p in by_sha.get(sha, []))
        entry["comment_matches_sha"] = verified
        branch = (comment or "").split(" ")[0]
        head = resolve_ref(repo, branch) if version is None and re.match(r"^[\w./-]+$", branch) and not comment_parts else None
        if head:
            entry["tracks_branch"] = branch
            entry["target"] = {"tag": branch, "sha": sha if keep else head, "published_at": None, "age_days": None}
        elif version is None:
            entry["notes"].append("SHA matches no version tag in this repository; it may be an untagged or fork commit")
        elif verified is False:
            entry["notes"].append(f"comment says {comment_match[1]} but the SHA is {version}")
    elif ref in tags:
        kind, sha = "tag", tags[ref]
        version, parts = best_at(sha)
        if version is None:
            version, parts = ref, parse_version(ref)
    else:
        kind, sha, version, parts = "branch", None, None, None
        entry["branch_head"] = resolve_ref(repo, ref)
        entry["notes"].append("ref is not a tag or full SHA; treated as a branch")
    entry.update(kind=kind, current_version=version)

    newest = stable[-1][1] if stable else None
    entry["latest"] = release_info(newest, tags[newest], data, now) if newest else None

    def old_enough(name):
        age = release_info(name, tags[name], data, now)["age_days"]
        return age is None or age >= min_age

    stable = [item for item in stable if old_enough(item[1])]
    latest = stable[-1][1] if stable else None
    if newest and newest != latest:
        entry["notes"].append(f"{newest} is under {min_age} days old and was held back by --min-age")
    in_major = None
    hint = parts or comment_parts
    if hint:
        same = [name for key, name in stable if key[0] == hint[0]]
        in_major = same[-1] if same else None
    entry["latest_in_major"] = release_info(in_major, tags[in_major], data, now) if in_major else None
    entry["major_update_available"] = bool(latest and hint and parse_version(latest)[0] > hint[0])

    target = None
    if pin and pin not in tags:
        pinned_sha = resolve_ref(repo, pin)
        if not pinned_sha:
            return {**entry, "status": "unresolved", "notes": entry["notes"] + [f"--pin ref {pin} not found"]}
        entry["target"] = {"tag": pin, "sha": pinned_sha, "published_at": None, "age_days": None}
    elif pin:
        target = pin
    elif bump and latest:
        target = latest
    elif kind == "branch" or (kind == "sha" and version is None):
        target = None
    elif not keep and parts and in_major and sort_key(parse_version(in_major)) >= sort_key(parts):
        target = in_major
    else:
        target = version

    if target:
        entry["target"] = release_info(target, tags[target], data, now)
    if not entry.get("target"):
        entry["status"] = "branch" if kind == "branch" else "unverified"
        entry["target"] = None
        return entry
    comment_exact = comment is not None and comment.split(" ")[0] == entry["target"]["tag"]
    if kind == "sha" and sha == entry["target"]["sha"]:
        entry["status"] = "ok" if comment_exact else "fix-comment"
    elif sha == entry["target"]["sha"]:
        entry["status"] = "pin"
    else:
        entry["status"] = "update"
    return entry


def rewrite(line, match, action, target):
    newline = line[len(line.rstrip("\r\n")):]
    comment = match["comment"] or ""
    rest = "" if comment.split(" ")[0] == target["tag"] else comment
    rest = COMMENT_VERSION_RE.sub("", rest, count=1).strip()
    tail = f" # {target['tag']}" + (f" {rest}" if rest else "")
    return f"{match['prefix']}{match['quote']}{action}@{target['sha']}{match['quote']}{tail}{newline}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*",
                    help="files or directories to scan instead of the default workflow locations")
    ap.add_argument("--root", default=".", help="repository root (default: current directory)")
    ap.add_argument("--write", action="store_true", help="apply the pins in place")
    ap.add_argument("--bump", action="append", default=[], metavar="OWNER/REPO",
                    help="move this action to its latest release even across a major version (repeatable)")
    ap.add_argument("--bump-all", action="store_true", help="move every action to its latest release")
    ap.add_argument("--pin", action="append", default=[], metavar="OWNER/REPO=REF",
                    help="pin this action to an exact tag, or to the current head of a branch (repeatable)")
    ap.add_argument("--keep-versions", action="store_true",
                    help="pin each action at the version it already uses instead of the newest release in its major")
    ap.add_argument("--skip", action="append", default=[], metavar="OWNER/REPO",
                    help="leave this action untouched (repeatable)")
    ap.add_argument("--min-age", type=int, default=3, metavar="DAYS",
                    help="do not move to a release published fewer than DAYS days ago (default: 3; 0 disables)")
    ap.add_argument("--only", action="append", default=[], metavar="OWNER/REPO",
                    help="limit the run to these actions (repeatable)")
    args = ap.parse_args()

    if not shutil.which("gh"):
        sys.exit("gh CLI not found; install and authenticate it, or resolve tags with git ls-remote")
    pins = dict(item.split("=", 1) for item in args.pin)
    root = Path(args.root).resolve()
    files = discover(root, args.paths)
    refs, skipped = scan(files, root)
    for r in [r for r in refs if r["repo"] in args.skip]:
        skipped.append({"uses": f"{r['action']}@{r['ref']}", "location": r["location"], "reason": "--skip"})
    refs = [r for r in refs if r["repo"] not in args.skip]
    if args.only:
        refs = [r for r in refs if r["repo"] in args.only]

    repos = sorted({r["repo"] for r in refs})
    with ThreadPoolExecutor(max_workers=8) as pool:
        data = dict(zip(repos, pool.map(fetch_repo, repos)))

    now = dt.datetime.now(dt.timezone.utc)
    report, grouped = [], {}
    for r in refs:
        grouped.setdefault((r["action"], r["ref"], r["comment"]), []).append(r)
    changes, edited = [], {}
    for (action, ref, comment), group in sorted(grouped.items(), key=lambda kv: kv[0][:2]):
        repo = group[0]["repo"]
        entry = analyse(action, repo, ref, comment, data[repo], now,
                        args.bump_all or repo in args.bump, pins.get(repo), args.keep_versions, args.min_age)
        entry["locations"] = [r["location"] for r in group]
        report.append(entry)
        if not args.write or entry["status"] not in ("pin", "update", "fix-comment"):
            continue
        for r in group:
            lines = edited.setdefault(r["path"], read_lines(r["path"]))
            before = lines[r["index"]]
            after = rewrite(before, r["match"], action, entry["target"])
            if after != before:
                lines[r["index"]] = after
                changes.append({"location": r["location"], "before": before.strip(), "after": after.strip()})
    for path, lines in edited.items():
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write("".join(lines))

    result = {"files_scanned": len(files),
              "lockfile": (root / ".github/workflows/actions.lock").is_file(),
              "actions": report, "skipped": skipped}
    if args.write:
        result["changes"] = changes
    json.dump(result, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
