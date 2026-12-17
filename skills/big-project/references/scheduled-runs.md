# Runs on a schedule

Two parts: setting the schedule up with the owner, and what a run does when nobody is watching.

## Setting it up

Agree four things first, proposing defaults:

| What | Default |
|---|---|
| How often | Once a night. Each run uses the owner's allowance, so start low |
| How much per run | One piece of work |
| What it may touch | What `START.md` allows, and nothing that leaves the computer unless the owner already allowed it there |
| Where work goes | The branch `nightly`, in its own copy of the project, unless this project's rule is to push straight to the main one |

Write the answers into `START.md` under "Runs on a schedule". Then create the schedule with what is available:

- **Claude desktop app:** its scheduled tasks tool. Runs happen while the app is open and the computer is awake; a missed run
  starts when the app next opens. The owner picks the folder and the permission mode on the task's page. Without a mode
  that allows edits, a run stops at the first permission question, so tell them.
- **Claude Code on the web:** a cloud schedule, when the project is on GitHub and needs nothing from this computer.
- **This session only:** a recurring prompt (`/loop`). It ends with the session.
- **Anything else** (cron, Task Scheduler, CI): `claude -p "<the prompt>"` in the project folder.

Each run starts with no memory, so the prompt has to stand alone:

> Use the big-project skill to do one scheduled run in `<full path of the project>`. Read `project/START.md`, then follow
> the skill's `references/scheduled-runs.md`, "What a run does". Nobody is watching: never wait for an answer.

Try it once by hand before trusting the schedule, and tell the owner how to pause it: `hold` stops all new work, and the
schedule itself can be paused where it was made.

## What a run does

1. Work in a separate copy, so the owner's folder stays exactly as they left it. The first run makes it with
   `git worktree add .claude/worktrees/nightly -b nightly`; later runs go there and merge the main branch in first. If that
   merge conflicts, write it down for the owner and stop. Then read `START.md` and `NOW.md` there. Where `NOW.md` and the
   plan disagree, the plan and `ANSWERS.md` are right: the owner may have answered since.
2. Run `python project/tracker.py next --as "Schedule"`, and give every later command the same `--as`, so the history says who
   did what. It answers with one of these:

   | Answer | Do |
   |---|---|
   | `CARRY ON` | Finish that piece. Its note says where it stopped |
   | `START` | Begin that piece |
   | `PHASE` | Check the exit list against the real thing. If it holds, make the next phase current and plan it, and stop there |
   | `HOLD` | The owner has not said go. Stop. Never take the hold off yourself |
   | `BUSY` | Another run or session is working. Stop |
   | `NOTHING` | All that is left waits on the owner. Stop. Do not invent work |

3. `take` it, do it, check it as `START.md` asks. Keep pictures that prove something in `project/evidence/`. Opening a page
   on this computer to look at it is fine; that is not putting it online.
4. Write down everything the owner would otherwise have to guess:
   - something only they can do: `ask "..." --step --recommend "how, and how long" --blocks ...`
   - a choice that is theirs: `ask "..." --recommend "..." --blocks ...`
   - a choice you made: `decide "..." "what, why, and what else was possible" --for ...`
   - something you did that leaves no commit, such as a test run or a thing tried and dropped: `did "..." --for ...`
   - finished: `set <id> status=done proof="..."`; not finished: `set <id> note="where it stopped and what is next"`
5. `log` one line, rewrite `NOW.md`, commit, then **`release`**. The page rebuilds itself with every command; only an online
   copy needs updating, if `meta.page` in `plan.json` has an address. Release also when the run
   failed, or the next one finds the project busy for six hours.
6. Last message, five short lines at most: what was done and where it is, what waits on them, what the next run will do. Say
   what a question is about, not only its number.

**With nobody to ask, the limits are firmer.** No money, accounts, keys, messages to other people, public pages, deleting or
force-pushing, and no changes to the schedule itself. If a piece needs one of these, write it down as a step for the owner
and take the next piece. An old yes does not cover a new case.

**Stop when it is not working.** The same piece failing twice in a row becomes a question to the owner, with what was tried.
Three runs in a row with `NOTHING`, `HOLD` or `BUSY`: say so and suggest pausing the schedule.
