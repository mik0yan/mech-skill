"""Test fixtures, subprocess entry points and isolated output directories."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
SKILLS = ROOT / "skills"
sys.path.insert(0, str(ROOT))
for folder in SKILLS.glob("mech-*/scripts"):
    sys.path.insert(0, str(folder))


def data(path):
    return json.loads(path.read_text(encoding="utf-8"))


def job(name="sleeve"):
    return data(EXAMPLES / name / "job.json")


def readings():
    return data(EXAMPLES / "sleeve/readings.json")


class Sandbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def cli(self, *args, expected=0, cwd=ROOT):
        flags = ["-S"] if sys.flags.no_site else []
        r = subprocess.run([sys.executable, *flags, *args], cwd=cwd, capture_output=True,
                           text=True, encoding="utf-8", timeout=60,
                           env={**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(r.returncode, expected, f"{args}\n{r.stdout}\n{r.stderr}")
        self.assertNotIn("Traceback", r.stderr)
        return r
