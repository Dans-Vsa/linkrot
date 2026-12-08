import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from linkrot.__main__ import main
from linkrot.checker import check, markdown_files


class CheckerTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def write(self, name, text=""):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def reasons(self):
        problems = check(markdown_files(self.root), self.root)
        return [(p.target, p.reason) for p in problems]

    def test_valid_links_pass(self):
        self.write("docs/My Guide.md", "# Install\n[home](/README.md) [up](../README.md#intro)")
        self.write("src/app.py")
        self.write(
            "README.md",
            "# Intro\n[g](docs/My%20Guide.md#install) [s](#intro) [c](src/app.py#L1) "
            "[d](docs/) [t](#top) [w](https://example.com) [m](mailto:a@b.c)",
        )
        self.assertEqual(self.reasons(), [])

    def test_broken_file_anchor_and_wrong_case(self):
        self.write("Guide.md", "# Real")
        self.write("README.md", "[a](gone.md) [b](Guide.md#fake) [c](guide.md)")
        self.assertEqual(
            self.reasons(),
            [("gone.md", "file not found"), ("Guide.md#fake", "anchor not found"), ("guide.md", "file not found")],
        )

    def test_dependency_folders_are_skipped(self):
        self.write("node_modules/pkg/README.md", "[x](gone.md)")
        self.assertEqual(self.reasons(), [])

    def test_exit_codes(self):
        file = self.write("README.md", "[a](gone.md)")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main([str(file)]), 1)
        self.assertIn("README.md:1: file not found: gone.md", out.getvalue())
        file.write_text("no links", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main([str(file)]), 0)


if __name__ == "__main__":
    unittest.main()
