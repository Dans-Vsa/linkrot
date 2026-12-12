import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from linkrot.__main__ import main
from linkrot.checker import Problem
from linkrot.report import as_github


class ReportTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.file = Path(temp.name, "README.md")
        self.file.write_text("[a](gone.md)\n[b](drafts/x.md)", encoding="utf-8")

    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main([str(self.file), *args])
        return code, out.getvalue()

    def test_json(self):
        code, out = self.run_cli("--format", "json")
        self.assertEqual(code, 1)
        data = json.loads(out)
        self.assertEqual(data["files_checked"], 1)
        self.assertEqual(
            data["broken"][0],
            {"file": self.file.as_posix(), "line": 1, "target": "gone.md", "reason": "file not found"},
        )

    def test_ignore_is_repeatable(self):
        self.assertEqual(self.run_cli("--ignore", "drafts/*")[1].count("file not found"), 1)
        code, out = self.run_cli("--ignore", "drafts/*", "--ignore", "gone.md")
        self.assertEqual((code, out), (0, "1 file(s) checked, 0 broken link(s)\n"))

    def test_github_escapes_untrusted_text(self):
        problem = Problem(Path("a,b:c.md"), 3, "x%y\n::error::z", "file not found")
        line = as_github([problem], 1).split("\n")[0]
        self.assertEqual(line, "::error file=a%2Cb%3Ac.md,line=3::file not found: x%25y%0A::error::z")


if __name__ == "__main__":
    unittest.main()
