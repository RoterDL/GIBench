import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class CliCase(unittest.TestCase):
    def run_cli(self, path):
        return subprocess.run([sys.executable, "-B", "-m", "offline", path], cwd=ROOT,
                              capture_output=True)

    def score(self, data):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "input.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            run = self.run_cli(path)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stderr, b"")
        return json.loads(run.stdout)
