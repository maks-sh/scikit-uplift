"""Exercise the dev upload checks without a network or a Sphinx build."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import check_dev_docs as checks


SHA = "a" * 40
VERSION = "0.8.1.dev4+gaaaaaaa"
PAGE = f"""
<head><meta name="robots" content="noindex, follow"></head>
<body>
<aside class="dev-notice" data-revision="{SHA}" data-version="{VERSION}">
<a href="{checks.ORIGIN}/zh-cn/latest/">已发布版本</a>
<a href="{checks.ORIGIN}/en/dev/">English</a>
</aside>
<a href="{checks.ORIGIN}/en/dev/api/index.html">API</a>
<a href="https://example.org/en/latest/api/index.html">External API</a>
</body>"""


class DevDocsTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.html = Path(directory.name) / "html"
        self.archive = Path(directory.name) / "htmlzip"
        self.html.mkdir()
        self.archive.mkdir()
        for name in ("index.html", "404.html", "search.html"):
            (self.html / name).write_text(PAGE.replace(checks.ORIGIN + "/en/dev/", "/en/dev/"), encoding="utf-8")
        self.index = self.archive / "index.html"
        self.index.write_text(PAGE, encoding="utf-8")

    def check(self):
        return checks.check_output(self.html, "zh-cn", SHA, VERSION)

    def test_english_notice(self):
        page = PAGE.replace("/en/dev/", "/zh-cn/dev/").replace("/zh-cn/latest/", "/en/latest/")
        checks.check_page("index.html", page, "en", SHA, VERSION, archive=False)

    def test_generated_pages(self):
        module = self.html / "_modules/sklift.html"
        module.parent.mkdir()
        module.write_text(PAGE, encoding="utf-8")
        self.assertEqual(self.check(), 4)
        robots = '<meta name="robots" content="noindex, follow">'
        for old, new in (
            (robots, ""), (robots, robots * 2), ("noindex", "index"),
            ("</head>", '<link rel="canonical"></head>'),
            ("</head>", '<link rel="alternate" hreflang="en"></head>'),
            ("</body>", '<script>gtag("config","G-FGKE2YFGYT")</script></body>'),
            ("dev-notice", ""), (SHA, SHA[:8]), (VERSION, "0.8.0"),
            ("zh-cn/latest/", "en/latest/"), ('/en/dev/"', '/zh-cn/dev/"'),
            ("/en/dev/api/", "/en/latest/api/"), ("/en/dev/api/", "/en/stable/api/"),
        ):
            with self.subTest(change=new), self.assertRaisesRegex(ValueError, "sklift.html"):
                module.write_text(PAGE.replace(old, new), encoding="utf-8")
                self.check()

    def test_unexpected_files_and_missing_pages(self):
        for name in ("robots.txt", "pages.xml", "sitemap.xml"):
            path = self.html / name
            path.touch()
            with self.assertRaisesRegex(ValueError, name):
                self.check()
            path.unlink()
        (self.html / "404.html").unlink()
        with self.assertRaisesRegex(ValueError, "404.html"):
            self.check()

    def test_archive_formats(self):
        def check():
            return checks.check_output(self.archive, "zh-cn", SHA, VERSION, archive=True)

        self.assertEqual(check(), 1)
        self.index.unlink()
        for prefix in ("", "scikit-uplift-dev/"):
            with ZipFile(self.archive / "index.zip", "w") as bundle:
                bundle.writestr(prefix + "index.html", PAGE)
            self.assertEqual(check(), 1)
            with ZipFile(self.archive / "index.zip", "a") as bundle:
                bundle.writestr(prefix + "other.html", PAGE.replace(checks.ORIGIN, ""))
            with self.assertRaisesRegex(ValueError, "other.html"):
                check()

    def test_package_version_matches_checkout(self):
        checks.check_version("0.8.0", SHA, "v0.8.0-0-gaaaaaaa")
        checks.check_version(VERSION, SHA, "v0.8.0-4-gaaaaaaa")
        for version in ("0+unknown", "0.8.0", "0.8.1.dev3+gaaaaaaa", "0.8.1.dev4+gbbbbbbb"):
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, "version"):
                checks.check_version(version, SHA, "v0.8.0-4-gaaaaaaa")

    @patch.dict("os.environ", READTHEDOCS_LANGUAGE="zh-cn", READTHEDOCS_VERSION="dev",
                READTHEDOCS_GIT_COMMIT_HASH=SHA)
    @patch.object(checks.subprocess, "check_output", return_value="b" * 40)
    def test_wrong_revision(self, _head):
        with self.assertRaisesRegex(ValueError, "HEAD"):
            checks.check_build(self.html, self.archive)
