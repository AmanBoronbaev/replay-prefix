import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class PrefixTest(unittest.TestCase):
    def run_example(self, options=(), mode=()):
        return subprocess.run(
            [sys.executable, "replay_prefix.py", *options, "examples/ticks.jsonl",
             sys.executable, "examples/strategy.py", *mode],
            cwd=ROOT, capture_output=True, text=True,
        )

    def test_causal(self):
        run = self.run_example()
        self.assertEqual((run.returncode, run.stdout.strip()), (0, "2 prefixes passed (3 events)"))

    def test_lookahead(self):
        run = self.run_example(mode=["lookahead"])
        self.assertEqual((run.returncode, run.stdout.strip()), (1, "cut=1 seq=10 full=1 prefix=0"))

    def test_invalid_cut(self):
        self.assertEqual(self.run_example(["--cut", "3"]).returncode, 2)
