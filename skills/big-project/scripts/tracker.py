#!/usr/bin/env python3
"""The project tracker: one data file, one page, one list of the owner's answers.

    python project/tracker.py show                      what is running, what waits on the owner, what is next
    python project/tracker.py check                     find what slipped: asks and answers nobody is building, stale work
    python project/tracker.py build                     write tracker.html and ANSWERS.md from plan.json

    python project/tracker.py phase "Name" --goal "..." --exit "..." [--exit "..."]
    python project/tracker.py now P2                    make P2 the current phase
    python project/tracker.py request "the owner's words" [--items P1-01,P1-02]
    python project/tracker.py rule "A standing rule of the owner's: no server, always in Greek, never at night ..."
    python project/tracker.py item "Title" --phase P1 [--who "Backend"] [--for R-01,Q-02] [--needs P1-01] [--note "..."]
    python project/tracker.py ask "Yes or no question?" --recommend "Yes, because ..." [--blocks P1-03]
    python project/tracker.py ask "Create the store account" --step --recommend "how, and how long it takes" [--blocks P1-03]
    python project/tracker.py answer Q-01 "The owner's answer" (--items P1-04 | --no-work "why nothing needs building")
    python project/tracker.py decide "Question" "What was decided, why, and what else was possible" [--for P1-01]
    python project/tracker.py did "What you did, and how it went" [--for P1-01]
    python project/tracker.py history [--for P1-01] [--days 7]      everything that happened, newest last
    python project/tracker.py set P1-01 status=doing [note="..."] [who="..."]
    python project/tracker.py set P1-01 status=done proof="what shows it works"
    python project/tracker.py log "What is true now that was not before"

    python project/tracker.py hold "why"                no new piece may start until the owner says go
    python project/tracker.py go                        take the hold off
    python project/tracker.py batch commands.txt        many commands at once, one per line, saved together or not at all

    python project/tracker.py next --as "Schedule"      the one piece to carry on with or start, or why there is none
    python project/tracker.py take P1-01 --as "Schedule"     mark it as yours, so a second run leaves it alone
    python project/tracker.py release                   give it back at the end of the run, finished or not

plan.json, beside this file, is the only place a status is kept. Every command that changes it also writes a line in
history.jsonl and rebuilds the page and the answers. Commits are read from git and need no line. Say who you are with
--as "Name" on any command, or once with the environment variable BIG_PROJECT_AS. Python 3.8 or later, no other packages.
"""
import argparse
import datetime
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

import tracker_page

HERE = Path(__file__).resolve().parent
SRC, PAGE, ANSWERS, HISTORY = HERE / "plan.json", HERE / "tracker.html", HERE / "ANSWERS.md", HERE / "history.jsonl"
STATUS = tracker_page.STATUS
GROUPS = ("rules", "phases", "requests", "items", "questions", "decisions", "log")
STALE_DAYS = 7
QUIET_DAYS = 2    # after this many days without a note, another run may carry on with somebody's unfinished piece
LOCK_HOURS = 6    # a run that died without releasing stops blocking the next one after this long


class Problem(Exception):
    """Something the person running the command has to fix. Shown as one line."""


def today():
    return datetime.date.today().isoformat()


def split(value):
    return [x.strip() for x in (value or "").split(",") if x.strip()]


# ---------------------------------------------------------------- the data file

def load():
    if not SRC.exists():
        raise Problem(f"no plan.json beside {Path(__file__).name}; set the project up first")
    try:
        d = json.loads(SRC.read_text(encoding="utf-8"))
        d.setdefault("rules", [])    # plans made before rules existed
        return d
    except json.JSONDecodeError as e:
        raise Problem(f"plan.json is not valid JSON: {e}")


def dump(d):
    """One row per line, so a change shows as one line in git and two people rarely collide."""
    row = lambda x: json.dumps(x, ensure_ascii=False)
    out = ["{", '  "meta": {', ",\n".join(f"    {row(k)}: {row(v)}" for k, v in d["meta"].items()), "  },"]
    for i, g in enumerate(GROUPS):
        rows = ",\n".join("    " + row(r) for r in d[g])
        out.append(f'  "{g}": [' + (f"\n{rows}\n  " if rows else "") + "]" + ("," if i < len(GROUPS) - 1 else ""))
    return "\n".join(out + ["}"]) + "\n"


def index(d):
    return {r["id"]: r for g in GROUPS if g != "log" for r in d[g]}


def problems(d):
    """What is broken in the file itself. Empty means it can be saved."""
    out = [f"missing '{k}'" for k in ("meta",) + GROUPS if k not in d]
    if out:
        return out
    seen = set()
    for g in GROUPS[:-1]:
        for r in d[g]:
            if not r.get("id") or r["id"] in seen:
                out.append(f"{g}: missing or repeated id {r.get('id')!r}")
            seen.add(r.get("id"))
    phases = {p["id"] for p in d["phases"]}
    if d["phases"] and d["meta"].get("phase") not in phases:
        out.append(f"current phase {d['meta'].get('phase')!r} does not exist")
    for it in d["items"]:
        if it.get("phase") not in phases:
            out.append(f"{it['id']}: unknown phase {it.get('phase')!r}")
        if it.get("status") not in STATUS:
            out.append(f"{it['id']}: status must be one of {', '.join(STATUS)}")
        if it.get("status") == "done" and not it.get("proof"):
            out.append(f"{it['id']}: done needs proof=\"what shows it works\" (a test, a picture, a commit, the owner's word)")
    items = {it["id"] for it in d["items"]}
    for it in d["items"]:
        out += [f"{it['id']}: needs unknown item {n}" for n in it.get("needs", []) if n not in items]
    for r in d["requests"] + d["questions"] + d["decisions"]:
        out += [f"{r['id']}: names unknown item {i}" for i in r.get("items", []) if i not in items]
    for q in d["questions"]:
        if q.get("status") == "answered" and not (q.get("items") or q.get("no_work")):
            out.append(f"{q['id']}: an answer needs the items that carry it, or a reason why nothing needs building")
    return out


def save(d):
    bad = problems(d)
    if bad:
        raise Problem("nothing saved:\n  " + "\n  ".join(bad))
    SRC.write_text(dump(d), encoding="utf-8", newline="\n")
    flush()
    build(d)


def build(d):
    PAGE.write_text(tracker_page.render(d, history(d)), encoding="utf-8", newline="\n")
    ANSWERS.write_text(answers(d), encoding="utf-8", newline="\n")


def next_id(rows, prefix):
    used = [int(r["id"][len(prefix):]) for r in rows if r["id"].startswith(prefix) and r["id"][len(prefix):].isdigit()]
    return f"{prefix}{max(used, default=0) + 1:02d}"


# ---------------------------------------------------------------- everything that happened

NEW = []    # lines of this command, written only when the change itself was saved


def note(by, kind, text, about=()):
    NEW.append({"at": datetime.datetime.now().isoformat(timespec="minutes"), "by": by, "kind": kind, "about": list(about), "text": text})


def flush():
    if NEW:
        with HISTORY.open("a", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(n, ensure_ascii=False) + "\n" for n in NEW)
        NEW.clear()


def written():
    """The lines of history.jsonl. A damaged line (a merge gone wrong) is skipped, never fatal."""
    out = []
    for text in HISTORY.read_text(encoding="utf-8").splitlines() if HISTORY.exists() else []:
        try:
            out.append(json.loads(text))
        except json.JSONDecodeError:
            continue
    return out


def commits(since):
    """Every commit since the project was set up. A piece's id in the message ties the commit to the piece."""
    try:
        r = subprocess.run(["git", "-C", str(HERE), "log", "--no-merges", "-n", "3000", "--date=format-local:%Y-%m-%dT%H:%M", "--format=%h%x09%ad%x09%s%x09%b%x00"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError:
        return []
    out = []
    for row in r.stdout.split("\0") if r.returncode == 0 else []:
        part = row.strip("\n").split("\t", 3)
        if len(part) >= 3 and part[1] >= since:
            out.append({"at": part[1], "by": "", "kind": "commit", "about": sorted(set(re.findall(r"\b[A-Z]+\d*-\d{2,}\b", " ".join(part[2:])))), "text": part[2], "ref": part[0]})
    return out


def history(d):
    """Everything written down, the commits, and the log lines of a plan that is older than its history file."""
    rows = written()
    known = {n["text"] for n in rows}
    rows += [{"at": e["date"], "by": "", "kind": "log", "about": [], "text": e["text"]} for e in d["log"] if e["text"] not in known]
    since = min([n["at"] for n in rows] + [r["date"] for r in d["requests"]], default="")
    rows += commits(since) if since else []
    return sorted(rows, key=lambda n: n["at"])


# ---------------------------------------------------------------- what slipped

def age(date):
    try:
        return (datetime.date.today() - datetime.date.fromisoformat(date)).days
    except (TypeError, ValueError):
        return 0


def slips(d, days=STALE_DAYS):
    """Work that is not broken, only forgotten. Each line says what to look at."""
    items = {it["id"]: it for it in d["items"]}
    questions = {q["id"]: q for q in d["questions"]}
    out = []

    def carried(r):
        return [items[i] for i in r.get("items", []) if items[i]["status"] != "cut"]

    for r in d["requests"]:
        if not carried(r):
            out.append(f"{r['id']} was asked for and no live item carries it: {r['text'][:90]}")
    for q in d["questions"]:
        if q["status"] == "answered" and not q.get("no_work") and not carried(q):
            out.append(f"{q['id']} was answered and everything that carried it was cut: {q['q'][:90]}")
        if q["status"] == "open" and age(q.get("date")) >= days:
            out.append(f"{q['id']} has waited {age(q['date'])} days for an answer. Ask again, or go on without it: {q['q'][:90]}")
    for it in d["items"]:
        if it["status"] == "doing" and age(it.get("updated")) >= days:
            out.append(f"{it['id']} says in progress and nothing was noted for {age(it['updated'])} days: {it['title'][:90]}")
        if it["status"] == "waiting":
            on = [q for q in questions.values() if it["id"] in q.get("blocks", [])]
            if on and all(q["status"] == "answered" for q in on):
                out.append(f"{it['id']} still waits, but {', '.join(q['id'] for q in on)} was answered: {it['title'][:90]}")
            elif not on and not it.get("note"):
                out.append(f"{it['id']} waits and nothing says for what: {it['title'][:90]}")
    here = [it for it in d["items"] if it["phase"] == d["meta"].get("phase") and it["status"] != "cut"]
    start = HERE / "START.md"
    if start.exists() and "_fill in_" in start.read_text(encoding="utf-8"):
        out.append("START.md still has places marked _fill in_: how to build and test, and how work gets in")
    notes = written()
    silent = [c for c in commits(max(n["at"] for n in notes)) if c["at"] > max(n["at"] for n in notes)] if notes else []
    if len(silent) >= 5:
        out.append(f"{len(silent)} commits since anybody wrote anything down, the last one: {silent[0]['text'][:80]}")
    if here and all(it["status"] == "done" for it in here) and not d["meta"].get("hold"):
        out.append(f"every item of {d['meta']['phase']} is done; check its exit list and move to the next phase")
    return out


# ---------------------------------------------------------------- one run at a time

def lock_file():
    """In a git project the lock sits in the shared .git folder, so every worktree on this computer sees the same one."""
    try:
        r = subprocess.run(["git", "-C", str(HERE), "rev-parse", "--git-common-dir"], capture_output=True, text=True)
        if r.returncode == 0:
            return (HERE / r.stdout.strip()).resolve() / "big-project-run.json"
    except OSError:
        pass
    return HERE / ".run.json"


def lock():
    """The run that holds the project now, or None. A lock older than LOCK_HOURS belongs to a run that died."""
    try:
        held = json.loads(lock_file().read_text(encoding="utf-8"))
        hours = (datetime.datetime.now() - datetime.datetime.fromisoformat(held["since"])).total_seconds() / 3600
        return held if hours < LOCK_HOURS else None
    except (OSError, ValueError, KeyError):
        return None


def ready(d):
    """Items of the current phase that could start now: nothing they need is unfinished and no open question holds them."""
    done = {it["id"] for it in d["items"] if it["status"] in ("done", "cut")}
    held = {i for q in d["questions"] if q["status"] == "open" for i in q.get("blocks", [])}
    return [it for it in d["items"] if it["status"] == "todo" and it["phase"] == d["meta"].get("phase")
            and it["id"] not in held and all(n in done for n in it.get("needs", []))]


def pick(d, me):
    """What a run should do: carry on with its own piece, then with one somebody left, then start the next."""
    held = lock()
    if held and held["by"] != me:
        return f"BUSY     {held['by']} has been on {held['item']} since {held['since']}. Stop here; the next run will look again."
    doing = [it for it in d["items"] if it["status"] == "doing"]
    told = lambda it: f"{it['id']} {it['title']}" + (f" [{it['who']}]" if it.get("who") else "") + (f"\n         note: {it['note']}" if it.get("note") else "")
    mine = [it for it in doing if it.get("by") == me]
    left = [it for it in doing if it.get("by") != me and age(it.get("updated")) >= QUIET_DAYS]
    if d["meta"].get("hold"):
        return f"HOLD     the owner has not said go: {d['meta']['hold']}. Start nothing new."
    if mine or left:
        return "CARRY ON " + told((mine + left)[0])
    if ready(d):
        return "START    " + told(ready(d)[0])
    here = [it for it in d["items"] if it["phase"] == d["meta"].get("phase") and it["status"] not in ("done", "cut")]
    if not here:
        return f"PHASE    nothing is left in {d['meta'].get('phase') or 'the plan'}. Check its exit list, then plan the next phase."
    asks = [q["id"] for q in d["questions"] if q["status"] == "open"]
    return (f"NOTHING  {len(here)} pieces are left and none can start: {len([i for i in here if i['status'] == 'doing'])} in other hands, "
            f"the rest wait on {', '.join(asks) or 'work that is not finished'}.")


# ---------------------------------------------------------------- the owner's answers

def answers(d):
    rows = [q for q in d["questions"] if q["status"] == "answered" and q.get("kind") != "step"]
    rows.sort(key=lambda q: (q.get("answered", ""), q["id"]), reverse=True)
    out = ["# Answers and decisions", "",
           "Newest first. **An answer of the owner's here wins over any plan, design page or comment that says otherwise.** When you find",
           "one that disagrees, correct it in the same change. Made by `tracker.py` from `plan.json`; do not edit by hand.", ""]
    if d["rules"]:
        out += ["## Standing rules", ""] + [f"- **{r['id']}** ({r['date']}) {r['text']}" for r in d["rules"]] + ["", ""]
    out += ["## The owner's answers", ""]
    for q in rows:
        work = "Carried by " + ", ".join(q["items"]) if q.get("items") else "Nothing to build: " + q.get("no_work", "")
        out += [f"- **{q['id']}** ({q.get('answered', '')}) {q['q']}", f"  **Answer:** {q['answer']}", f"  {work}", ""]
    out += [] if rows else ["None yet.", ""]
    if d["decisions"]:
        out += ["## Decided for the owner, who can overrule any of these", ""]
        for x in reversed(d["decisions"]):
            about = f"  About {', '.join(x['items'])}" if x.get("items") else ""
            out += [f"- **{x['id']}** ({x['date']}, {x.get('by') or 'Lead'}) {x['q']}", f"  **Decided:** {x['answer']}"] + ([about] if about else []) + [""]
    return "\n".join(out)


# ---------------------------------------------------------------- commands

def link(d, ids, item_id):
    """Ties an item to the requests and answers it carries."""
    rows = {r["id"]: r for r in d["requests"] + d["questions"]}
    for i in ids:
        if i not in rows:
            raise Problem(f"{i} is not a request or a question")
        rows[i].setdefault("items", [])
        if item_id not in rows[i]["items"]:
            rows[i]["items"].append(item_id)


def run(a, parser):
    d = load()
    if a.cmd == "batch":
        said = []
        for n, text in enumerate(Path(a.file).read_text(encoding="utf-8").splitlines(), 1):
            if text.strip() and not text.lstrip().startswith("#"):
                try:
                    b = parser.parse_args(shlex.split(text))
                    if b.cmd not in CHANGES:
                        raise Problem(f"{b.cmd} does not belong in a batch")
                    said.append(change(d, b))
                except (Problem, ValueError, SystemExit) as e:
                    raise Problem(f"line {n}, nothing saved: {text.strip()[:80]}\n  {e}")
        save(d)
        return "\n".join(said)
    if a.cmd == "build":
        bad = problems(d)
        if bad:
            raise Problem("plan.json has problems:\n  " + "\n  ".join(bad))
        build(d)
        return f"wrote {PAGE.name} and {ANSWERS.name}"
    if a.cmd == "check":
        bad, lost = problems(d), slips(d, a.days) if not problems(d) else []
        print("\n".join(["BROKEN  " + x for x in bad] + ["SLIPPED " + x for x in lost]) or "Nothing slipped.")
        sys.exit(1 if bad else 0)
    if a.cmd == "show":
        cur = d["meta"].get("phase", "")
        rows = [f"{d['meta']['title']}: phase {cur or 'not set'}"]
        rows += [f"ON HOLD until the owner says go: {d['meta']['hold']}"] if d["meta"].get("hold") else []
        rows += ["\nStanding rules:"] + [f"  {r['id']} {r['text']}" for r in d["rules"]] if d["rules"] else []
        for name, some in (("In progress", [i for i in d["items"] if i["status"] == "doing"]),
                           ("Waiting for something", [i for i in d["items"] if i["status"] == "waiting"]),
                           ("Next", [i for i in d["items"] if i["status"] == "todo" and i["phase"] == cur][:8])):
            rows += [f"\n{name}:"] + [f"  {i['id']} {i['title']}" + (f" [{i['who']}]" if i.get("who") else "") for i in some] if some else []
        asks = [q for q in d["questions"] if q["status"] == "open"]
        rows += ["\nWaiting on the owner:"] + [f"  {q['id']} {q['q']}" for q in asks] if asks else []
        return "\n".join(rows)
    if a.cmd == "did":
        about = split(getattr(a, "for"))
        unknown = [i for i in about if i not in index(d)]
        if unknown:
            raise Problem(f"{', '.join(unknown)} does not exist")
        note(a.me, "did", a.text, about)
        flush()    # only the history: a worker on another branch can use this without touching the plan or the page
        return "noted"
    if a.cmd == "history":
        want, since = split(getattr(a, "for")), (datetime.date.today() - datetime.timedelta(days=a.days)).isoformat()
        return "\n".join(f"{n['at'].replace('T', ' ')}  {(n['by'] or n.get('ref', '')):<12} {n['kind']:<9} {n['text']}" for n in history(d)
                         if n["at"] >= since and (not want or set(want) & set(n["about"])))
    if a.cmd == "next":
        return pick(d, a.me)
    if a.cmd == "release":
        lock_file().unlink(missing_ok=True)
        return "released"
    said = change(d, a)
    save(d)
    held = lock()
    if held and index(d).get(held["item"], {}).get("status") in ("done", "cut"):
        lock_file().unlink(missing_ok=True)
        said += "; released"
    if a.cmd == "take":
        lock_file().write_text(json.dumps({"by": a.me, "item": a.id, "since": datetime.datetime.now().isoformat(timespec="seconds")}), encoding="utf-8")
    return said


CHANGES = ("phase", "now", "request", "rule", "item", "ask", "answer", "decide", "log", "set", "hold", "go")


def change(d, a):
    """One change to the plan in memory. Returns what to tell the person; the caller saves."""
    said = ""
    if a.cmd == "phase":
        pid = f"P{len(d['phases']) + 1}"
        d["phases"].append({"id": pid, "name": a.name, "goal": a.goal, "exit": a.exit or []})
        d["meta"].setdefault("phase", pid)
        d["meta"]["phase"] = d["meta"]["phase"] or pid
        said = pid
        note(a.me, "plan", f"Planned phase {pid}, {a.name}", [pid])
    elif a.cmd == "now":
        d["meta"]["phase"] = a.id
        said = f"current phase {a.id}"
        note(a.me, "plan", f"Moved on to phase {a.id}" + (f", {index(d)[a.id]['name']}" if a.id in index(d) else ""), [a.id])
    elif a.cmd == "request":
        rid = next_id(d["requests"], "R-")
        d["requests"].append({"id": rid, "text": a.text, "date": today(), "items": split(a.items)})
        said = rid
        note("Owner", "asked", a.text, [rid] + split(a.items))
    elif a.cmd == "item":
        iid = next_id(d["items"], a.phase + "-")
        d["items"].append({"id": iid, "phase": a.phase, "title": a.title, "status": "todo", "who": a.who, "by": "",
                           "needs": split(a.needs), "proof": "", "note": a.note, "updated": today()})
        link(d, split(getattr(a, "for")), iid)
        said = iid
        note(a.me, "plan", f"Added the piece: {a.title}", [iid] + split(getattr(a, "for")))
    elif a.cmd == "ask":
        qid = next_id(d["questions"], "Q-")
        blocks, items = split(a.blocks), {i["id"]: i for i in d["items"]}
        for i in blocks:
            if i not in items:
                raise Problem(f"{i} is not an item")
            items[i].update(status="waiting", updated=today())
        d["questions"].append({"id": qid, "kind": "step" if a.step else "question", "q": a.question, "recommend": a.recommend, "status": "open", "date": today(), "blocks": blocks, "items": []})
        said = qid
        note(a.me, "question", ("Only the owner can do this: " if a.step else "") + a.question, [qid] + blocks)
    elif a.cmd == "answer":
        q = next((x for x in d["questions"] if x["id"] == a.id), None)
        if not q:
            raise Problem(f"{a.id} is not a question")
        done = "a step of the owner's, now taken" if q.get("kind") == "step" and not a.items else ""
        q.update(status="answered", answer=a.text, answered=today(), no_work=a.no_work or done)
        q["items"] = sorted(set(q.get("items", []) + split(a.items)))
        held = {i for x in d["questions"] if x["status"] == "open" for i in x.get("blocks", [])}
        free = [i for i in d["items"] if i["status"] == "waiting" and i["id"] in q.get("blocks", []) and i["id"] not in held]
        for i in free:
            i.update(status="todo", updated=today())
        free = [i["id"] for i in free]
        note("Owner", "answered", f"{q['q']} {a.text}", [a.id] + sorted(set(q["items"] + q.get("blocks", []))))
        said = f"{a.id} answered" + (f"; now free to start: {', '.join(free)}" if free else "")
    elif a.cmd == "take":
        held, it = lock(), next((i for i in d["items"] if i["id"] == a.id), None)
        if held and held["by"] != a.me:
            raise Problem(f"{held['by']} has been on {held['item']} since {held['since']}")
        if not it or it["status"] not in ("todo", "doing"):
            raise Problem(f"{a.id} is not a piece that can be worked on now")
        it.update(status="doing", by=a.me, updated=today())
        said = f"{a.id} is yours"
        note(a.me, "work", f"Started: {it['title']}", [a.id])
    elif a.cmd == "rule":
        said = next_id(d["rules"], "O-")
        d["rules"].append({"id": said, "text": a.text, "date": today()})
        note("Owner", "asked", f"Standing rule: {a.text}", [said])
    elif a.cmd == "hold":
        d["meta"]["hold"] = a.text
        said = "on hold"
        note(a.me, "plan", f"Put new work on hold: {a.text}")
    elif a.cmd == "go":
        d["meta"]["hold"] = ""
        said = "the hold is off"
        note("Owner", "answered", "Go: new work may start again")
    elif a.cmd == "decide":
        did = next_id(d["decisions"], "L-")
        d["decisions"].append({"id": did, "q": a.question, "answer": a.text, "date": today(), "by": a.me, "items": split(getattr(a, "for"))})
        note(a.me, "decided", f"{a.question}: {a.text}", [did] + split(getattr(a, "for")))
        said = f"{did} noted: {a.question}"
    elif a.cmd == "log":
        d["log"].append({"date": today(), "text": a.text})
        said = "logged"
        note(a.me, "log", a.text)
    elif a.cmd == "set":
        row = d["meta"] if a.id == "meta" else index(d).get(a.id)
        if row is None:
            raise Problem(f"{a.id} does not exist")
        for pair in a.pairs:
            key, eq, value = pair.partition("=")
            if not eq or (a.id != "meta" and (key not in row or key == "id")):
                raise Problem(f"cannot set {pair!r}; {a.id} has: {', '.join(k for k in row if k != 'id')}")
            old, row[key] = row.get(key), split(value) if isinstance(row.get(key), list) else value
            if old != row[key]:
                name = row.get("title") or row.get("name") or row.get("q") or row.get("text") or "the project"
                told = f"{STATUS.get(old, old)} to {STATUS.get(value, value)}" if key == "status" else value or "emptied"
                note(a.me, "work" if key in ("status", "proof", "note") else "plan", f"{name}: {key} {told}", [] if a.id == "meta" else [a.id])
        if "updated" in row:
            row["updated"] = today()
        said = f"{a.id} saved"
    return said


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def command(name, *words, **options):
        c = sub.add_parser(name)
        c.add_argument("--as", dest="me", default=os.environ.get("BIG_PROJECT_AS", "Lead"))
        for w in words:
            c.add_argument(w)
        for o, default in options.items():
            kind = {"action": "append"} if default is list else {"action": "store_true"} if default is bool else {"type": type(default), "default": default}
            c.add_argument("--" + o.replace("_", "-"), **kind)
        return c

    for name in ("show", "build", "go", "next", "release"):
        command(name)
    for name in ("rule", "hold", "log"):
        command(name, "text")
    command("check", days=STALE_DAYS)
    command("batch", "file")
    command("phase", "name", goal="", exit=list)
    command("now", "id")
    command("take", "id")
    command("request", "text", items="")
    command("item", "title", phase="", who="", needs="", note="", **{"for": ""})
    command("ask", "question", recommend="", blocks="", step=bool)
    command("answer", "id", "text", items="", no_work="")
    command("decide", "question", "text", **{"for": ""})
    command("did", "text", **{"for": ""})
    command("history", days=36500, **{"for": ""})
    command("set", "id").add_argument("pairs", nargs="+")
    try:
        print(run(p.parse_args(), p) or "")
    except Problem as e:
        print(f"ERROR {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
