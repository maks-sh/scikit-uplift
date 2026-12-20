"""Regression tests for the offline HTML link check."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_internal_links as links
from check_archived_releases import check_fragments


class InternalLinksTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.sites = {"en": root / "docs", "zh-cn": root / "docs-zh"}
        self.write("index.html", '<a name="legacy"></a>')
        self.write("index.html", '<h1 id="示例">Example</h1>', "zh-cn")

    def write(self, name, text, lang="en"):
        page = self.sites[lang] / name
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(text, encoding="utf-8")

    def check(self, **kwargs):
        return links.check_site(self.sites, {"v0.5.0"}, kwargs.get("fragments", set()),
                                kwargs.get("published", set()))

    def test_nested_page_and_cross_language_links(self):
        self.write("guide/demo.html", """
            <a href="../index.html?src=guide#legacy"></a><a href="#part"></a>
            <h2 id="part"></h2><a href="https://example.net/unknown"></a>
            <a href="https://www.uplift-modeling.com/zh-cn/latest/#%E7%A4%BA%E4%BE%8B"></a>
            <link href="/zh-cn/test-version/index.html" rel="alternate">
            <img src="data:image/png;base64,AA=="><a href="mailto:user@example.net"></a>
        """)
        self.assertEqual(self.check(), [])

    def test_missing_links_include_source_and_target(self):
        self.write("api/demo.html", """
            <a href="../index.html#missing"></a>
            <a href="//www.uplift-modeling.com/en/latest/missing.html"></a>
            <a href="https://scikit-uplift.readthedocs.io/en/v9.0.0/index.html"></a>
            <a href="/zh-cn/latest/index.html#legacy"></a>
        """)
        errors = self.check()
        self.assertEqual(len(errors), 4)
        self.assertTrue(all(error.startswith("en/api/demo.html: ") for error in errors))
        self.assertIn("../index.html#missing (missing anchor)", "\n".join(errors))

    def test_resources_and_downloads(self):
        self.write("index.html", """
            <link rel="stylesheet" href="_static/custom.css?v=2"><script src="bad.js"></script>
            <img src="demo.png" srcset="demo.png 1x, large.png 2x">
            <a download href="demo.ipynb"></a><form action="search.html"></form>
        """)
        self.write("demo.png", "")
        errors = self.check()
        self.assertEqual(len(errors), 5)
        for name in ("custom.css", "bad.js", "large.png", "demo.ipynb", "search.html"):
            self.assertIn(name, "\n".join(errors))

    def test_404_must_work_below_the_version_root(self):
        self.write("404.html", '<a href="index.html"></a><a href="/en/test-version/index.html"></a>')
        self.assertEqual(self.check(), ["en/404.html: index.html (relative link breaks on a nested 404)"])

    @patch.object(links.subprocess, "check_output")
    def test_tracked_pages_in_both_languages(self, git):
        git.side_effect = [
            "api/demo.rst\nchangelog.md\ntutorials/demo.nblink\nmaintenance/README.md\n"
            "AGENTS.md\nReadme.rst\nlocale/zh_CN/LC_MESSAGES/install.po\n"
            "locale/zh_CN/LC_MESSAGES/sphinx.po\nlocale/zh_CN/tutorials.json",
            b'{"demo": {}}',
        ]
        self.assertEqual(links.source_pages("fixture-release"), {
            ("en", "api/demo.html"), ("en", "changelog.html"), ("en", "tutorials/demo.html"),
            ("zh-cn", "install.html"), ("zh-cn", "tutorials.html"), ("zh-cn", "tutorials/demo.html"),
        })

    def test_unlinked_published_page(self):
        self.assertEqual(self.check(published={("en", "api/old.html")}),
                         ["en/api/old.html: published page removed"])

    @patch.object(links, "source_pages", return_value={("en", "api/models/index.html")})
    def test_archive_must_match_the_page_and_fragment(self, source_pages):
        prefix = "/en/v0.5.0/api/"
        target = prefix + "models/index.html#TwoModels"
        self.write("changelog.html", f'<a href="{prefix}models.html"></a><a href="{target}"></a>')
        self.assertEqual(len(self.check()), 2)
        self.assertEqual(self.check(fragments={target}),
                         [f"en/changelog.html: {prefix}models.html (page missing from release tag)"])
        source_pages.assert_called_with("refs/tags/v0.5.0")

    def test_archived_ids_are_checked_against_rendered_html(self):
        root = self.sites["en"]
        self.write("v0.5.0/html/api.html", '<h1 id="good"></h1>')
        inventory = root / "inventory.txt"
        inventory.write_text("/en/v0.5.0/api.html#good\n")
        check_fragments(root, inventory)
        inventory.write_text("/en/v0.5.0/api.html#missing\n")
        with self.assertRaisesRegex(AssertionError, "missing"):
            check_fragments(root, inventory)
