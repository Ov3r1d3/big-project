"""Draws tracker.html from the plan and its history. Used by tracker.py; nothing here changes the plan.

The picture at the top is the project itself: it is cut into one strip per piece of work, phase by phase, and each strip
gets its colour when its piece is done.
"""
import html

STATUS = {"todo": "Not started", "doing": "In progress", "waiting": "Waiting", "done": "Done", "cut": "Cut"}
KINDS = {"asked": ("You asked", "say"), "answered": ("You answered", "say"), "decided": ("Decided", "say"), "question": ("Question", "say"),
         "did": ("Did", "work"), "work": ("Work", "work"), "log": ("News", "work"), "plan": ("Plan", "plan"), "commit": ("Saved", "commit")}
FILTERS = (("", "Everything"), ("say", "Decisions and answers"), ("work", "Work"), ("plan", "Plan changes"), ("commit", "Saved versions"))
DAYS_OPEN = 2


def esc(v):
    return html.escape(str(v), quote=True)


def chip(s):
    return f'<span class="chip {s}">{STATUS[s]}</span>'


def tag(rid):
    """An id that can be pressed to see everything that happened to it."""
    return f'<button class="id" data-id="{esc(rid)}" title="Show everything about {esc(rid)}">{esc(rid)}</button>'


def line(rid, title, extra=(), state=None):
    meta = "".join(f"<small>{esc(x)}</small>" for x in extra if x)
    return f'<li><div><p>{esc(title)}</p>{meta}</div><span class="end">{chip(state) if state else ""}{tag(rid) if rid else ""}</span></li>'


def rows(lines, empty=""):
    return f'<ul>{"".join(lines)}</ul>' if lines else f'<p class="soft">{esc(empty)}</p>' if empty else ""


def newest(lines, n=8):
    """The first few, and the rest behind one press: nothing is dropped."""
    rest = f'<details class="more"><summary>{len(lines) - n} older</summary>{rows(lines[n:])}</details>' if len(lines) > n else ""
    return rows(lines[:n]) + rest


def short(text, n=170):
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + "…"


def section(sid, title, body, note="", band=""):
    return (f'<section id="{sid}" class="band {band}"><div class="in"><h2>{esc(title)}</h2>' + (f'<p class="soft">{esc(note)}</p>' if note else "") + body + "</div></section>") if body else ""


def titles(ids, items):
    return "; ".join(items[i]["title"] for i in ids if i in items)


def carried_state(r, items):
    live = [items[i]["status"] for i in r.get("items", []) if items[i]["status"] != "cut"]
    if not live:
        return "todo"
    return "done" if all(s == "done" for s in live) else "doing" if any(s in ("doing", "done") for s in live) else "todo"


# ---------------------------------------------------------------- the picture

TREE = '<path d="M0 0 15 32H8L20 62H4v10h-8V62h-16L-8 32h-7z" transform="translate({} {}) scale({})"/>'
SCENE = ('<symbol id="scene" viewBox="0 0 1200 420" preserveAspectRatio="xMidYMax slice">'
         '<g style="fill:var(--sun)"><circle cx="455" cy="160" r="96" opacity=".22"/><circle cx="455" cy="160" r="60"/></g>'
         '<path style="fill:var(--cloud)" d="M600 92h150a16 16 0 0 0 0-32h-22a34 34 0 0 0-62-8 26 26 0 0 0-40 10h-26a15 15 0 0 0 0 30zM170 78h92a11 11 0 0 0 0-22h-14a22 22 0 0 0-40-4 17 17 0 0 0-26 6h-12a10 10 0 0 0 0 20z"/>'
         '<path style="fill:var(--h1)" d="M0 238 88 176l66 44 136-108 84 92 62 40 96-30 84 42 130-62 74-66 60-28 82 86 84-40 154 66v210H0z"/>'
         '<path style="fill:var(--h1d)" d="M290 112 206 180l-52 40 100 46 22-52-20-34zM880 100l18 58-20 32 34 64 140-40-90-28z"/>'
         '<path style="fill:var(--flag)" d="M877 46h4v56h-4zM881 48l38 12-38 13z"/>'
         '<path style="fill:var(--h2)" d="M0 268c130-52 250-34 372-2s236 44 388-4 300-42 440-6v164H0z"/>'
         '<path style="fill:var(--lake)" d="M196 322c90-22 300-28 402-8-30 34-320 44-402 8z"/>'
         '<path style="fill:var(--sun)" opacity=".8" d="M418 310h76l-8 4h-60zM404 320h98l-12 4h-72zM426 330h56l-8 4h-40z"/>'
         '<path style="fill:var(--h4)" d="M1200 284c-120-10-250 34-380 72-96 28-170 52-220 64h600z"/>'
         '<path style="fill:var(--h3)" d="M0 300c120-14 250 22 400 70 90 28 170 44 220 50H0z"/>'
         '<path style="fill:var(--road)" d="M556 420c70-34 226-30 214-58-8-18-96-14-84-32 10-14 96-10 124-30 18-14 34-30 48-52l5 1c-8 26-22 44-40 58-24 18-92 16-92 26 0 12 96 6 104 34 10 34-110 30-146 53z"/>'
         '<g style="fill:var(--tree)">' + "".join(TREE.format(*t) for t in ((70, 262, 1.15), (118, 284, .9), (28, 290, 1), (300, 312, .85), (338, 330, .7), (262, 322, .7),
                                                                       (960, 268, 1.1), (1004, 252, 1.3), (1058, 270, 1), (900, 300, .75), (1130, 250, 1.2))) + "</g></symbol>")


def picture(d, items):
    """The scene twice: pale underneath, coloured on top, and a mask that opens the top one for every piece that is done."""
    phases, stops, pins, labels, now = d["phases"], [], [], [], None
    wide = 100 / max(len(phases), 1)
    for n, p in enumerate(phases):
        mine = [it for it in d["items"] if it["phase"] == p["id"] and it["status"] != "cut"]
        for k, it in enumerate(mine or [{"status": "todo"}]):
            a, b = (n + k / max(len(mine), 1)) * wide, (n + (k + 1) / max(len(mine), 1)) * wide
            alpha = {"done": "#000", "doing": "#0007"}.get(it["status"], "#0000")
            stops.append(f"{alpha} {a:.2f}% {b:.2f}%")
            if p["id"] == d["meta"].get("phase") and it["status"] != "done" and now is None:
                now = a + (b - a) / 2
        if p["id"] == d["meta"].get("phase"):
            at = now if now is not None else (n + 1) * wide
            pins.append(f'<b class="pin{" left" if at > 55 else ""}" style="left:{at:.2f}%"><span>Now: {esc(p["name"])}</span></b>')
        done = sum(it["status"] == "done" for it in mine)
        labels.append(f'<a href="#{esc(p["id"])}"{" class=now" if p["id"] == d["meta"].get("phase") else ""} title="{esc(p["name"])}: {done} of {len(mine)} done">'
                      f'<b>{esc(p["id"])}</b><span>{esc(p["name"])}</span><small>{done} of {len(mine)}</small></a>')
    done, live = sum(i["status"] == "done" for i in items.values()), sum(i["status"] != "cut" for i in items.values())
    mask = f"linear-gradient(90deg,{','.join(stops)})" if stops else "linear-gradient(#0000,#0000)"
    lines = "".join(f'<i style="left:{n * wide:.2f}%"></i>' for n in range(1, len(phases)))
    return (f'<svg width="0" height="0" style="position:absolute" aria-hidden="true">{SCENE}</svg>'
            f'<div class="scene" role="img" aria-label="A landscape that gets its colour piece by piece: {done} of {live} pieces are done">'
            f'<div class="pale"><svg><use href="#scene"/></svg></div><div class="full" style="-webkit-mask-image:{mask};mask-image:{mask}"><svg><use href="#scene"/></svg></div>{lines}{"".join(pins)}</div>'
            + (f'<nav class="stops" style="--n:{len(phases)}" aria-label="Phases">{"".join(labels)}</nav>' if labels else ""))


# ---------------------------------------------------------------- everything that happened

def day_name(date):
    import datetime
    try:
        t = datetime.date.fromisoformat(date)
        return f"{t:%A} {t.day} {t:%B %Y}"
    except ValueError:
        return date


def happened(history, names):
    days = {}
    for n in reversed(history):
        days.setdefault(n["at"][:10], []).append(n)
    out = []
    for k, (date, some) in enumerate(days.items()):
        lines = []
        for n in sorted(some, key=lambda n: len(n["at"]) > 10):    # what has a day and no hour comes first
            word, group = KINDS.get(n["kind"], (n["kind"], "work"))
            about = [i for i in n.get("about", []) if i in names]
            other = "; ".join(names[i] for i in about if names[i] and names[i] not in n["text"] and n["kind"] in ("did", "commit", "decided", "question"))
            who = n.get("by") or n.get("ref", "")
            lines.append(f'<li data-k="{group}"><time>{esc(n["at"][11:16])}</time><div><p><b class="k {group}">{esc(word)}</b> {esc(n["text"])}</p>'
                         f'<small>{esc(who if who != "Owner" else "you")}{", for: " + esc(other) if other else ""}</small></div><span class="end">{"".join(tag(i) for i in about)}</span></li>')
        out.append(f'<details class="day"{" open" if k < DAYS_OPEN else ""}><summary>{esc(day_name(date))} <small>{len(some)}</small></summary><ul>{"".join(lines)}</ul></details>')
    if not out:
        return ""
    groups = {KINDS.get(n["kind"], ("", "work"))[1] for n in history}
    keys = "".join(f'<button class="f" data-f="{f}" aria-pressed="{"false" if f else "true"}">{esc(t)}</button>' for f, t in FILTERS if not f or f in groups)
    return f'<div class="tools"><input id="find" type="search" placeholder="Search, or press any number like P1-01" aria-label="Search the history">{keys}</div><div id="days">{"".join(out)}</div><p id="none" class="soft" hidden>Nothing matches.</p>'


# ---------------------------------------------------------------- the whole page

def render(d, history, extra=()):
    """extra: more sections for a project that needs them, as (id, title, html)."""
    meta, items = d["meta"], {it["id"]: it for it in d["items"]}
    names = {**{p["id"]: p["name"] for p in d["phases"]}, **{i: it["title"] for i, it in items.items()}, **{r["id"]: "" for g in ("rules", "requests", "questions", "decisions") for r in d[g]}}
    live = [it for it in d["items"] if it["status"] != "cut"]
    done = [it for it in live if it["status"] == "done"]
    asks = [q for q in d["questions"] if q["status"] == "open"]
    phase = next((p for p in d["phases"] if p["id"] == meta.get("phase")), None)
    last = d["log"][-1]["text"] if d["log"] else "The project was set up."
    when = history[-1]["at"].replace("T", ", ") if history else ""
    has = lambda it: (f'By {it["who"]}' if it.get("who") else "", it.get("note"), f'Shown by: {it["proof"]}' if it.get("proof") else "")
    item_line = lambda it: line(it["id"], it["title"], has(it), it["status"])

    ask = [f'<li><div><p>{esc(q["q"])}</p>' + (f'<p class="rec">{"How" if q.get("kind") == "step" else "I would say"}: {esc(q["recommend"])}</p>' if q.get("recommend") else "")
           + (f'<small>Holds up: {esc(titles(q["blocks"], items))}</small>' if q.get("blocks") else "") + f'</div><span class="end"><span class="chip ask">{"Only you can do this" if q.get("kind") == "step" else "Your call"}</span>{tag(q["id"])}</span></li>'
           for q in sorted(asks, key=lambda q: q.get("kind") == "step")]
    hold = f'<p class="hold"><b>On hold until you say go:</b> {esc(meta["hold"])}</p>' if meta.get("hold") else ""

    cols = []
    for name, some, empty in (("In progress", [i for i in live if i["status"] == "doing"], "Nobody is on a piece right now."),
                              ("Next", [i for i in live if phase and i["phase"] == phase["id"] and i["status"] == "todo"][:6], "Nothing left to start in this phase."),
                              ("Waiting", [i for i in live if i["status"] == "waiting"], "Nothing is held up.")):
        cols.append(f"<div><h3>{name}</h3>{rows([line(i['id'], i['title'], (i.get('who') and 'By ' + i['who'], i.get('note'))) for i in some], empty)}</div>")

    said = [(q.get("answered", ""), q["id"], line(q["id"], q["q"], (f'Carried by: {titles(q["items"], items)}' if q.get("items") else q.get("no_work", ""), q.get("answered", "")))
             .replace("</p>", f'</p><p class="ans">{esc(q["answer"])}</p>', 1)) for q in d["questions"] if q["status"] == "answered"]
    chose = [(x.get("date", ""), x["id"], line(x["id"], x["q"], (f'For: {titles(x.get("items", []), items)}' if x.get("items") else "", f'{x.get("by") or "Lead"}, {x.get("date", "")}'))
              .replace("</p>", f'</p><p class="ans">{esc(x["answer"])}</p>', 1)) for x in d["decisions"]]
    latest = lambda some, empty: newest([x[2] for x in sorted(some, key=lambda x: x[:2], reverse=True)]) if some else rows([], empty)
    ruled = f'<h3>Your standing rules</h3>{rows([line(r["id"], r["text"], (r.get("date"),)) for r in d["rules"]])}' if d["rules"] else ""
    decisions = (f'<div class="two"><div>{ruled}<h3>Decided by you</h3>{latest(said, "No answers yet.")}</div>'
                 f'<div><h3>Decided for you</h3><p class="soft">You can overrule any of these.</p>{latest(chose, "Nothing yet.")}</div></div>') if d["rules"] or said or chose else ""

    plan = ""
    for p in d["phases"]:
        mine = [it for it in d["items"] if it["phase"] == p["id"]]
        exits = "".join(f"<li>{esc(e)}</li>" for e in p.get("exit", []))
        count = f'{sum(i["status"] == "done" for i in mine)} of {sum(i["status"] != "cut" for i in mine)} done'
        plan += (f'<details class="phase" id="{esc(p["id"])}"{" open" if phase and p["id"] == phase["id"] else ""}><summary>{esc(p["id"])} {esc(p["name"])} <small>{count}</small></summary>'
                 + (f'<p>{esc(p["goal"])}</p>' if p.get("goal") else "") + (f'<p class="soft">Finished when:</p><ul class="exits">{exits}</ul>' if exits else "") + rows([item_line(i) for i in mine], "Not planned in detail yet.") + "</details>")
    wishes = rows([line(r["id"], r["text"], (titles(r.get("items", []), items) or "Nothing carries this yet",), carried_state(r, items)) for r in d["requests"]])

    parts = [("you", "Waiting on you", section("you", "Waiting on you", hold + rows(ask, "Nothing is waiting on you."), band="sun" if asks or hold else "")),
             ("now", "Now", section("now", "Now", f'<div class="three">{"".join(cols)}</div>') if live else ""),
             ("decisions", "Decisions", section("decisions", "Decisions", decisions, band="mist")),
             ("history", "Everything that happened", section("history", "Everything that happened", happened(history, names), "Newest first. Press a number to see the whole story of one piece.")),
             ("plan", "The plan", section("plan", "The plan", plan, band="mist")),
             ("asked", "What you asked for", section("asked", "What you asked for", wishes, "Every request in your words, and how far it is."))]
    parts += [(i, t, section(i, t, body, band="mist" if n % 2 == 0 else "")) for n, (i, t, body) in enumerate(extra)]
    links = "".join(f'<a href="#{i}">{esc(t)}</a>' for i, t, body in parts if body)
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>{esc(meta["title"])}</title>\n'
            '<meta name="claude:search" content="A project tracker: how far the work is, what waits on the owner, every decision, and a searchable history of everything that happened. A landscape at the top gets its colour as pieces are finished. Also called a project dashboard or roadmap.">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
            f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Overpass:wght@400;600;800&amp;display=swap"><style>{CSS}</style></head><body>\n'
            f'<header class="band"><div class="in top"><div><h1>{esc(meta["title"])}</h1><p class="lede">{esc(meta.get("goal", ""))}</p></div>'
            f'<div class="sum"><p><b>{len(done)}</b> of {len(live)} pieces done</p><p class="soft">{esc(short(last))}</p><p class="soft">{"Updated " + esc(when) if when else ""}</p></div></div></header>\n'
            f'{picture(d, items)}\n<nav class="scroll links" aria-label="On this page">{links}</nav>\n<main>{"".join(p[2] for p in parts)}</main>\n<script>{JS}</script></body></html>\n')


CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#0d1618);--ink:light-dark(#0e2a2e,#eaf2f0);--soft:light-dark(#4c6468,#a3b8b8);--rule:light-dark(#d5e0de,#26373a);
--teal:light-dark(#0f5a5e,#7fd0c8);--red:light-dark(#b92d14,#ff9678);--mist:light-dark(#edf5f3,#121f22);--field:light-dark(#ffdca3,#3b2410);--fieldink:light-dark(#2a1a06,#ffe9c9)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.55 Overpass,"Segoe UI",system-ui,sans-serif;overflow-x:clip}
h1,h2,h3,p,ul{margin:0;padding:0}ul{list-style:none}small{font-size:14px;color:var(--soft);overflow-wrap:anywhere}.soft{color:var(--soft);font-size:16px}
h1{font-size:clamp(34px,5.4vw,56px);line-height:1.05;font-weight:800;letter-spacing:-.02em;text-wrap:balance}h2{font-size:clamp(26px,3.4vw,36px);line-height:1.1;font-weight:800;letter-spacing:-.01em}h3{font-size:20px;line-height:1.3;font-weight:800;margin-bottom:6px}
.band{padding:clamp(36px,5vw,68px) max(5vw,18px)}.in{max-width:1160px;margin:0 auto}.in>h2+*{margin-top:18px}.in>h2+.soft{margin-top:8px}.in>.soft+*{margin-top:20px}
header.band{padding-bottom:30px}.top{display:grid;grid-template-columns:minmax(0,1.7fr) minmax(0,1fr);gap:24px 56px;align-items:end}.lede{font-size:19px;max-width:56ch;margin-top:14px}
.sum p:first-child{font-size:20px;font-weight:600}.sum b{font-size:clamp(44px,6vw,64px);line-height:1;font-weight:800;color:var(--red);margin-right:4px}
.scene{position:relative;height:clamp(220px,33vw,430px);overflow:hidden}.scene>div{position:absolute;inset:0;background:linear-gradient(var(--sky1),var(--sky2))}.scene svg{width:100%;height:100%;display:block}
.pale{--sky1:light-dark(#eaf1ef,#111b1d);--sky2:light-dark(#f7faf9,#152124);--sun:light-dark(#dce7e4,#26363a);--cloud:light-dark(#fbfdfc,#17252a);--h1:light-dark(#d7e3e0,#1b292c);--h1d:light-dark(#ccdad7,#18252a);--h2:light-dark(#c4d4d0,#203135);--lake:light-dark(#e9f0ee,#16262a);--h3:light-dark(#b1c6c1,#263a3e);--h4:light-dark(#a7beb9,#2a4044);--tree:light-dark(#95afa9,#325055);--road:light-dark(#edf3f1,#18282c);--flag:light-dark(#b1c6c1,#325055)}
.full{--sky1:light-dark(#f7a56c,#0a2130);--sky2:light-dark(#ffe6b8,#1f5f68);--sun:light-dark(#f0452b,#ffe7b0);--cloud:light-dark(#ffd2a0,#17414f);--h1:light-dark(#6aa9a8,#2c6b75);--h1d:light-dark(#4f9196,#225a66);--h2:light-dark(#2f8080,#1b505a);--lake:light-dark(#ffd79c,#3d8a90);--h3:light-dark(#155f62,#113c46);--h4:light-dark(#104d52,#0e323b);--tree:light-dark(#0a363b,#071d24);--road:light-dark(#ffe6b8,#86b8b3);--flag:light-dark(#f0452b,#ff8a6b)}
.scene i{position:absolute;top:0;bottom:0;width:2px;margin-left:-1px;background:var(--bg);opacity:.75}
.pin{position:absolute;top:18px;bottom:0;width:0;border-left:2px solid var(--ink)}.pin span{position:absolute;left:-2px;top:0;background:var(--ink);color:var(--bg);font-size:15px;font-weight:600;padding:5px 12px 3px;border-radius:0 6px 6px 0;white-space:nowrap;max-width:44vw;overflow:hidden;text-overflow:ellipsis}.pin.left span{left:auto;right:0;border-radius:6px 0 0 6px}
.stops{display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr))}.stops a{color:inherit;text-decoration:none;padding:14px 6px 16px 14px;border-left:2px solid var(--bg);background:var(--mist);display:flex;flex-direction:column;line-height:1.3}.stops a.now{background:var(--ink);color:var(--bg)}.stops a.now small{color:inherit}.stops span{font-size:15px}
.scroll{overflow-x:auto}.links{display:flex;gap:6px 26px;padding:16px max(5vw,18px) 0;max-width:calc(1160px + 10vw);margin:auto}.links a{flex:none;color:var(--teal);font-weight:600;text-underline-offset:4px;padding:10px 0}
.sun{background:var(--field);color:var(--fieldink);margin-top:20px;--soft:var(--fieldink);--rule:light-dark(#e9b96f,#6a4520)}.mist{background:var(--mist)}
li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 18px;padding:14px 0;border-top:1px solid var(--rule)}li small{display:block;margin-top:2px}.end{display:flex;flex-wrap:wrap;gap:6px;justify-content:end;align-content:start;max-width:260px}
.sun li p:first-child{font-size:21px;line-height:1.35;font-weight:600}.sun .rec{margin:4px 0}.hold{font-size:19px;margin-bottom:16px}.ans{font-weight:600;color:var(--teal);margin:2px 0}
.id{font:600 13px/1 ui-monospace,Consolas,monospace;color:inherit;background:none;border:1px solid var(--rule);border-radius:5px;padding:7px 8px;cursor:pointer;height:max-content}.id:hover{border-color:currentColor}
.chip{font-size:14px;font-weight:600;line-height:1;padding:8px 10px 5px;border-radius:5px;background:var(--rule);height:max-content;white-space:nowrap}.chip.done{background:light-dark(#0f5a5e,#7fd0c8);color:light-dark(#fff,#06201f)}.chip.doing{background:light-dark(#ffdca3,#6b4413);color:light-dark(#4a2c00,#ffe9c9)}.chip.waiting{background:none;box-shadow:inset 0 0 0 1.5px var(--red);color:var(--red)}.chip.cut{text-decoration:line-through}.chip.ask{background:var(--fieldink);color:var(--field)}
.three{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:32px 44px}.three li{grid-template-columns:minmax(0,1fr) auto}.two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:40px 56px}.two h3:not(:first-child){margin-top:32px}
.tools{display:flex;flex-wrap:wrap;gap:10px}.tools input{flex:1 1 300px;font:inherit;font-size:16px;min-height:46px;padding:4px 14px;border:1.5px solid var(--rule);border-radius:8px;background:var(--bg);color:inherit}.f{font:600 15px/1 Overpass,"Segoe UI",system-ui,sans-serif;min-height:46px;padding:4px 15px 0;border:1.5px solid var(--rule);border-radius:8px;background:none;color:inherit;cursor:pointer}.f[aria-pressed=true]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
summary{cursor:pointer;font-size:20px;font-weight:800;padding:16px 0 12px}summary small{font-weight:400;margin-left:6px}#days{margin-top:14px}#days li{grid-template-columns:52px minmax(0,1fr) auto;padding:11px 0}time{color:var(--soft);font-size:15px;font-variant-numeric:tabular-nums;padding-top:1px}.k{color:var(--teal);margin-right:4px}.k.say{color:var(--red)}.k.commit,.k.plan{color:var(--soft)}
.more summary{font-size:17px;border-top:1px solid var(--rule);color:var(--teal)}.phase{border-top:2px solid var(--ink)}.phase>p{max-width:68ch;margin-bottom:10px}.phase ul{margin-bottom:22px}.exits li{display:list-item;list-style:disc;margin-left:20px;padding:2px 0;border:0}
:focus-visible{outline:3px solid var(--red);outline-offset:2px}[hidden]{display:none!important}
@media(max-width:900px){.three{grid-template-columns:1fr}}
@media(max-width:760px){.top,.two{grid-template-columns:1fr}.stops span{display:none}.stops a{padding:10px 2px 10px 8px}.stops small{font-size:13px}li{grid-template-columns:minmax(0,1fr)}.end{justify-content:start;max-width:none;margin-top:4px}#days li{grid-template-columns:48px minmax(0,1fr)}#days .end{grid-column:2}.tools input{flex-basis:100%}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
"""

JS = """{
const find=document.getElementById('find'),days=[...document.querySelectorAll('.day')],none=document.getElementById('none'),keys=[...document.querySelectorAll('.f')];
const first=days.map(d=>d.open);let kind='';
const show=()=>{const q=find.value.trim().toLowerCase();let any=false;
days.forEach((d,n)=>{let seen=0;for(const li of d.querySelectorAll('li')){const ok=(!kind||li.dataset.k===kind)&&(!q||li.textContent.toLowerCase().includes(q));li.hidden=!ok;seen+=ok}
d.hidden=!seen;d.open=q||kind?seen>0:first[n];d.querySelector('summary small').textContent=seen;any=any||seen>0});none.hidden=any};
if(find){find.addEventListener('input',show);keys.forEach(b=>b.addEventListener('click',()=>{kind=b.dataset.f;keys.forEach(k=>k.setAttribute('aria-pressed',k===b));show()}));
document.addEventListener('click',e=>{const b=e.target.closest('.id');if(!b)return;find.value=b.dataset.id;kind='';keys.forEach((k,n)=>k.setAttribute('aria-pressed',n===0));show();document.getElementById('history').scrollIntoView()})}
const open=()=>{const d=document.getElementById(location.hash.slice(1));if(d&&d.tagName==='DETAILS')d.open=true};addEventListener('hashchange',open);open();
}"""
