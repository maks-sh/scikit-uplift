"""Exercise the dev upload checks without a network or a Sphinx build."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import check_dev_docs as checks


SHA = "a" * 40
VERSION = "0.8.1.dev4+gaaaaaaa"
PAGE = f"""
<head><meta name="robots" content="noindex, follow, noimageindex"></head>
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
        robots = '<meta name="robots" content="noindex, follow, noimageindex">'
        for old, new in (
            (robots, ""), (robots, robots * 2), ("noindex", "index"), (", noimageindex", ""),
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

    def test_download_keeps_filename_and_original_bytes_without_a_public_url(self):
        source = self.html.parent / "demo.ipynb"
        source.write_bytes(b"{}")
        directory = "a" * 32
        link = (f'<a download="demo.ipynb" data-sphinx-dir="{directory}" '
                'href="data:application/octet-stream;base64,e30=">Download</a>')
        copy = self.archive / "_downloads" / directory / source.name
        copy.parent.mkdir(parents=True)
        copy.write_bytes(source.read_bytes())

        def check(download):
            (self.html / "lesson.html").write_text(PAGE.replace("</body>", download + "</body>"), encoding="utf-8")
            return checks.check_output(self.html, "zh-cn", SHA, VERSION, sources={"lesson.html": (source,)},
                                       offline=self.archive)

        self.assertEqual(check(link), 4)
        with self.assertRaisesRegex(ValueError, "offline copy"):
            check(link.replace(directory, "b" * 32))
        for bad in ("", link * 2, link.replace("demo", "other"), link.replace("e30=", "e10="),
                    link.replace("data-sphinx-dir", "other"), link.replace(directory, "../other"),
                    link + '<a href="../_downloads/hash/demo.ipynb">Copy</a>'):
            with self.subTest(link=bad), self.assertRaisesRegex(ValueError, "lesson.html"):
                check(bad)

    def test_each_metrics_download_must_match_its_source(self):
        first, second = self.html.parent / "a.py", self.html.parent / "b.py"
        first.write_bytes(b"a")
        second.write_bytes(b"b")
        a = '<a download="a.py" href="data:application/octet-stream;base64,YQ==">A</a>'
        b = '<a download="b.py" href="data:application/octet-stream;base64,Yg==">B</a>'

        def check(links):
            page = PAGE.replace("</body>", links + "</body>")
            checks.check_page("metrics.html", page, "zh-cn", SHA, VERSION, archive=False, sources=(first, second))

        check(a + b)
        for bad in (a, a + a, a + b + b, a + b.replace("Yg==", "YQ==")):
            with self.subTest(links=bad), self.assertRaisesRegex(ValueError, "metrics.html"):
                check(bad)

    @patch.object(checks.subprocess, "check_output")
    def test_new_image_rule_must_ship_before_the_image(self, git):
        image = self.html / "_static/logo.webp"
        image.parent.mkdir()
        image.touch()
        ref = "origin/docs-release"
        git.side_effect = [b"", b"robots.txt", "Disallow: /en/dev/_static/*.webp",
                           b"robots.txt", "Disallow: /zh-cn/dev/_static/*.webp"]
        checks.check_deployed_images(self.html, "zh-cn", ref)
        with self.assertRaisesRegex(ValueError, "logo.webp"):
            checks.check_deployed_images(self.html, "zh-cn", ref)
        checks.check_deployed_images(self.html, "zh-cn", ref)

    def test_standalone_downloads_fail_the_build(self):
        for name in ("tutorials/demo.ipynb", "_downloads/hash/demo.ipynb", "_downloads/hash/other.txt",
                     "demo.ZIP", "demo.pdf", "demo.epub", "demo.py", "CITATION.bib"):
            path = self.html / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "standalone"):
                self.check()
            path.unlink()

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

    def test_rtd_post_build_only_withholds_validated_dev_archives(self):
        job = Path(__file__).with_name("prepare_dev_upload.sh").resolve()
        self.assertIn(f"- sh docs/tests/{job.name}", (checks.PROJECT / ".readthedocs.yml").read_text(encoding="utf-8"))
        root = self.html.parent
        output = root / "output"
        bundle = output / "htmlzip" / "docs.zip"
        bundle.parent.mkdir(parents=True)
        bundle.touch()
        # Run the actual job in an isolated checkout with a stand-in for the HTML validator.
        validator = root / "docs/tests/check_dev_docs.py"
        validator.parent.mkdir(parents=True)
        validator.write_text("raise SystemExit(1)", encoding="utf-8")

        def run(version):
            env = dict(os.environ, READTHEDOCS_VERSION=version, READTHEDOCS_OUTPUT=str(output), TMPDIR=str(root))
            return subprocess.run(["sh", job], cwd=root, env=env).returncode

        for version in ("latest", "stable", "v0.8.0"):
            self.assertEqual(run(version), 0)
            self.assertTrue(bundle.is_file())
        self.assertNotEqual(run("dev"), 0)
        self.assertTrue(bundle.is_file())
        validator.write_text("raise SystemExit(0)", encoding="utf-8")
        self.assertEqual(run("dev"), 0)
        self.assertFalse(bundle.parent.exists())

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
