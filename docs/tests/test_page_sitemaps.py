"""Exercise incremental Sphinx builds in a temporary output directory."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from xml.etree import ElementTree as ET

from check_sitemaps import check_llms_links, check_menu_paths
from docs._ext.page_sitemaps import write_sitemap


BASE = "https://www.uplift-modeling.com/en/latest/"
CHINESE = "https://www.uplift-modeling.com/zh-cn/latest/"


class LLMsIndexTest(unittest.TestCase):
    def test_only_published_pages_in_either_language(self):
        pages = {BASE + "index.html", CHINESE + "index.html"}
        check_llms_links("\n".join(f"- [Guide]({url})" for url in pages), pages)
        for entry in ("", "- [Missing URL]", f"- [Old page]({BASE}removed.html)",
                      "- [Preview](https://www.uplift-modeling.com/en/dev/index.html)"):
            with self.subTest(entry=entry), self.assertRaisesRegex(ValueError, "llms.txt"):
                check_llms_links(entry, pages)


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

    def test_menu_rejects_missing_and_untranslated_pages(self):
        menu = self.app.outdir / "version-menu.js"
        menu.write_text('install(window, new Set(["404.html"]));', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, r"missing translations .*index\.html.*unexpected .*404\.html"):
            check_menu_paths(menu, {"index.html"})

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
        self.assertCountEqual([(a.get("hreflang"), a.get("href")) for a in links], [
            ("en", BASE + "index.html"), ("zh-CN", CHINESE + "index.html"),
        ])
        catalog.unlink()
        write_sitemap(self.app, None, ["index"])
        self.assertFalse(ET.parse(self.output).findall(".//{*}link"))

    def test_chinese_map_finds_russian_tutorial_in_english_sources(self):
        self.app.config.language = "zh_CN"
        self.app.config.html_baseurl = CHINESE
        self.app.config.chinese_tutorials = {"tutorials/demo": {}}
        self.app.env.found_docs = {"tutorials/demo"}
        (self.app.srcdir / "tutorials").mkdir()
        (self.app.srcdir / "tutorials/demo-ru.nblink").touch()
        (self.app.outdir / "tutorials").mkdir()
        (self.app.outdir / "tutorials/demo.html").touch()
        write_sitemap(self.app, None, [])
        row, = ET.parse(self.output).getroot()
        self.assertEqual(row.findtext("{*}loc"), CHINESE + "tutorials/demo.html")
        self.assertCountEqual([(a.get("hreflang"), a.get("href")) for a in row.findall("{*}link")], [
            ("en", BASE + "tutorials/demo.html"), ("zh-CN", CHINESE + "tutorials/demo.html"),
            ("ru", BASE + "tutorials/demo-ru.html"),
        ])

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
        write_sitemap(self.app, None, [])
        write_sitemap(self.app, RuntimeError(), [])
        self.assertFalse(self.output.exists())
        write_sitemap(self.app, None, [])
        self.app.env.found_docs.add("missing")
        with self.assertRaisesRegex(FileNotFoundError, "missing.html"):
            write_sitemap(self.app, None, [])
        self.assertFalse(self.output.exists())

    def test_singlehtml_drops_previous_map(self):
        write_sitemap(self.app, None, [])
        self.app.builder.name = "singlehtml"
        write_sitemap(self.app, None, [])
        self.assertFalse(self.output.exists())
