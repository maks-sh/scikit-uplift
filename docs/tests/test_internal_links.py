"""Regression tests for the offline HTML link check."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bs4 import BeautifulSoup

import check_internal_links as links
from check_archived_releases import archive_targets, build_native_targets, check_archive_targets
from check_guide_anchors import ArchiveGuideAnchors, check_citation_urls


class ArchiveGuideTest(unittest.TestCase):
    def test_examples_permalink_stays_in_its_chapter(self):
        def chapter(name, key, target):
            return (f'<span id="document-user_guide/{name}"></span>'
                    f'<section id="{key}"><h6>Python examples'
                    f'<a class="headerlink" href="#{target}">¶</a></h6></section>')

        intro = chapter("introduction/index", "python-examples", "python-examples")
        for key, target, problem in (
            ("python-examples", "python-examples", "Duplicate"),
            ("qini-examples", "python-examples", "Misplaced"),
        ):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, problem):
                ArchiveGuideAnchors().feed(intro + chapter("metrics/qini-curve", key, target))
        ArchiveGuideAnchors().feed(intro + chapter("metrics/qini-curve", "qini-examples", "qini-examples"))


class GuideCitationsTest(unittest.TestCase):
    def test_registry_covers_sections_and_rubrics_but_stops_before_credits(self):
        citation = '<p><a class="external" href="https://example.org/study#page=3">Paper</a></p>'
        credits = '<section id="credits"><a class="external" href="https://example.org/author">Author</a></section>'
        for block in (
            f'<section id="references">{citation}</section>',
            f'<p class="rubric" id="references">参考文献</p>{citation}',
        ):
            with self.subTest(block=block):
                main = BeautifulSoup(block + credits, "html.parser")
                check_citation_urls(main, "index.html", {"https://example.org/study"})
                with self.assertRaisesRegex(AssertionError, "example.org/study"):
                    check_citation_urls(main, "index.html", set())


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
        return links.check_site(self.sites, {"v0.5.0"}, kwargs.get("archived", set()),
                                kwargs.get("published", set()), backport=kwargs.get("backport", False),
                                dev=kwargs.get("dev", False))

    def test_nested_page_and_cross_language_links(self):
        self.write("guide/demo.html", """
            <a href="../index.html?src=guide#legacy"></a><a href="#part"></a>
            <h2 id="part"></h2><a href="https://example.net/unknown"></a>
            <a href="https://www.uplift-modeling.com/zh-cn/latest/#%E7%A4%BA%E4%BE%8B"></a>
            <link href="/zh-cn/test-version/index.html" rel="alternate">
            <img src="data:image/png;base64,AA=="><a href="mailto:user@example.net"></a>
        """)
        self.assertEqual(self.check(), [])

    def test_dev_links_require_an_explicit_preview_and_real_destinations(self):
        self.write("guide.html", '<a href="/zh-cn/dev/#示例"></a><a href="/en/dev/#missing"></a>')
        self.assertEqual(sum("unknown documentation version" in error for error in self.check()), 2)
        self.assertEqual(self.check(dev=True), ["en/guide.html: /en/dev/#missing (missing anchor)"])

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

    @patch("check_release_canonicals.release_tags", return_value=["v0.7.1"])
    def test_only_backport_tags_defer_public_aliases(self, _tags):
        for kind, name, expected in (("tag", "v0.6.1", True), ("tag", "v0.7.1", True),
                                     ("tag", "v0.8.0", False), ("branch", "master", False),
                                     ("branch", "v0.6.1", False)):
            with patch.dict("os.environ", GITHUB_REF_TYPE=kind, GITHUB_REF_NAME=name):
                self.assertEqual(links.is_backport_tag("docs-release"), expected)

    @patch("builtins.print")
    def test_backport_reports_both_aliases_but_still_checks_local_links(self, output):
        self.write("guide.html", """
            <a href="/en/latest/index.html#new-on-site"></a>
            <a href="/en/stable/index.html#legacy"></a>
            <a href="index.html#missing"></a>
        """)
        self.assertEqual(len(self.check()), 2)
        self.assertEqual(self.check(backport=True), ["en/guide.html: index.html#missing (missing anchor)"])
        output.assert_any_call("  en/guide.html -> https://www.uplift-modeling.com/en/latest/index.html#new-on-site")
        output.assert_any_call("  en/guide.html -> https://www.uplift-modeling.com/en/stable/index.html#legacy")

    @patch("builtins.print")
    def test_backport_checklist_preserves_source_host_query_and_fragment(self, output):
        urls = ["https://uplift-modeling.com/en/latest/?from=guide#part",
                "https://scikit-uplift.readthedocs.io/en/latest/?from=guide#part",
                "https://uplift-modeling.com/en/latest/?from=api#part"]
        for source in ("guide.html", "api/index.html"):
            self.write(source, "".join(f'<a href="{url}"></a>' for url in urls))
        self.assertEqual(self.check(backport=True), [])
        for source in ("guide.html", "api/index.html"):
            for url in urls:
                output.assert_any_call(f"  en/{source} -> {url}")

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

    def test_404_cannot_climb_out_of_arbitrarily_deep_urls(self):
        self.write("404.html", """
            <a href="../../../en/latest/index.html"></a>
            <a href="https://www.uplift-modeling.com/en/latest/"></a>
            <a id="help" href="#help"></a>
        """)
        self.assertEqual(self.check(), [
            "en/404.html: ../../../en/latest/index.html (relative link breaks on a nested 404)"
        ])

    def test_ci_only_targets_are_not_public(self):
        self.write(".doctrees/cached.html", '<a href="unrelated.html"></a>')
        self.write(".doctrees/nbsphinx/demo.ipynb", "")
        self.write("index.html", """
            <a href=".doctrees/cached.html"></a>
            <a href=".doctrees/nbsphinx/demo.ipynb"></a>
            <a href="https://www.uplift-modeling.com/en/test-version/index.html"></a>
            <a href="https://docs.example.org/en/test-version/index.html"></a>
        """)
        errors = self.check()
        self.assertEqual(len(errors), 3)
        self.assertEqual(sum("private Sphinx cache" in error for error in errors), 2)
        self.assertIn("test version on public host", "\n".join(errors))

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

    def test_published_move_requires_real_target_and_direct_links(self):
        old = "user_guide/models/classification.html"
        published = {("en", old)}
        self.write("user_guide/models/index.html", "", "zh-cn")
        self.assertEqual(self.check(published=published), [f"en/{old}: published page removed"])
        self.write("user_guide/models/index.html", "")
        self.assertEqual(self.check(published=published), [])
        self.write("index.html", f'<a href="/en/latest/{old}"></a>')
        self.assertEqual(self.check(published=published),
                         [f"en/index.html: /en/latest/{old} (missing HTML page)"])

    @patch.object(links, "source_pages", return_value={("en", "api/models/index.html")})
    def test_archive_must_match_the_page_and_fragment(self, source_pages):
        prefix = "/en/v0.5.0/api/"
        target = prefix + "models/index.html#TwoModels"
        self.write("changelog.html", f'<a href="{prefix}models.html"></a><a href="{target}"></a>')
        self.assertEqual(len(self.check()), 2)
        self.assertEqual(self.check(archived={target}),
                         [f"en/changelog.html: {prefix}models.html (page missing from release tag)"])
        source_pages.assert_called_with("refs/tags/v0.5.0")

    @patch.object(links, "source_pages", return_value=set())
    def test_generated_archive_files_and_missing_assets(self, _sources):
        self.write("index.html", """
            <a href="/en/v0.5.0/search.html"></a><a href="/en/v0.5.0/genindex.html"></a>
            <img src="/en/v0.5.0/_static/sklift-logo.png">
            <img src="/en/v0.5.0/_static/missing.png">
            <a href="/en/v0.5.0/missing.html"></a>
        """)
        errors = self.check(archived=archive_targets())
        self.assertEqual(len(errors), 2)
        self.assertIn("missing.png", "\n".join(errors))
        self.assertIn("missing.html", "\n".join(errors))

    @patch("check_archived_releases.subprocess.run")
    @patch("check_archived_releases.subprocess.check_output", return_value="commit")
    @patch("check_archived_releases.checkout_release")
    def test_native_targets_build_once_per_tag_and_language(self, checkout, git, build):
        output = self.sites["en"]
        targets = {"/en/v0.7.1/search.html", "/en/v0.8.0/search.html",
                   "/en/v0.8.0/index.html#example", "/zh-cn/v0.8.0/index.html#示例"}
        build_native_targets(output, targets, {"v0.7.1"})
        self.assertEqual(checkout.call_count, 2)
        self.assertEqual(build.call_count, 2)
        self.assertIn("refs/tags/v0.8.0^{commit}", git.call_args.args[0])
        for call, language in zip(build.call_args_list, ("en", "zh-cn")):
            self.assertIn("sphinx", call.args[0])
            self.assertIn("-W", call.args[0])
            self.assertEqual(call.kwargs["env"]["READTHEDOCS_LANGUAGE"], language)
        self.write("v0.8.0/html/index.html", '<h1 id="example"></h1>')
        self.write("v0.8.0/html-zh-cn/index.html", '<h1 id="示例"></h1>')
        check_archive_targets(output, {target for target in targets if "#" in target})

    def test_missing_file_cannot_be_added_to_archive_inventory(self):
        with self.assertRaisesRegex(AssertionError, "absent.png"):
            check_archive_targets(self.sites["en"], {"/en/v0.5.0/_static/absent.png"})

    def test_archived_ids_are_checked_against_rendered_html(self):
        root = self.sites["en"]
        self.write("v0.5.0/html/api.html", '<h1 id="good"></h1>')
        inventory = root / "inventory.txt"
        inventory.write_text("/en/v0.5.0/api.html#good\n")
        check_archive_targets(root, archive_targets(inventory))
        inventory.write_text("/en/v0.5.0/api.html#missing\n")
        with self.assertRaisesRegex(AssertionError, "missing"):
            check_archive_targets(root, archive_targets(inventory))
