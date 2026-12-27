---
name: leaving-comments
description: How to write and post GitHub comments on the user's behalf, on issues and pull requests alike. Use this before posting any issue comment, PR comment, inline review comment, or reply to a person or bot, and before explaining why an issue is closed or a review thread is resolved or dismissed.
metadata:
  credits:
    source: t3dotgg/tstack
    author: Theo Browne
    license: MIT
    url: "https://github.com/t3dotgg/tstack"
---

# Leaving Comments

Comments go out from the user's account with no note saying an agent wrote them, so readers take every word as the user's own. Post only what the user asked for or what the current task needs, such as a reply to a review finding or an answer on an issue. Skip status updates that nobody asked for.

## Writing

One or two short sentences. Write like a busy engineer replying to a teammate: say the thing, point at the proof, stop.

- **Be specific.** Name the commit, `file:line`, test, or value. "Fixed the edge case" tells the reader nothing.
- **Say it once.** No preamble, recap of their comment, explanation of what the diff already shows, or closing offer.
- **No AI talk.** No thanks or praise ("Great catch", "Good point"), no "I've gone ahead and", no "robust", "comprehensive", or "ensures that", no emoji, headings, or bold. Use a list only for several separate items. No model names or signatures.
- **Don't be pedantic.** Comment only on what changes the outcome: bugs, security, data loss, real maintenance cost. Skip style nits, technically true caveats, and cases that cannot happen. When declining, give the one reason that settles it, not every reason.
- **Don't speak for the user.** No personal claims ("I tried this on my phone"), promises, or opinions they have not expressed. If you have not verified something, ask or say so in a few words. If someone asks whether an agent wrote the comment, leave that reply to the user.

| Situation | Comment |
| --- | --- |
| Fixed | Fixed in `a1b2c3d`, stops on 4xx now. |
| Declined | `userId` can't be null here, `requireAuth` rejects it first (`middleware/auth.ts:41`). |
| Out of scope | Out of scope here, the same bug is on `main`. |
| Reporting a bug | This drops the last page when `total` is a multiple of 50. Needs `<=`. |
| Can't reproduce | Can't reproduce on 2.3.1 with Node 22. Which version are you on? |
| Closing as duplicate | Duplicate of #412. |
| Closing as fixed | Fixed in #431, released in 2.4.0. |
| Asking | Is 30s enough? Exports can take 45s (`jobs/export.ts:17`). |

Too much: "Great catch! You're right that the retry logic could be more robust. I've updated it to handle 4xx responses gracefully and added comprehensive test coverage. Let me know if you have any other concerns!"

## Drafts for replies to humans

Some replies to a person need the user's approval, because a colleague will hold them to it. Show a draft before posting when the reply:

- declines or disputes what they asked for, including closing their issue as not planned
- answers a question about intent, priorities, or design that the code does not settle
- commits the user to something, such as a follow-up or a date
- responds to someone who is frustrated or has already pushed back once

Show their comment, the draft, and a link to the issue or thread, and send all pending drafts together. Post only what the user approves, with their edits. If nobody is watching, as in `full-send`, treat it as a blocker and ask instead of posting.

Post without a draft when the reply only states a fact, such as "Fixed in `a1b2c3d`", when it goes to a bot, or when the user already gave or approved the wording.

## Posting

1. Check the whole comment, including quotes and attachments, for secrets and private details.
2. On a PR, reply inside the existing review thread when there is one. On an issue, read the whole conversation first, so you do not repeat an answer or ask for details already given. Pass the body from a file so that backticks and blank lines survive the shell.
3. Confirm that GitHub returned a URL for the comment.
4. Close an issue only when the user asked for that or the task includes it. Resolve a review thread only after the reply is posted, and only when the finding is fixed or dismissed with a reason. Leave a human reviewer's thread open for them if they may still disagree.
