import unittest

from linkrot.parser import anchors, links, slug


class LinksTest(unittest.TestCase):
    def targets(self, text):
        return [link.target for link in links(text)]

    def test_inline_image_reference_and_html(self):
        text = '[a](a.md "T") ![b](img/b.png)\n[ref]: c.md\n<img src="d.png"> [e](<with space.md>)'
        self.assertEqual(sorted(self.targets(text)), ["a.md", "c.md", "d.png", "img/b.png", "with space.md"])

    def test_parentheses_in_target(self):
        self.assertEqual(self.targets("[w](https://x.org/A_(b))"), ["https://x.org/A_(b)"])

    def test_code_and_comments_are_ignored(self):
        text = "```md\n[a](no.md)\n```\n`[b](no.md)`\n<!--\n[c](no.md)\n-->\n[d](yes.md)"
        self.assertEqual(links(text), [(8, "yes.md")])

    def test_longer_fence_is_not_closed_by_shorter(self):
        self.assertEqual(self.targets("````\n```\n[a](no.md)\n````\n[b](yes.md)"), ["yes.md"])


class AnchorsTest(unittest.TestCase):
    def test_slug_matches_github(self):
        self.assertEqual(slug("Hello, World!"), "hello-world")
        self.assertEqual(slug("`npm run` [docs](x.md)"), "npm-run-docs")
        self.assertEqual(slug("A & B"), "a--b")

    def test_slug_keeps_angle_brackets_inside_code(self):
        self.assertEqual(slug("Using `<T>` in <b>`List<str>`</b>"), "using-t-in-liststr")

    def test_duplicates_setext_and_html_ids(self):
        text = '# Setup\n## Setup ##\nTitle Two\n---\n<a name="custom"></a>\n```\n# not a heading\n```'
        self.assertEqual(anchors(text), {"setup", "setup-1", "title-two", "custom"})


if __name__ == "__main__":
    unittest.main()
