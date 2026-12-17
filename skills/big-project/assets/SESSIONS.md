# Who owns what

One writer per file. A change needed in somebody else's files: ask them or the lead.

| Session or agent | Job | May change | Pieces |
|---|---|---|---|
| Lead | plan, tracker, questions to the owner, clashes | `project/` | all |

## How work gets in

1. Own worktree, own branch, small commits.
2. At each finished piece: fetch, merge the main branch, run the checks, then bring it in the way `START.md` says.
3. Report to the lead: what changed, what was not checked, questions for the owner. Only the lead changes `plan.json`.
   Write what you did into the history as you go: `python project/tracker.py did "..." --for <piece> --as "<your name>"`.
