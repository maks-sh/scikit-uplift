"""Exercise the operator preflight without contacting RTD."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_rtd_robots as checks


def page(*slugs, count=None, more=False):
    versions = [{"slug": slug, "identifier": slug, "type": "branch",
                 "active": True, "hidden": slug != "latest"} for slug in slugs]
    return json.dumps({"count": len(slugs) if count is None else count,
                       "next": "next" if more else None, "results": versions}).encode()


class RobotsTest(unittest.TestCase):
    def setUp(self):
        self.policy = checks.ROBOTS.read_text(encoding="utf-8")
        self.en = page("latest", "docs-navigation-preview")
        self.zh = page("latest")

    def check(self, policy, planned=(), pages=None):
        with patch.object(checks, "fetch", side_effect=pages or [self.en, self.zh]):
            return checks.check(policy, planned)

    def test_before_and_after_hidden_dev_activation(self):
        self.check(self.policy)
        self.check(self.policy, pages=[page("latest", "docs-navigation-preview", "dev"), page("latest", "dev")])
        with self.assertRaises(ValueError):
            self.check(self.policy.replace("Disallow:", "Disallow: /en/dev/\nDisallow:"))
        with self.assertRaises(ValueError):
            self.check(self.policy.replace("/en/docs-navigation-preview/", "/"))

    def test_version_and_latest_page_sitemaps_are_required(self):
        for path in ("sitemap.xml", "en/latest/pages.xml", "zh-cn/latest/pages.xml"):
            directive = f"Sitemap: {checks.ORIGIN}/{path}"
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "Sitemap"):
                self.check(self.policy.replace(directive, ""))

    def test_image_rules_are_required_and_limited_to_dev(self):
        for lang in ("en", "zh-cn"):
            for path in ("_images/", "_static/*.png", "_static/*.svg"):
                rule = f"Disallow: /{lang}/dev/{path}"
                self.assertIn(rule, self.policy)
                for replacement in ("", rule.replace("dev/", "latest/"), f"Disallow: /{lang}/dev/_static/"):
                    with self.subTest(rule=rule, replacement=replacement), self.assertRaises(ValueError):
                        self.check(self.policy.replace(rule, replacement))
            with self.assertRaisesRegex(ValueError, "Unsafe Disallow"):
                self.check(self.policy, [f"/{lang}/dev/_images/"])

    def test_dev_images_are_blocked_but_pages_and_theme_code_are_crawlable(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("index.html", "_images/plot.png", "_static/logo.webp", "_static/css/fonts/icon.svg",
                         "_static/js/menu.js", "_static/css/theme.css"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            for lang in ("en", "zh-cn"):
                checks.check_images(root, lang)
                for name in ("logo.webp", "_static/plot.PNG", "_images/chapter.html", "_static/chart.png.js"):
                    with self.subTest(name=name, lang=lang):
                        path = root / name
                        path.touch()
                        with self.assertRaisesRegex(ValueError, name):
                            checks.check_images(root, lang)
                        path.unlink()

    def test_new_chinese_version_needs_a_rule_before_activation(self):
        path = "/zh-cn/preview/"
        pages = [self.en, page("latest", count=2, more=True), page("preview", count=2)]
        with self.assertRaisesRegex(ValueError, path):
            self.check(self.policy, [path])
        with self.assertRaisesRegex(ValueError, path):
            self.check(self.policy, pages=pages)
        updated = self.policy.replace("Sitemap:", f"Disallow: {path}\nSitemap:", 1)
        self.check(updated, [path])
        self.check(updated, pages=pages)

    def test_visible_branch_cannot_be_blocked_in_place(self):
        path = "/zh-cn/preview/"
        visible = page("latest", "preview").replace(b'"hidden": true', b'"hidden": false')
        policy = self.policy.replace("Sitemap:", f"Disallow: {path}\nSitemap:", 1)
        with self.assertRaisesRegex(ValueError, "active and visible"):
            self.check(policy, [path], pages=[self.en, visible])

    def test_incomplete_inventory_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "incomplete inventory"):
            self.check(self.policy, pages=[self.en, page("latest", count=2)])

    def test_visible_dev_is_rejected(self):
        visible = page("latest", "dev").replace(b'"hidden": true', b'"hidden": false')
        with self.assertRaisesRegex(ValueError, "hidden dev branch"):
            self.check(self.policy, pages=[self.en, visible])

    def test_root_must_serve_the_same_file_as_english_latest(self):
        policy = self.policy.encode()
        with patch.object(checks, "fetch", side_effect=[policy, b"# autogenerated"]):
            with self.assertRaisesRegex(ValueError, "/robots.txt differs"):
                checks.check_live(policy)
