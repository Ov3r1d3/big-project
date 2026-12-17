---
name: big-project
description: Runs a big project so nothing gets lost - one plan file that holds every status, a tracker page the owner can open anywhere, a list of the owner's answers that beats every older document, and several agents or sessions that each own their own files. Can also run on a schedule, picking up the next piece by itself and writing down what it needs from the owner. Use it when someone starts something that will take many sessions (an app, a game, a site, a launch), asks for a roadmap, a tracker, phases or "one place that tracks everything", wants work split between agents or sessions, says "carry on with the project" or "work on this every night", asks what is waiting on them, or asks whether anything was missed or forgotten.
---

# Big project

A project that takes weeks outlives every conversation. **The files are the memory, not the chat.** This skill gives the
project a small set of files, one script that keeps them honest, and a way of working that any new session can pick up cold.

Everything lives in `project/` inside the owner's repository:

| File | What it is | Who writes it |
|---|---|---|
| `plan.json` | Phases, pieces of work, requests, questions, decisions, log. **The only place a status is kept** | `tracker.py` commands |
| `history.jsonl` | Everything that happened, one line each: when, who, what, for which piece. Only ever added to | `tracker.py`, by itself |
| `tracker.html` | The page the owner looks at: all of the above, searchable | made by `tracker.py` |
| `ANSWERS.md` | Every answer the owner gave, and every decision made for them. The owner's win over any older document | made by `tracker.py` |
| `START.md` | What a new session reads first: how to work here, who decides what | the lead, rarely |
| `NOW.md` | Where the last session stopped, in ten lines | the lead, every session |
| `PLAN.md` | The written plan: what this is, why, phase by phase | the lead |
| `SESSIONS.md` | Which session or agent owns which files, and how work gets in | the lead |

Run `python project/tracker.py --help` for the commands. Use them rather than editing `plan.json` by hand: they give out
ids and dates, refuse a broken file, and rebuild the page and the answers each time.

## Which of these is it?

- **No `project/plan.json` yet:** [start the project](#start-a-project).
- **It exists and the owner wants work done:** [carry on](#carry-on).
- **"Did we miss anything?"** [Look for what slipped](#look-for-what-slipped).
- **Several big jobs at once, or the owner wants to follow them apart:** read `references/working-in-parallel.md`.
- **"Work on it every night", "keep going by itself", or this run was started by a schedule:** read
  `references/scheduled-runs.md`.

## Start a project

1. **Collect what is already known.** The owner's messages, existing documents, the code. Ask only what you cannot find
   and what would change the plan. One question at a time, the rest as proposals they can correct.
2. **Set up the files:** `python <this skill>/scripts/setup.py <project folder> --title "..." --goal "..."`. It never
   overwrites.
3. **Record every request first, in the owner's own words**, one `request` each, before planning anything. A request that
   was summarised away cannot be checked later. What they want kept true all the time ("no accounts", "always in Greek") is
   a `rule`, not a piece of work. Many at once: write the commands in a file, one per line, and run `batch`.
4. **Write the phases** (`phase`), each with an exit list somebody could check without you. Plan the first phase in
   detail (`item`, tied to its requests with `--for`, ordered with `--needs`). Give later phases a few large items; they
   get their own planning when they begin. Order work so the riskiest unknown is met early. If the owner wants to see the
   plan before anything is built, put it on `hold "waiting for your go on the plan"`. Nothing new starts, scheduled runs
   included, until they say so and you run `go`.
5. **Write `PLAN.md`, `NOW.md`, and adjust `START.md`**: how this project is built, tested and shipped, and which
   decisions the owner wants to keep. The template has sensible defaults.
6. **Make it findable.** With the owner's yes, run setup again with `--claude-md`: it adds a short note to the project's
   `CLAUDE.md`. Without it a new session does not know any of this exists.
7. **Show the page.** If you have a tool that puts a page online privately (artifacts), use it and keep the address with
   `set meta page=<address>`, so later sessions update the same page. Otherwise give the path to `tracker.html`.
8. Run `check`: every request should be carried by something. Then end as in [Ending](#ending).

## Carry on

1. Read `START.md`, then `NOW.md`, then run `show`. Search `ANSWERS.md` before following any older page. Where `NOW.md` and
   the plan disagree, the plan is right. If scheduled runs left work on a `nightly` branch, look at it and bring it in first:
   until then the plan you are reading is older than theirs.
2. Pick pieces that do not need each other's results. Say in a few lines what you will do. Start.
3. `take` a piece before working on it. Do it. **It is done only when something shows it works:** a test that ran, a
   picture you looked at, a commit, the owner's word. That goes in `proof`, and the script refuses `done` without it.
4. New work you find on the way becomes an item, not a detour.

**When the owner says something,** in the same turn:

- A wish or a complaint becomes a `request` in their words, with the item that carries it. A lasting rule becomes a `rule`.
- "Stop" or "wait" becomes `hold`. "Go" becomes `go`.
- An answer becomes `answer Q-.. "..." --items P..`. The item matters as much as the answer. An approved idea that never
  became work is the commonest way things get lost, so the script asks for one or for the reason there is none.
- If it contradicts a document, correct the document now. Old pages keep steering later sessions long after the owner
  changed their mind.

**When you need the owner,** use `ask` for a yes or no with your recommendation, or `ask --step` for something only they
can do (an account, a payment, a signature). Block only the pieces that truly depend on it and carry on with the rest: a
question about one song should not stop all the music.

Decide the small things yourself and write them down with `decide`, so they can be overruled. `START.md` says which decisions
belong to the owner.

## Leave a trail

The owner should be able to open the page weeks later and see every decision and every action, without asking. Most of it
writes itself: each command leaves a line in `history.jsonl`, and commits are read from git. Two things depend on you:

- **What leaves no commit:** `did "..." --for P1-01`. A test run and its result, something published or sent, a setting
  changed, an agent or session started, an idea tried and dropped and why. One line each, when it happens. Not every file
  you opened. Workers and scheduled runs use it too; it touches only the history, so it never collides with the plan.
  The page shows it after the next command, or after `build`.
- **What you chose:** `decide "the question" "what, why, and what else was possible" --for P1-01`. If somebody could later
  ask "why is it like this?", it belongs here.

Put the piece's id in commit messages (`Add the list page (P1-01)`), and say who you are with `--as "Name"`. On the page,
pressing an id shows its whole story; here, `history --for P1-01` does.

## Look for what slipped

Run `check`, then do what a script cannot:

1. Read the owner's messages again, as far back as you can reach, and their answers. Compare each with the item list.
2. Compare each thing marked `done` with the real thing, not with the note about it.
3. Search the documents for rules the owner has since overturned.

Put every miss into the plan at once, then tell the owner plainly what was missed, why, and where it is now.

## Ending

Before any session stops: statuses right, one `log` line about what is true now, `NOW.md` rewritten (where things stand,
what comes next, what would surprise the next reader), the page updated, work committed the way the project does it.

Then tell the owner, in plain words: what changed, what comes next, and what waits on them, with one question at most at
the end. Say what was not checked.

## Keep it light

The files serve the work. If a section stays empty, leave it empty. A job for one sitting does not need any of this: say
so and just do it.
