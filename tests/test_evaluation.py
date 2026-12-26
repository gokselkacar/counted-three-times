"""The replay must reproduce the record, and must stop when the record has been changed."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EVALUATION = Path(__file__).resolve().parents[1] / "evaluation"


def run(folder, script):
    return subprocess.run([sys.executable, "-B", script], cwd=folder, capture_output=True, text=True)


class Replay(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.copy = Path(self.temp.name) / "evaluation"
        shutil.copytree(EVALUATION, self.copy, ignore=shutil.ignore_patterns("__pycache__"))

    def test_replay_reproduces_every_recorded_outcome(self):
        result = run(self.copy, "replay.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Matched 78 SQL outcomes", result.stdout)

    def test_replay_stops_when_a_recorded_value_changes(self):
        """The hash is refreshed too, so the recalculation has to find the change, not the file check."""
        path = self.copy / "recorded.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["Qwen4 35B A3B"]["outcomes"]["12"]["runs"]["C"]["value"] = 950
        path.write_text(json.dumps(data), encoding="utf-8")
        import hashlib
        sums = self.copy / "SHA256SUMS"
        lines = [f"{hashlib.sha256(path.read_bytes()).hexdigest()}  recorded.json" if line.endswith("  recorded.json") else line
                 for line in sums.read_text(encoding="utf-8").splitlines()]
        sums.write_text("\n".join(lines) + "\n", encoding="utf-8")
        result = run(self.copy, "replay.py")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("outcomes differ", result.stderr)

    def test_random_check_gives_the_saved_counts_again(self):
        (self.copy / "random_orders.json").unlink()
        result = run(self.copy, "random_orders.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.copy / "random_orders.json").read_text(encoding="utf-8"),
                         (EVALUATION / "random_orders.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
