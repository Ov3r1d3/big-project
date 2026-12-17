# Several agents or sessions

## Which one

| | Use it for | What the owner sees |
|---|---|---|
| **Agent** (helper inside this session) | A piece whose result you need back: research, a draft, a review | Only what you report |
| **Session** | A big job of its own that runs for hours and ends in its own branch: the pictures, the server, the shop | A conversation they can open, read and steer |

Open a session only when the owner asked for separate ones or agreed to it. Two or three well-fed workers beat eight that
wait for each other: they all draw on the same allowance.

## What keeps it from falling apart

- **One writer per file.** Two workers on the same file will sooner or later destroy each other's work. Write who owns
  what in `SESSIONS.md`, by folder, before anyone starts. Shared files get small edits, merged the same day.
- **One lead.** Only the lead changes `plan.json`, asks the owner and settles clashes. Workers report; the lead records. What
  a worker did goes into the history at once, under its own name: `did "..." --for P1-01 --as "Pictures"`.
- **A brief stands alone.** The worker starts cold. Give it the goal and the reason, the files to read and the files it may
  change, what is already decided, how to check the result, and what done looks like.
- **The one who made it does not approve it.** A fresh agent reviews, or a test decides. A worker's report is a claim: look at
  the result before telling the owner it is done.
- **Own copy, own branch.** Each session works in its own git worktree and brings finished pieces in: fetch, merge the main
  branch, run the checks, push as this project does it. Never force-push.
- **One at a time for heavy tools** (an engine, a device, a long build). Use a lock file that names its holder, and never
  remove somebody else's.
- **A change of mind travels at once.** When the owner changes something, message every worker it touches before they push,
  then correct the documents.

## A brief that works

```
Goal and why:      ...
Read first:        project/START.md, project/ANSWERS.md, ...
You may change:    ...      (anything else: ask the lead)
Already decided:   ...
Done means:        ...      and how to show it
Report back:       what changed, what was not checked, questions for the owner
```
