"""Runs the real commands in an empty folder.   python -m unittest discover -s tests"""
import datetime
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "big-project"


class Tracker(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.setup_project()
        self.ok("phase", "First version", "--goal", "Works", "--exit", "It runs")

    def setup_project(self):
        subprocess.run([sys.executable, str(SKILL / "scripts" / "setup.py"), str(self.root), "--title", "Café <Shop>", "--goal", "Sell cakes"],
                       check=True, capture_output=True)

    def call(self, *args):
        return subprocess.run([sys.executable, str(self.root / "project" / "tracker.py"), *args], capture_output=True, text=True, encoding="utf-8")

    def ok(self, *args):
        r = self.call(*args)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def refuse(self, text, *args):
        r = self.call(*args)
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn(text, r.stderr)

    def plan(self):
        return json.loads((self.root / "project" / "plan.json").read_text(encoding="utf-8"))

    def backdate(self, group, rid, **fields):
        d = self.plan()
        next(r for r in d[group] if r["id"] == rid).update(fields)
        (self.root / "project" / "plan.json").write_text(json.dumps(d), encoding="utf-8")

    def days_ago(self, n):
        return (datetime.date.today() - datetime.timedelta(days=n)).isoformat()

    def test_setup_twice_keeps_what_is_there(self):
        self.ok("log", "kept")
        self.setup_project()
        self.assertEqual(self.plan()["log"][0]["text"], "kept")

    def test_done_needs_proof(self):
        self.ok("item", "Page", "--phase", "P1")
        self.refuse("done needs proof", "set", "P1-01", "status=done")
        self.assertEqual(self.plan()["items"][0]["status"], "todo")
        self.ok("set", "P1-01", "status=done", "proof=opened it")

    def test_answer_needs_work_or_a_reason(self):
        self.ok("item", "Page", "--phase", "P1")
        self.ok("ask", "Blue?", "--recommend", "Yes", "--blocks", "P1-01")
        self.assertEqual(self.plan()["items"][0]["status"], "waiting")
        self.refuse("an answer needs the items", "answer", "Q-01", "Yes")
        self.assertIn("P1-01", self.ok("answer", "Q-01", "Yes, dark blue", "--items", "P1-01"))
        self.assertEqual(self.plan()["items"][0]["status"], "todo")
        self.assertIn("Yes, dark blue", (self.root / "project" / "ANSWERS.md").read_text(encoding="utf-8"))

    def test_item_held_by_two_questions_waits_for_both(self):
        self.ok("item", "Page", "--phase", "P1")
        self.ok("ask", "Blue?", "--blocks", "P1-01")
        self.ok("ask", "Open an account", "--step", "--blocks", "P1-01")
        self.ok("answer", "Q-01", "Yes", "--items", "P1-01")
        self.assertEqual(self.plan()["items"][0]["status"], "waiting")
        self.ok("answer", "Q-02", "Done")
        self.assertEqual(self.plan()["items"][0]["status"], "todo")

    def test_check_finds_what_slipped(self):
        self.ok("request", "I want music")
        self.ok("item", "Page", "--phase", "P1")
        self.ok("set", "P1-01", "status=doing")
        self.backdate("items", "P1-01", updated=self.days_ago(9))
        self.ok("ask", "Blue?")
        self.backdate("questions", "Q-01", date=self.days_ago(8))
        out = self.ok("check")
        for said in ("R-01 was asked for", "P1-01 says in progress", "Q-01 has waited 8 days"):
            self.assertIn(said, out)
        self.ok("item", "Music", "--phase", "P1", "--for", "R-01")
        self.assertNotIn("R-01", self.ok("check"))

    def test_next_respects_order_locks_and_the_owner(self):
        self.ok("item", "Base", "--phase", "P1")
        self.ok("item", "Roof", "--phase", "P1", "--needs", "P1-01")
        self.assertTrue(self.ok("next", "--as", "Night").startswith("START    P1-01"))
        self.ok("take", "P1-01", "--as", "Night")
        self.assertTrue(self.ok("next", "--as", "Other").startswith("BUSY"))
        self.refuse("Night has been on P1-01", "take", "P1-02", "--as", "Other")
        self.ok("release")
        self.assertTrue(self.ok("next", "--as", "Night").startswith("CARRY ON P1-01"))
        self.assertTrue(self.ok("next", "--as", "Other").startswith("NOTHING"))
        self.backdate("items", "P1-01", updated=self.days_ago(3))
        self.assertTrue(self.ok("next", "--as", "Other").startswith("CARRY ON P1-01"))
        self.ok("set", "P1-01", "status=done", "proof=stands")
        self.assertTrue(self.ok("next").startswith("START    P1-02"))
        self.ok("ask", "Buy tiles", "--step", "--blocks", "P1-02")
        self.assertIn("Q-01", self.ok("next"))
        self.ok("set", "P1-02", "status=cut")
        self.assertTrue(self.ok("next").startswith("PHASE"))

    def test_hold_stops_everything_until_go(self):
        self.ok("item", "Base", "--phase", "P1")
        self.ok("hold", "see the plan first")
        self.assertTrue(self.ok("next").startswith("HOLD"))
        self.ok("go")
        self.assertTrue(self.ok("next").startswith("START"))

    def test_done_gives_the_project_back(self):
        self.ok("item", "Base", "--phase", "P1")
        self.ok("item", "Roof", "--phase", "P1")
        self.ok("take", "P1-01", "--as", "Night")
        self.ok("set", "P1-01", "status=done", "proof=stands")
        self.assertTrue(self.ok("next", "--as", "Other").startswith("START    P1-02"))

    def test_every_worktree_sees_the_same_run(self):
        git = lambda *x: subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.com", *x], check=True, capture_output=True)
        self.ok("item", "Base", "--phase", "P1")
        git("init", "-q"); git("add", "-A"); git("commit", "-qm", "x"); git("worktree", "add", "copy", "-b", "nightly")
        self.ok("take", "P1-01", "--as", "Lead")
        r = subprocess.run([sys.executable, str(self.root / "copy" / "project" / "tracker.py"), "next", "--as", "Night"], capture_output=True, text=True, encoding="utf-8")
        self.assertTrue(r.stdout.startswith("BUSY     Lead"), r.stdout + r.stderr)
        self.ok("release")

    def story(self):
        file = self.root / "project" / "history.jsonl"
        return [json.loads(x) for x in file.read_text(encoding="utf-8").splitlines()] if file.exists() else []

    def test_every_change_leaves_a_line(self):
        for args in (("request", "I want <music>"), ("rule", "No accounts"), ("item", "Song", "--phase", "P1", "--for", "R-01"), ("ask", "Loud?", "--blocks", "P1-01"),
                     ("answer", "Q-01", "Quiet", "--items", "P1-01"), ("decide", "Which format", "ogg, smaller than wav", "--for", "P1-01"), ("take", "P1-01", "--as", "Night"),
                     ("set", "P1-01", "status=done", "proof=heard it"), ("log", "Music plays"), ("hold", "wait"), ("go",), ("did", "Played it on a phone", "--for", "P1-01", "--as", "Night")):
            before = len(self.story())
            self.ok(*args)
            self.assertGreater(len(self.story()), before, args)
        last = self.story()[-1]
        self.assertEqual((last["by"], last["kind"], last["about"]), ("Night", "did", ["P1-01"]))
        told = self.ok("history", "--for", "P1-01")
        for said in ("Quiet", "ogg, smaller than wav", "Started: Song", "heard it", "Played it on a phone"):
            self.assertIn(said, told)
        self.assertNotIn("No accounts", told)
        self.ok("build")
        page = (self.root / "project" / "tracker.html").read_text(encoding="utf-8")
        for said in ("I want &lt;music&gt;", "Played it on a phone", "ogg, smaller than wav", "Everything that happened"):
            self.assertIn(said, page)

    def test_what_was_refused_leaves_no_line(self):
        self.ok("item", "Song", "--phase", "P1")
        before = len(self.story())
        self.refuse("done needs proof", "set", "P1-01", "status=done")
        self.refuse("does not exist", "did", "Something", "--for", "P1-77")
        self.assertEqual(len(self.story()), before)

    def test_commits_join_the_story_and_silence_is_noticed(self):
        git = lambda *x: subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.com", *x], check=True, capture_output=True)
        self.ok("item", "Song", "--phase", "P1")
        git("init", "-q"); git("add", "-A")
        later = (datetime.datetime.now() + datetime.timedelta(minutes=5)).isoformat(timespec="seconds")
        for n in range(5):
            subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", f"Song part {n} (P1-01)"],
                           check=True, capture_output=True, env={**os.environ, "GIT_COMMITTER_DATE": later, "GIT_AUTHOR_DATE": later})
        self.assertIn("Song part 3", self.ok("history", "--for", "P1-01"))
        self.assertIn("5 commits since anybody wrote anything down", self.ok("check"))
        self.ok("build")
        self.assertIn("Song part 3", (self.root / "project" / "tracker.html").read_text(encoding="utf-8"))

    def test_a_damaged_line_does_not_stop_the_page(self):
        with (self.root / "project" / "history.jsonl").open("a", encoding="utf-8") as f:
            f.write("<<<<<<< HEAD\n")
        self.ok("log", "still here")
        self.assertIn("still here", self.ok("history"))

    def test_batch_is_all_or_nothing(self):
        file = self.root / "in.txt"
        file.write_text('# intake\nrequest "Café page"\nrule "No accounts"\nitem "Page" --phase P1 --for R-01\n', encoding="utf-8")
        self.ok("batch", str(file))
        self.assertEqual(self.plan()["requests"][0]["items"], ["P1-01"])
        self.assertIn("No accounts", (self.root / "project" / "ANSWERS.md").read_text(encoding="utf-8"))
        file.write_text('request "one more"\nitem "Page" --phase P9\n', encoding="utf-8")
        self.refuse("nothing saved", "batch", str(file))
        self.assertEqual(len(self.plan()["requests"]), 1)

    def test_setup_adds_the_note_once(self):
        for _ in range(2):
            subprocess.run([sys.executable, str(SKILL / "scripts" / "setup.py"), str(self.root), "--title", "x", "--claude-md"], check=True, capture_output=True)
        self.assertEqual((self.root / "CLAUDE.md").read_text(encoding="utf-8").count("This project is tracked"), 1)

    def test_a_dead_run_stops_blocking(self):
        self.ok("item", "Base", "--phase", "P1")
        old = (datetime.datetime.now() - datetime.timedelta(hours=7)).isoformat()
        (self.root / "project" / ".run.json").write_text(json.dumps({"by": "Night", "item": "P1-01", "since": old}), encoding="utf-8")
        self.assertTrue(self.ok("next", "--as", "Other").startswith("START"))

    def test_page_escapes_and_lists_steps(self):
        self.ok("ask", "Open <the> account", "--step")
        page = (self.root / "project" / "tracker.html").read_text(encoding="utf-8")
        self.assertIn("Café &lt;Shop&gt;", page)
        self.assertIn("Only you can do this", page)
        self.assertIn("Open &lt;the&gt; account", page)

    def test_unknown_names_are_refused(self):
        self.refuse("unknown phase", "item", "Page", "--phase", "P9")
        self.refuse("is not a request", "item", "Page", "--phase", "P1", "--for", "R-77")
        self.refuse("does not exist", "set", "P1-99", "status=doing")
        self.assertEqual(self.plan()["items"], [])


if __name__ == "__main__":
    unittest.main()
