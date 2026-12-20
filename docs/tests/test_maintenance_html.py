"""Check published HTML contracts using small reproductions of archived RTD pages.

Run with ``python -m unittest discover -s docs/tests -p 'test_maintenance_html.py'``.
The fixtures retain the relevant markup from the public v0.6.0 404 and
v0.1.2 API pages inspected on 2026-12-20; no network access is required.
"""

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from bs4 import BeautifulSoup


PROJECT = Path(__file__).resolve().parents[2]
PROCESSOR = PROJECT / "docs/maintenance/fix_html.py"
ORIGIN = "https://www.uplift-modeling.com"


# Real archived 404s combine relative menu/assets with an absolute latest
# homepage in the body. Serve this same HTML at arbitrary missing request URLs.
ARCHIVE_404 = """<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8">
<title>404 Page Not Found — scikit-uplift 0.6.0 documentation</title>
<link rel="canonical" href="https://www.uplift-modeling.com/en/v0.6.0/404.html">
<link rel="stylesheet" href="_static/css/theme.css">
<link rel="index" href="genindex.html" title="Index">
<script id="documentation_options" data-url_root="./"
        src="_static/documentation_options.js"></script>
<script>var DOCUMENTATION_OPTIONS = {URL_ROOT: './', VERSION: '0.6.0'};</script>
<script async src="/_/static/javascript/readthedocs-addons.js"></script>
</head><body>
<nav><a id="home" href="index.html">scikit-uplift</a>
<a id="api" href="api/index.html">API</a>
<a id="guide" href="user_guide/index.html">User Guide</a>
<a id="install" href="install.html">Installation</a></nav>
<form id="rtd-search-form" action="search.html" method="get"><input name="q"></form>
<main role="main"><section id="page-not-found">
<h1>404 Page Not Found<a class="headerlink" href="#page-not-found">¶</a></h1>
<a class="image-reference" href="_images/sklift_404.png">
<img alt="404 Page not found" src="_images/sklift_404.png"
     srcset="_images/sklift_404.png 1x, _images/sklift_404_2x.png 2x"></a>
<p>Sorry, we couldn’t find that page.</p>
<p>Try using the search box or go to the
<a id="body-home" href="https://www.uplift-modeling.com/en/latest/index.html">homepage</a>.</p>
<a id="external" href="https://example.org/help">External help</a>
<a id="email" href="mailto:docs@example.org">Contact</a>
</section></main>
</body></html>
"""


# Old Sphinx/RTD inserted a latest canonical even though the archived API
# content and its working links use a different layout and function names.
ARCHIVE_API = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Metrics (sklift.metrics) — scikit-uplift 0.1.2 documentation</title>
<script id="documentation_options" data-url_root="../"
        src="../_static/documentation_options.js"></script>
<link rel="next" href="viz.html" title="Visualization (sklift.viz)">
<!-- Always link to the latest version, as canonical. -->
<link rel="canonical" href="https://scikit-uplift.readthedocs.io/en/latest/api/metrics.html">
</head><body><nav><a href="../index.html">scikit-uplift</a></nav>
<main role="main"><section id="module-sklift.metrics.metrics">
<h1>Metrics (sklift.metrics)</h1>
<dl><dt id="sklift.metrics.metrics.auqc"><code>auqc(y_true, uplift, treatment)</code>
<a href="../_modules/sklift/metrics/metrics.html#auqc">[source]</a></dt>
<dd>Compute Area Under the Qini Curve (aka Qini coefficient) from prediction scores.</dd></dl>
<p><a href="viz.html#module-sklift.viz">Visualization</a></p>
</section></main></body></html>
"""


def html(path):
    return BeautifulSoup(path.read_bytes(), "html.parser")


class MaintenanceHtmlTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="sklift-maintenance-test-")
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        self.site = self.directory / "published-html"
        self.site.mkdir()
        self.script = self.directory / "version-menu.js"
        self.script.write_text("// version menu fixture\n", encoding="utf-8")

    def write(self, name, content):
        path = self.site / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
        return path

    def process(self, version="v0.6.0", origin=ORIGIN):
        result = subprocess.run(
            [sys.executable, str(PROCESSOR), str(self.site), "--version", version,
             "--origin", origin, "--script", str(self.script)],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def add_404_targets(self):
        for name in ("index.html", "install.html", "search.html", "genindex.html",
                     "api/index.html", "user_guide/index.html"):
            self.write(name, "<!DOCTYPE html><html><head><title>Existing document</title>"
                       "</head><body>Existing archived document.</body></html>")
        for name in ("_static/css/theme.css", "_static/documentation_options.js",
                     "_images/sklift_404.png", "_images/sklift_404_2x.png"):
            self.write(name, b"unchanged archived asset\n")

    def assert_version_script(self, page, version):
        scripts = page.select('script[src$="/version-menu.js"]')
        self.assertEqual(len(scripts), 1)
        source = scripts[0]["src"]
        canonical = page.select_one('link[rel~="canonical"]')["href"]
        filename = urlsplit(canonical).path.split("/", 3)[3]
        if filename in {"404.html", "404/index.html"}:
            # An error document can be served under an arbitrary request path.
            self.assertEqual(source, f"/en/{version}/_static/js/version-menu.js")
        else:
            # Normal documentation also ships as an HTMLZIP archive. The
            # actual source path (not the canonical's shared/latest version)
            # must resolve to the same existing asset online and via file://.
            self.assertFalse(source.startswith("/"), (filename, source))
            self.assertEqual(urljoin(f"{ORIGIN}/en/{version}/{filename}", source),
                             f"{ORIGIN}/en/{version}/_static/js/version-menu.js")
            local_asset = urlsplit(urljoin((self.site / filename).as_uri(), source))
            self.assertEqual(local_asset.scheme, "file")
            self.assertEqual(Path(unquote(local_asset.path)),
                             self.site / "_static/js/version-menu.js")
            self.assertTrue(Path(unquote(local_asset.path)).is_file())
        self.assertEqual([meta["content"] for meta in page.select(
            'meta[name="readthedocs-addons-api-version"]')], ["1"])
        self.assertEqual((self.site / "_static/js/version-menu.js").read_bytes(),
                         self.script.read_bytes())

    def assert_404_navigation(self, page, version):
        prefix = f"/en/{version}/"
        expected_links = {
            "home": "index.html", "api": "api/index.html",
            "guide": "user_guide/index.html", "install": "install.html",
            "body-home": "index.html",
        }
        for element_id, relative in expected_links.items():
            self.assertEqual(page.find(id=element_id)["href"], prefix + relative)

        self.assertEqual(page.find("form")["action"], prefix + "search.html")
        self.assertEqual(page.find(id="documentation_options")["data-url_root"], prefix)
        inline_options = next(script.get_text() for script in page.find_all("script")
                              if "URL_ROOT" in script.get_text())
        url_root = re.search(r"\bURL_ROOT\s*:\s*(['\"])(.*?)\1", inline_options)
        self.assertIsNotNone(url_root, inline_options)
        self.assertEqual(url_root.group(2), prefix)

        # Resolving the output using two unrelated missing request URLs must
        # select exactly the same existing archived targets. This checks the
        # browser-facing URL contract, without using the production resolver.
        for requested in (f"{ORIGIN}{prefix}api/metrics/not-a-page.html",
                          f"{ORIGIN}{prefix}tutorials/deep/not-a-page.html"):
            for element in page.select("a[href], img[src], script[src], link[href], form[action]"):
                attribute = next(name for name in ("href", "src", "action") if element.has_attr(name))
                value = element[attribute]
                if value.startswith(("#", "mailto:", "https://example.org/", "/_/")):
                    continue
                resolved = urlsplit(urljoin(requested, value))
                with self.subTest(requested=requested, tag=element.name, value=value):
                    self.assertEqual(resolved.netloc, "www.uplift-modeling.com")
                    self.assertTrue(resolved.path.startswith(prefix), resolved.geturl())
                    local = unquote(resolved.path.removeprefix(prefix))
                    self.assertTrue((self.site / local).is_file(), resolved.geturl())
            for image in page.select("img[srcset]"):
                for candidate in image["srcset"].split(","):
                    value = candidate.strip().split()[0]
                    resolved = urlsplit(urljoin(requested, value))
                    self.assertTrue(resolved.path.startswith(prefix), resolved.geturl())
                    self.assertTrue((self.site / resolved.path.removeprefix(prefix)).is_file())

        self.assertEqual(page.select_one("a.headerlink")["href"], "#page-not-found")
        self.assertEqual(page.find(id="external")["href"], "https://example.org/help")
        self.assertEqual(page.find(id="email")["href"], "mailto:docs@example.org")
        self.assertEqual(page.select_one('script[src^="/_/"]')["src"],
                         "/_/static/javascript/readthedocs-addons.js")

    def test_archived_404_works_at_unrelated_nested_request_urls(self):
        self.add_404_targets()
        source = self.write("404.html", ARCHIVE_404)
        original = html(source)
        self.process()
        page = html(source)

        self.assertEqual(page.title.get_text(), original.title.get_text())
        self.assertEqual(page.select_one('[role="main"]').get_text(" ", strip=True),
                         original.select_one('[role="main"]').get_text(" ", strip=True))
        self.assertEqual([link["href"] for link in page.select('link[rel~="canonical"]')],
                         [f"{ORIGIN}/en/v0.6.0/404.html"])
        robots = page.select('meta[name="robots"]')
        self.assertEqual(len(robots), 1)
        self.assertIn("noindex", robots[0]["content"].lower().split(","))
        self.assert_404_navigation(page, "v0.6.0")
        self.assert_version_script(page, "v0.6.0")

    def test_directory_404_resolves_resources_from_the_version_root(self):
        self.add_404_targets()
        directory_page = ARCHIVE_404
        for target in ("index.html", "api/index.html", "user_guide/index.html",
                       "install.html", "search.html", "genindex.html"):
            directory_page = directory_page.replace(f'="{target}"', f'="../{target}"')
        directory_page = directory_page.replace("_static/", "../_static/").replace(
            "_images/", "../_images/").replace('data-url_root="./"', 'data-url_root="../"').replace(
                "URL_ROOT: './'", "URL_ROOT: '../'")
        source = self.write("404/index.html", directory_page)
        self.process()

        page = html(source)
        self.assertEqual([link["href"] for link in page.select('link[rel~="canonical"]')],
                         [f"{ORIGIN}/en/v0.6.0/404/index.html"])
        self.assert_404_navigation(page, "v0.6.0")
        self.assert_version_script(page, "v0.6.0")

    def test_old_api_canonical_is_self_referential_without_replacing_content(self):
        source = self.write("api/metrics.html", ARCHIVE_API)
        original = html(source)
        self.write("_static/documentation_options.js", b"original JavaScript\n")
        self.process(version="v0.1.2")
        page = html(source)

        self.assertEqual([link["href"] for link in page.select('link[rel~="canonical"]')],
                         [f"{ORIGIN}/en/v0.1.2/api/metrics.html"])
        self.assertEqual(str(page.select_one('[role="main"]')),
                         str(original.select_one('[role="main"]')))
        self.assertEqual(page.select_one('link[rel~="next"]')["href"], "viz.html")
        self.assertEqual(page.select_one('[role="main"] a')["href"],
                         "../_modules/sklift/metrics/metrics.html#auqc")
        self.assertEqual(page.find(id="documentation_options")["data-url_root"], "../")
        self.assertFalse(page.select('meta[name="robots"]'))
        self.assert_version_script(page, "v0.1.2")

    def test_missing_and_duplicate_canonicals_have_one_existing_target(self):
        self.write("index.html", "<html><head><title>Archive home</title></head>"
                   "<body><p>Archived release.</p></body></html>")
        self.write("api/models.html", ARCHIVE_API.replace(
            "</head>", '<link rel="canonical" href="https://invalid.example/duplicate"></head>'))
        self.process(version="v0.1.2")

        for name in ("index.html", "api/models.html"):
            page = html(self.site / name)
            target = "latest" if name == "index.html" else "v0.1.2"
            self.assertEqual([link["href"] for link in page.select('link[rel~="canonical"]')],
                             [f"{ORIGIN}/en/{target}/{name}"])
            self.assert_version_script(page, "v0.1.2")

    def test_tag_preserves_the_shared_documentation_canonical_policy(self):
        shared = ("index.html", "quick_start.html", "tutorials.html",
                  "user_guide/introduction/comparison.html",
                  "tutorials/retailhero-uplift-models.html")
        versioned = ("api/metrics.html", "install.html", "changelog.html", "genindex.html")
        for name in (*shared, *versioned):
            self.write(name, ARCHIVE_API.replace(
                "https://scikit-uplift.readthedocs.io/en/latest/api/metrics.html",
                f"{ORIGIN}/en/latest/{name}"))

        self.process(version="v0.6.0")
        first = {path.relative_to(self.site): path.read_bytes()
                 for path in self.site.rglob("*.html")}
        for name in (*shared, *versioned):
            page = html(self.site / name)
            expected_version = "latest" if name in shared else "v0.6.0"
            self.assertEqual([link["href"] for link in page.select('link[rel~="canonical"]')],
                             [f"{ORIGIN}/en/{expected_version}/{name}"], name)
            self.assertEqual(page.select_one('[role="main"]').get_text(" ", strip=True),
                             BeautifulSoup(ARCHIVE_API, "html.parser").select_one(
                                 '[role="main"]').get_text(" ", strip=True))
            self.assert_version_script(page, "v0.6.0")
        self.process(version="v0.6.0")
        self.assertEqual(first, {path.relative_to(self.site): path.read_bytes()
                                 for path in self.site.rglob("*.html")})

    def test_stable_follows_latest_but_keeps_404_and_search_versioned(self):
        self.add_404_targets()
        self.write("404.html", ARCHIVE_404)
        self.write("api/metrics.html", ARCHIVE_API)
        self.process(version="stable")
        first = {path.relative_to(self.site): path.read_bytes()
                 for path in self.site.rglob("*.html")}

        for name in ("index.html", "api/metrics.html", "install.html", "genindex.html",
                     "404.html", "search.html"):
            page = html(self.site / name)
            expected_version = "stable" if name in {"404.html", "search.html"} else "latest"
            self.assertEqual([link["href"] for link in page.select('link[rel~="canonical"]')],
                             [f"{ORIGIN}/en/{expected_version}/{name}"], name)
            self.assert_version_script(page, "stable")
        self.assert_404_navigation(html(self.site / "404.html"), "stable")
        self.assertIn("noindex", html(self.site / "404.html").select_one(
            'meta[name="robots"]')["content"].lower())
        self.process(version="stable")
        self.assertEqual(first, {path.relative_to(self.site): path.read_bytes()
                                 for path in self.site.rglob("*.html")})

    def test_explicit_origin_is_used_for_canonical_urls(self):
        self.write("api/metrics.html", ARCHIVE_API)
        origin = "https://documentation.example.org"
        self.process(version="v0.1.2", origin=origin)
        self.assertEqual([link["href"] for link in html(self.site / "api/metrics.html").select(
            'link[rel~="canonical"]')], [origin + "/en/v0.1.2/api/metrics.html"])

    def test_early_release_gets_its_own_404_without_inventing_missing_sections(self):
        self.write("index.html", "<!DOCTYPE html><html><head><title>Release0.1.2</title>"
                   "</head><body><h1>Archived release0.1.2</h1></body></html>")
        api = self.write("api/metrics.html", ARCHIVE_API)
        original_article = str(html(api).select_one('[role="main"]'))
        self.assertFalse((self.site / "404.html").exists())
        self.assertFalse((self.site / "api/index.html").exists())
        self.process(version="v0.1.2")

        page = html(self.site / "404.html")
        self.assertEqual([link["href"] for link in page.select('link[rel~="canonical"]')],
                         [f"{ORIGIN}/en/v0.1.2/404.html"])
        self.assertIn("noindex", page.select_one('meta[name="robots"]')["content"].lower())
        self.assert_version_script(page, "v0.1.2")
        targets = []
        for link in page.select("a[href]"):
            address = link["href"]
            if address.startswith("#"):
                continue
            for missing in ("/en/v0.1.2/api/metrics/missing.html",
                            "/en/v0.1.2/user_guide/deep/missing.html"):
                resolved = urlsplit(urljoin(ORIGIN + missing, address))
                self.assertEqual(resolved.netloc, "www.uplift-modeling.com")
                self.assertTrue(resolved.path.startswith("/en/v0.1.2/"), address)
                local = resolved.path.removeprefix("/en/v0.1.2/")
                self.assertTrue((self.site / local).is_file(), address)
                targets.append(local)
        self.assertTrue(targets, "Generated404 must offer a working way out")
        self.assertEqual(set(targets), {"index.html"})
        self.assertNotIn("/en/v0.1.2/api/index.html", str(page))
        self.assertEqual(str(html(api).select_one('[role="main"]')), original_article)

        first = (self.site / "404.html").read_bytes()
        self.process(version="v0.1.2")
        self.assertEqual((self.site / "404.html").read_bytes(), first)

    def test_processing_twice_is_idempotent_and_preserves_non_html_files(self):
        self.add_404_targets()
        self.write("404.html", ARCHIVE_404)
        self.write("api/metrics.html", ARCHIVE_API)
        binary = self.write("downloads/archived.ipynb", b'{"cells": [], "metadata": {"release": "0.6.0"}}\n')
        original_binary = binary.read_bytes()
        original_css = (self.site / "_static/css/theme.css").read_bytes()
        self.process()
        first = {path.relative_to(self.site): path.read_bytes()
                 for path in self.site.rglob("*") if path.is_file()}
        self.process()
        second = {path.relative_to(self.site): path.read_bytes()
                  for path in self.site.rglob("*") if path.is_file()}

        self.assertEqual(second, first)
        self.assertEqual(binary.read_bytes(), original_binary)
        self.assertEqual((self.site / "_static/css/theme.css").read_bytes(), original_css)
        for name in ("404.html", "api/metrics.html", "index.html"):
            self.assert_version_script(html(self.site / name), "v0.6.0")


if __name__ == "__main__":
    unittest.main()
