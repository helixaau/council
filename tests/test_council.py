"""Run with: python3 -m unittest discover tests

Debates run through fake command-line tools, so nothing reaches a real model or uses quota.
"""
import json, os, shutil, sys, tempfile, threading, time, unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import council_app as app

REAL_MEMBERS = app.MEMBERS

# Stands in for every model tool: fake.py <folder with its answers> <tool> [prompt]
FAKE = """
import pathlib, sys, time
box, name = pathlib.Path(sys.argv[1]), sys.argv[2]
prompt = sys.argv[3] if len(sys.argv) > 3 else sys.stdin.read()
if "Then vote." not in prompt:
    print("Draft or proposal by " + name); sys.exit()
turns = (box / name).read_text().split("|")
(box / name).write_text("|".join(turns[1:]))
if turns[0] == "HANG":
    (box / "hanging").touch(); time.sleep(60)
if turns[0] == "FAIL":
    sys.exit(1)
print("Strongest argument against: none.\\n\\nMy closing reason.\\n\\n" + turns[0].replace("/", "\\n"))
"""
YES, NO = "MIND: SAME/VOTE: APPROVE", "MIND: SAME/VOTE: OBJECT"
MOVED = "MIND: CHANGED/VOTE: APPROVE"


class Debate(unittest.TestCase):
    def job(self, rounds, **votes):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.box = Path(tmp.name, "box")
        self.box.mkdir()
        fake = Path(tmp.name, "fake.py")
        fake.write_text(FAKE)
        members = {}
        for n, (label, cmd, fix) in REAL_MEMBERS.items():  # keep how each tool gets its prompt
            (self.box / cmd[0]).write_text("|".join(votes[cmd[0]]))
            members[n] = (label, [sys.executable, str(fake), str(self.box), cmd[0]] + ["{p}"] * ("{p}" in cmd), fix)
        for name, value in (("MEMBERS", members), ("SAVE", Path(tmp.name, "saved"))):
            patch = mock.patch.object(app, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        return app.Job("Question?", "", rounds, list(members))

    def debate(self, rounds=1, **votes):
        """votes: what each tool answers in rounds 1, 2, ..."""
        job = self.job(rounds, **votes)
        job.run()
        shifts = [(e["name"], e["round"], e["shift"]) for e in job.events if e.get("shift")]
        saved = json.loads(next(app.SAVE.glob("*.json")).read_text())
        self.assertEqual(saved, job.events)
        self.assertEqual(app.refresh(saved), saved)  # new debates need no upgrade
        return job.events[-1], shifts

    def test_consensus_with_a_changed_mind(self):
        end, shifts = self.debate(claude=[YES], codex=[MOVED], agy=[YES], hermes=[YES])
        self.assertEqual((end["kind"], end["title"]), ("consensus", "Consensus in round 1"))
        self.assertEqual(shifts, [("chatgpt", 1, "changed")])

    def test_majority(self):
        end, _ = self.debate(claude=[YES], codex=[YES], agy=[NO], hermes=[YES])
        self.assertEqual((end["title"], end["detail"]), ("3 of 4 agree", "Gemini still objects after 1 round."))

    def test_tie(self):
        end, _ = self.debate(claude=[YES], codex=[YES], agy=[NO], hermes=[NO])
        self.assertEqual(end["title"], "Split 2 to 2")
        self.assertEqual(end["detail"], "Claude and ChatGPT for, Gemini and Hermes against after 1 round.")

    def test_minority_and_nobody(self):
        self.assertEqual(self.debate(claude=[YES], codex=[NO], agy=[NO], hermes=[NO])[0]["title"], "Only 1 of 4 agrees")
        self.assertEqual(self.debate(claude=[NO], codex=[NO], agy=[NO], hermes=[NO])[0]["title"], "Nobody backs this decision")

    def test_silent_model_is_not_counted(self):
        end, _ = self.debate(claude=[YES], codex=[YES], agy=[NO], hermes=["FAIL"])
        self.assertEqual((end["title"], end["detail"]),
                         ("2 of 3 agree", "Gemini still objects after 1 round. 1 did not vote."))

    def test_won_over_lost_and_changed_only_once(self):
        end, shifts = self.debate(2, claude=[YES, NO], codex=[MOVED, MOVED], agy=[NO, YES], hermes=[YES, YES])
        self.assertEqual(sorted(shifts), [("chatgpt", 1, "changed"), ("claude", 2, "lost"), ("gemini", 2, "won")])
        self.assertEqual(end["title"], "3 of 4 agree")

    def test_stop_ends_a_running_model(self):
        job = self.job(1, claude=["HANG"], codex=[YES], agy=[YES], hermes=[YES])
        run = threading.Thread(target=job.run)
        run.start()
        until = time.time() + 30
        while not (self.box / "hanging").exists() and time.time() < until:
            time.sleep(0.1)
        job.stop()
        run.join(20)
        self.assertFalse(run.is_alive())
        self.assertEqual(job.events[-1]["kind"], "stopped")


class System(unittest.TestCase):
    def test_programs_can_still_be_found(self):
        with mock.patch.dict(app.ENV):
            app.find_path()
            found = app.ENV["PATH"].split(os.pathsep)
            for folder in filter(None, os.environ["PATH"].split(os.pathsep)):
                self.assertIn(folder, found)
            self.assertTrue(shutil.which("git", path=app.ENV["PATH"]))

    def test_windows_limits(self):
        members = {"gemini": ("Gemini", ["agy", "-p", "{p}"], "agy")}
        with mock.patch.object(app, "WINDOWS", True), mock.patch.object(app, "MEMBERS", members):
            job = app.Job("Question?", "", 1, ["gemini"])
            with mock.patch.object(app.shutil, "which", return_value="agy.cmd"):
                self.assertIn("safely", job.ask("gemini", "Hi")[1])
            with mock.patch.object(app.shutil, "which", return_value="agy.exe"):
                self.assertIn("too long", job.ask("gemini", "x" * 40_000)[1])


def old_debate(*votes, rounds=2):
    """A debate as version 2.1 saved it. votes: (name, round, approve, text)."""
    names = list(dict.fromkeys(v[0] for v in votes))
    against = " and ".join(app.MEMBERS[n][0] for n, rnd, ok, _ in votes if rnd == rounds and not ok)
    return ([dict(type="start", task="Question?", mode="", rounds=rounds, members=names)]
            + [dict(type="msg", kind="vote", name=n, round=rnd, text=text, error=None, approve=ok, fix=None)
               for n, rnd, ok, text in votes]
            + [dict(type="final", kind="split", title=f"No consensus after {rounds} rounds", text="Draft",
                    detail=f"{against} still object. This is the last draft; read the objections below.")])


class SavedDebates(unittest.TestCase):
    MAJORITY = [("claude", 2, True, "Fine."), ("chatgpt", 2, True, "Fine."), ("gemini", 2, False, "No."),
                ("hermes", 2, True, "Fine.")]

    def test_old_debates_get_new_verdicts(self):
        end = app.refresh(old_debate(*self.MAJORITY))[-1]
        self.assertEqual((end["title"], end["detail"]), ("3 of 4 agree", "Gemini still objects after 2 rounds."))
        tie = [(n, 2, n in ("claude", "chatgpt"), "Because.") for n in ("claude", "chatgpt", "gemini", "hermes")]
        self.assertEqual(app.refresh(old_debate(*tie))[-1]["title"], "Split 2 to 2")

    def test_old_changes_of_mind(self):
        saved = json.loads((ROOT / "sample-runs/app/20261224-002338-52dc.json").read_text(encoding="utf-8"))
        found = {(e["name"], e["shift"]) for e in app.refresh(saved) if e.get("shift")}
        self.assertEqual(found, {("chatgpt", "changed"), ("gemini", "changed")})

    def test_giving_way_on_a_side_point_is_not_a_changed_mind(self):
        votes = old_debate(("claude", 1, True, "I have not changed my mind."),
                           ("gemini", 1, False, "I changed my mind on one point, but I still object."), rounds=1)
        self.assertFalse([e for e in app.refresh(votes) if e.get("shift")])

    def test_missing_part_warning_survives(self):
        ev = old_debate(*self.MAJORITY)
        ev[-1]["detail"] += " Nobody could read part 2."
        self.assertEqual(app.refresh(ev)[-1]["detail"], "Gemini still objects after 2 rounds. Nobody could read part 2.")


if __name__ == "__main__":
    unittest.main()
