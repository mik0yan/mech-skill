"""Repository entry point. The same command works from the installed workflow folder."""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().parent / "skills/mech-workflow/scripts/run.py"),
                   run_name="__main__")
