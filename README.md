# big-project

A Claude skill for projects that take weeks. It keeps the plan, your wishes, your answers and the state of the work in files
inside your project, so any new session can carry on where the last one stopped.

![The tracker page of a small example project: a landscape that is coloured in as far as the work is done, with the questions for the owner below it](docs/tracker.png)

You get:

- **One plan file** that holds every status: phases, pieces of work, what you asked for, questions, decisions, a log.
- **A tracker page** to look at: a landscape that gets its colour piece by piece as work is finished, then what is running
  and what waits on you.
- **The whole story:** every decision, answer, action and commit, with who, when and for which piece. Searchable; press any
  id to see everything that happened to it.
- **Your answers on record.** They win over every older document, and an answer is refused until it names the work that
  carries it out.
- **A check for what slipped:** requests nobody is building, answers nobody followed, work that went quiet.
- **Several agents or sessions at once,** each owning its own files.
- **Runs on a schedule:** each run carries on with unfinished work or takes the next piece, then writes down what it
  decided and what it needs from you. It never waits for an answer, and two runs never work at the same time.

## Install

In Claude Code:

```
/plugin marketplace add Ov3r1d3/big-project
/plugin install big-project@big-project
```

Or copy `skills/big-project` into `~/.claude/skills/` (every project) or into a project's `.claude/skills/`.

It needs Python 3.8 or later and nothing else.

## Use

Say it in your own words, for example:

- "Set this up as a big project with phases and a tracker."
- "Carry on with the project."
- "Did we miss anything I asked for?"
- "Split the big jobs into separate sessions."
- "Work on this every night and write down what you need from me."

## What it puts in your project

A `project/` folder: `plan.json` (the only place a status is kept), `history.jsonl` (everything that happened),
`tracker.html`, `ANSWERS.md`, `START.md`, `NOW.md`, `PLAN.md`, `SESSIONS.md` and the scripts `tracker.py` and
`tracker_page.py`. They stay useful without the skill installed.

## Tests

```
python -m unittest discover -s tests
```

## Where it comes from

It grew out of building a game with many Claude sessions over several weeks, on top of
[Claude Code Game Studios](https://github.com/Donchitos/Claude-Code-Game-Studios), whose session checkpoint and specialist
agents gave the first push. The files here are new. MIT licence.
