from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path


class CliTest(unittest.TestCase):
    def test_cli_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "sample.py"
            sample.write_text(
                textwrap.dedent(
                    """
                    from manim import Circle
                    c = Circle(unknown_kw=1)
                    """
                ).strip()
                + "\n",
                encoding="utf-8",
            )
            env = os.environ.copy()
            env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
            proc = subprocess.run(
                [sys.executable, "-m", "manim_linter.cli", str(sample), "--json"],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertIn(proc.returncode, (0, 1))
            payload = json.loads(proc.stdout)
            self.assertIn("diagnostics", payload)


if __name__ == "__main__":
    unittest.main()
