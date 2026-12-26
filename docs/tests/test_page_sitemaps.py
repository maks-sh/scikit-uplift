"""Exercise incremental Sphinx builds in a temporary output directory."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from xml.etree import ElementTree as ET

from docs._ext.page_sitemaps import write_sitemap


BASE = "https://www.uplift-modeling.com/en/latest/"


@patch.dict("os.environ", READTHEDOCS_VERSION="latest")
class PageSitemapsTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.app = SimpleNamespace(
            srcdir=root, outdir=root / "html",
            builder=SimpleNamespace(name="html", get_target_uri=lambda name: name + ".html"),
            config=SimpleNamespace(language="en", html_baseurl=BASE, chinese_tutorials={}),
            env=SimpleNamespace(found_docs={"index", "404"}),
        )
        self.app.outdir.mkdir()
        (self.app.outdir / "index.html").touch()
        self.output = self.app.outdir / "pages.xml"

    def test_incremental_build_ignores_leftover_html(self):
        write_sitemap(self.app, None, [])
        original = self.output.read_bytes()
        self.app.env.found_docs.add("guide")
        (self.app.outdir / "guide.html").touch()
        write_sitemap(self.app, None, [])
        locations = ET.parse(self.output).findall(".//{*}loc")
        self.assertCountEqual([loc.text for loc in locations], [BASE + "guide.html", BASE + "index.html"])
        self.app.env.found_docs.remove("guide")
        write_sitemap(self.app, None, [])
        self.assertEqual(self.output.read_bytes(), original)

    def test_chinese_link_requires_reviewed_page_and_catalog(self):
        catalog = self.app.srcdir / "locale/zh_CN/LC_MESSAGES/index.po"
        catalog.parent.mkdir(parents=True)
        catalog.touch()
        write_sitemap(self.app, None, [])
        self.assertFalse(ET.parse(self.output).findall(".//{*}link"))
        write_sitemap(self.app, None, ["index"])
        links = ET.parse(self.output).findall(".//{*}link")
        self.assertCountEqual([link.get("hreflang") for link in links], ["en", "zh-CN"])
        catalog.unlink()
        write_sitemap(self.app, None, ["index"])
        self.assertFalse(ET.parse(self.output).findall(".//{*}link"))

    def test_removing_a_tutorial_translation_preserves_the_other_pair(self):
        (self.app.srcdir / "tutorials").mkdir()
        (self.app.outdir / "tutorials").mkdir()
        for name in ("tutorials/demo", "tutorials/demo-ru"):
            self.app.env.found_docs.add(name)
            (self.app.srcdir / (name + ".nblink")).touch()
            (self.app.outdir / (name + ".html")).touch()
        self.app.config.chinese_tutorials = {"tutorials/demo": {}}
        write_sitemap(self.app, None, [])
        self.assertIn(b"zh-CN", self.output.read_bytes())
        self.app.config.chinese_tutorials.clear()
        write_sitemap(self.app, None, [])
        links = ET.parse(self.output).findall(".//{*}link")
        self.assertCountEqual([link.get("hreflang") for link in links], ["en", "ru"] * 2)

    def test_reused_directory_drops_map_outside_latest(self):
        for version in ("stable", "v0.8.0"):
            with self.subTest(version=version), patch.dict("os.environ", READTHEDOCS_VERSION=version):
                self.output.touch()
                write_sitemap(self.app, None, [])
                self.assertFalse(self.output.exists())

    def test_incomplete_build_cannot_publish_a_map(self):
        write_sitemap(self.app, RuntimeError(), [])
        self.assertFalse(self.output.exists())
        self.app.env.found_docs.add("missing")
        with self.assertRaisesRegex(FileNotFoundError, "missing.html"):
            write_sitemap(self.app, None, [])
        self.assertFalse(self.output.exists())
