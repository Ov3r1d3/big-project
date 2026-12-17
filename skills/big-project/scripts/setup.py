#!/usr/bin/env python3
"""Puts the tracking files into a project. Never overwrites a file that is already there.

    python setup.py <project folder> --title "My Shop" --goal "One sentence: what it is and who it is for" [--claude-md]

--claude-md also adds a short note to the project's CLAUDE.md, so that every new session finds the plan. Ask the owner first.
--new-script replaces project/tracker.py and tracker_page.py with this skill's versions and touches nothing else.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
SCRIPTS = ("tracker.py", "tracker_page.py")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder")
    p.add_argument("--title", default="")
    p.add_argument("--goal", default="")
    p.add_argument("--claude-md", action="store_true")
    p.add_argument("--new-script", action="store_true")
    a = p.parse_args()
    root = Path(a.folder).resolve()
    if not root.is_dir():
        sys.exit(f"ERROR {root} is not a folder")
    home = root / "project"
    if a.new_script:
        for name in SCRIPTS:
            shutil.copyfile(SKILL / "scripts" / name, home / name)
            print(f"replaced project/{name}")
        return
    if not a.title:
        sys.exit("ERROR --title is needed")
    home.mkdir(exist_ok=True)

    def put(path, text):
        if path.exists():
            print(f"kept   {path.relative_to(root)}")
        else:
            path.write_text(text, encoding="utf-8", newline="\n")
            print(f"wrote  {path.relative_to(root)}")

    plan = {"meta": {"title": a.title, "goal": a.goal, "phase": "", "page": "", "hold": ""}, "rules": [], "phases": [], "requests": [], "items": [],
            "questions": [], "decisions": [], "log": []}
    put(home / "plan.json", json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
    for name in ("START.md", "NOW.md", "PLAN.md", "SESSIONS.md"):
        put(home / name, (SKILL / "assets" / name).read_text(encoding="utf-8").replace("{{TITLE}}", a.title).replace("{{GOAL}}", a.goal))
    for name in SCRIPTS:
        put(home / name, (SKILL / "scripts" / name).read_text(encoding="utf-8"))
    put(home / ".gitignore", ".run.json\n__pycache__/\n")
    put(home / ".gitattributes", "* text eol=lf\nhistory.jsonl merge=union\n")
    block, page = (SKILL / "assets" / "claude-md-block.md").read_text(encoding="utf-8"), root / "CLAUDE.md"
    old = page.read_text(encoding="utf-8") if page.exists() else ""
    if "project/START.md" in old:
        print("kept   CLAUDE.md (it already points here)")
    elif a.claude_md:
        with page.open("a", encoding="utf-8", newline="\n") as f:
            f.write(("\n\n" if old else "") + block)
        print("added  a short note to CLAUDE.md")
    else:
        print("\nNew sessions will not find this by themselves. With the owner's yes, run setup again with --claude-md.")


if __name__ == "__main__":
    main()
