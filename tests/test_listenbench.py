import json
import tempfile
import unittest
from pathlib import Path

from listenbench.audio import inspect_wav, write_tone_wav
from listenbench.catalog import get_task, list_tasks, render_prompt
from listenbench.cli import main
from listenbench.report import leaderboard
from listenbench.rubric import validate_scores
from listenbench.store import RunStore


class CatalogTests(unittest.TestCase):
    def test_covers_requested_categories(self):
        categories = {task["category"] for task in list_tasks()}
        for needed in (
            "melody",
            "pop",
            "rock",
            "guitar riff",
            "guitar",
            "piano sonata",
            "symphony",
            "bollywood",
            "vocal",
        ):
            self.assertIn(needed, categories)

    def test_styles_include_guitar_techniques(self):
        styles = {task["style"] for task in list_tasks()}
        self.assertIn("fingerstyle", styles)
        self.assertIn("hybrid picking", styles)
        self.assertIn("percussive fingerstyle", styles)

    def test_prompt_asks_for_code_and_human_listening(self):
        prompt = render_prompt("GTR-FINGER-01")
        self.assertIn("fingerstyle", prompt)
        self.assertIn("WAV", prompt)
        self.assertIn("person who listens", prompt)
        self.assertIn("D4 F#4 E4 D4", prompt)
        self.assertNotIn("Ay Hairathe", prompt)

    def test_unknown_task(self):
        with self.assertRaises(KeyError):
            get_task("NOPE")


class RubricTests(unittest.TestCase):
    def test_rejects_out_of_range(self):
        with self.assertRaises(ValueError):
            validate_scores({"melody": 6}, ["melody"])

    def test_requires_every_dimension(self):
        with self.assertRaises(ValueError):
            validate_scores({"melody": 4}, ["melody", "pitch"])


class RunTests(unittest.TestCase):
    def test_human_score_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "run"
            store = RunStore(root)
            store.create("test-salt")
            code = Path(tmp) / "piece.py"
            code.write_text("print('render')\n", encoding="utf-8")
            wav = Path(tmp) / "piece.wav"
            write_tone_wav(wav, seconds=1.2)
            record = store.add_submission("neon", "MEL-01", code, wav)
            self.assertTrue(record["technical"]["audible"])
            self.assertNotIn("neon", record["id"])

            ballots = store.export_ballots()
            self.assertEqual(len(ballots), 1)
            ballot = json.loads(ballots[0].read_text(encoding="utf-8"))
            self.assertNotIn("model", ballot)
            self.assertEqual(ballot["judge"], "human")
            for name in ballot["dimensions"]:
                ballot["dimensions"][name] = 4
            ballot["judge_name"] = "Yatharth"
            ballots[0].write_text(json.dumps(ballot), encoding="utf-8")

            scored = store.add_human_score(ballots[0])
            self.assertEqual(scored["mean"], 4.0)
            rows = leaderboard(store.load())
            self.assertEqual(rows[0]["model"], "neon")
            self.assertEqual(rows[0]["human_mean"], 4.0)

    def test_silent_wav_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "silent.wav"
            write_tone_wav(wav, seconds=1.0, freq=0.0)
            # A zero-frequency tone is a flat line at zero after the sine of 0.
            report = inspect_wav(wav)
            self.assertTrue(report["silent"])

    def test_cli_tasks_and_prompt(self):
        self.assertEqual(main(["tasks"]), 0)
        self.assertEqual(main(["prompt", "BOLLY-01"]), 0)
        self.assertEqual(main(["prompt", "missing"]), 1)


if __name__ == "__main__":
    unittest.main()
