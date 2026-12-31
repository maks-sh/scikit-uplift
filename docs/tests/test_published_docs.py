"""Exercise the live checker without contacting the documentation host."""
import unittest
from http.client import IncompleteRead
from unittest.mock import Mock, call, patch

import requests

import check_published_docs as checks


CURRENT_POLICY_FILES = {checks.ROBOTS_SOURCE, checks.LLMS_SOURCE}


def legacy_policy():
    lines = checks.check_rtd_robots.ROBOTS.read_bytes().splitlines(keepends=True)
    return b"".join(line for line in lines if b"/latest/pages.xml" not in line)


def response(status=200, body="", **headers):
    return Mock(status_code=status, content=body.encode(), headers=headers)


def document(path, content="", version="0.8.0"):
    return (f'<head><title>Guide — scikit-uplift {version} documentation</title>'
            f'<link rel="canonical" href="{checks.ORIGIN}{path}"></head>{content}')


class PublishedDocsTest(unittest.TestCase):
    def setUp(self):
        self.session = Mock()

    @patch.object(checks, "git", side_effect=["commit", "v0.9.0\nv0.10.0\nv0.11.0rc1"])
    def test_release_uses_highest_stable_tag_on_published_commit(self, git):
        self.assertEqual(checks.deployed_release(), ("commit", "v0.10.0"))
        git.assert_called_with("tag", "--points-at", "commit")

    @patch.object(checks, "git", side_effect=["commit", "dev"])
    def test_untagged_branch_fails(self, _git):
        with self.assertRaisesRegex(checks.CheckError, "release tag"):
            checks.deployed_release()

    def test_archive_requires_one_canonical_and_its_own_title(self):
        path = "/en/v0.4.1/guide.html"
        latest = "/en/latest/guide.html"
        self.session.get.return_value = response(body=document(latest, version="0.4.1"))
        checks.page(self.session, path, latest, version="0.4.1")
        for html in (document(path), document(latest), document(latest) * 2, document(latest, version="1.dev377")):
            self.session.get.return_value = response(body=html)
            with self.assertRaises(checks.CheckError):
                checks.page(self.session, path, latest, version="0.4.1")

    def test_latest_checks_release_independently_of_the_title(self):
        meta = '<meta name="sklift-release" content="0.9.0">'
        for language in ("en", "zh-cn"):
            path = f"/{language}/latest/guide.html"
            old = document(path)
            short = old.replace(" 0.8.0 documentation", "")
            current = short.replace("</head>", meta + "</head>")
            self.session.get.return_value = response(body=old)
            checks.page(self.session, path, path, version="0.8.0")
            self.session.get.return_value = response(body=current)
            checks.page(self.session, path, path, version="0.9.0")
            for bad in (old, short, current.replace("0.9.0", "0.8.0"),
                        current.replace(meta, meta * 2), old.replace("</head>", meta + "</head>")):
                self.session.get.return_value = response(body=bad)
                with self.assertRaises(checks.CheckError):
                    checks.page(self.session, path, path, version="0.9.0")
            self.session.get.return_value = response(body=current)
            with self.assertRaises(checks.CheckError):
                checks.page(self.session, f"/{language}/stable/guide.html", path, version="0.9.0")

    @patch.object(checks, "git")
    def test_latest_home_pages_follow_the_deployed_template(self, git):
        layout = "docs/_templates/layout.html"
        files = {checks.CHINESE_REGISTRY, layout}
        marker = '<meta name="sklift-release" content="0.9.0">'

        def homes(tag, template):
            git.return_value = template
            return {probe.args[1]: probe for probe in checks.site_checks(self.session, tag, files)
                    if probe.func == checks.page and probe.args[1].endswith("/latest/index.html")}

        old = homes("v0.8.0", "<title>{{ title }}</title>")
        current = homes("v0.9.0", marker)
        for language, title in (("en", "Uplift modeling in Python"), ("zh-cn", "用 Python 做增量建模")):
            path = f"/{language}/latest/index.html"
            html = (f'<head><title>scikit-uplift — {title}</title>'
                    f'<link rel="canonical" href="{checks.ORIGIN}{path}"></head>')
            self.session.get.return_value = response(body=html)
            old[path]()
            valid = html.replace("</head>", marker + "</head>")
            self.session.get.return_value = response(body=valid)
            current[path]()
            for bad in (html, valid.replace("0.9.0", "0.8.0"), valid.replace(marker, marker * 2),
                        valid.replace("</title>", " — scikit-uplift</title>")):
                self.session.get.return_value = response(body=bad)
                with self.subTest(path=path, body=bad), self.assertRaises(checks.CheckError):
                    current[path]()
        self.assertEqual(git.call_args_list, [call("show", f"refs/tags/{tag}:{layout}")
                                              for tag in ("v0.8.0", "v0.9.0")])

    def test_robots_and_alternate_links(self):
        path = "/en/latest/demo.html"
        for bad in (response(body=document(path), **{"X-Robots-Tag": "noindex,follow"}),
                    response(body=document(path), **{"X-Robots-Tag": "noimageindex"}),
                    response(body=document(path, '<meta name="robots" content="noimageindex">')),
                    response(body=document(path, '<meta name="robots" content="noindex">'))):
            self.session.get.return_value = bad
            with self.assertRaisesRegex(checks.CheckError, "robots"):
                checks.page(self.session, path, path)
        self.session.get.return_value = response(body=document(path))
        with self.assertRaisesRegex(checks.CheckError, "alternate"):
            checks.page(self.session, path, path, alternates={"ru": "/en/latest/demo-ru.html"})

    def test_nested_error_page_needs_a_real_404_and_rooted_navigation(self):
        root = "/en/latest/"
        html = '<a href="/en/latest/quick_start.html"></a><form action="/en/latest/search.html"></form>'
        self.session.get.return_value = response(404, html)
        checks.check_404(self.session, root)
        for bad in (response(200, html), response(404, html.replace(root, ""))):
            self.session.get.return_value = bad
            with self.assertRaises(checks.CheckError):
                checks.check_404(self.session, root)

    def test_redirect_must_be_permanent_exact_and_direct(self):
        for first in (response(302, Location="/new"), response(301, Location="https://example.org/new")):
            self.session.get.return_value = first
            with self.assertRaises(checks.CheckError):
                checks.check_redirect(self.session, "/old", "/new")
            self.session.get.assert_called_once_with(checks.ORIGIN + "/old", allow_redirects=False, timeout=(5, 15))
            self.session.reset_mock()
        self.session.get.side_effect = [response(301, Location="/new"), response(301, Location="/other")]
        with self.assertRaisesRegex(checks.CheckError, "expected HTTP 200"):
            checks.check_redirect(self.session, "/old", "/new")

    def test_redirect_fragment_must_exist(self):
        for body in ('<a name="here"></a>', '<p id="here">', ""):
            self.session.get.side_effect = [response(301, Location="/new#here"), response(body=body)]
            if body:
                checks.check_redirect(self.session, "/old", "/new#here")
            else:
                with self.assertRaisesRegex(checks.CheckError, "missing"):
                    checks.check_redirect(self.session, "/old", "/new#here")

    @patch.object(checks.subprocess, "check_output", return_value=b"expected")
    def test_notebook_checks_revision_and_downloaded_bytes(self, _git):
        name = "uplift_metrics_tutorial.ipynb"
        body = document("/en/latest/" + checks.METRICS, f"""
            <section id="Read-the-Qini-curve"></section>
            <a href="https://colab.research.google.com/github/maks-sh/scikit-uplift/blob/sha/notebooks/{name}"></a>
            <a download href="../_downloads/abc/{name}"></a>
        """)
        self.session.get.side_effect = [response(body=body), response(body="expected"),
                                        response(body=body), response(body="stale"),
                                        response(body=body), response(body=body.replace("../", "https://example.org/"))]
        checks.check_notebook(self.session, "sha")
        for revision, error in (("sha", "differs"), ("new", "Colab"), ("sha", "unexpected download")):
            with self.assertRaisesRegex(checks.CheckError, error):
                checks.check_notebook(self.session, revision)
        self.assertEqual(self.session.get.call_count, 6)

    @patch.object(checks.time, "monotonic", return_value=0)
    @patch("builtins.print")
    @patch.object(checks.time, "sleep")
    def test_only_failed_checks_retry(self, sleep, _print, _time):
        good = Mock()
        stale = Mock(side_effect=[checks.CheckError("old version"), None])
        timeout = Mock(side_effect=[requests.Timeout(), None])
        checks.verify([good, stale, timeout], 900)
        good.assert_called_once()
        sleep.assert_called_once_with(60)
        with self.assertRaisesRegex(checks.CheckError, "1 of 2"):
            checks.verify([good, Mock(side_effect=checks.CheckError("404"))], 0)

    @patch("builtins.print")
    @patch.object(checks.time, "sleep")
    @patch.object(checks.time, "monotonic")
    def test_retry_cannot_start_at_or_after_deadline(self, clock, sleep, _print):
        for wake_time in (60, 61):
            with self.subTest(wake_time=wake_time):
                clock.return_value = 0
                sleep.side_effect = lambda seconds: setattr(clock, "return_value", wake_time)
                check = Mock(side_effect=[checks.CheckError("stale"), None])
                with self.assertRaisesRegex(checks.CheckError, "1 of 1"):
                    checks.verify([check], 60)
                check.assert_called_once()

    @patch("builtins.print")
    @patch.object(checks.time, "sleep")
    @patch.object(checks.time, "monotonic", return_value=0)
    def test_deadline_can_expire_between_retries(self, clock, _sleep, _print):
        def slow_check():
            if clock.return_value == 0:
                clock.return_value = 1
                raise checks.CheckError("stale")
            clock.return_value = 120

        other = Mock(side_effect=[checks.CheckError("unavailable"), None])
        with self.assertRaisesRegex(checks.CheckError, "1 of 2"):
            checks.verify([slow_check, other], 120)
        other.assert_called_once()

    @patch.object(checks, "deployed_release", return_value=("commit", "v0.8.0"))
    @patch.object(checks, "git", return_value="translation registry")
    @patch.object(checks, "check_notebook", side_effect=checks.CheckError("stale notebook"))
    @patch.object(checks, "site_checks")
    @patch("sys.argv", ["check_published_docs.py"])
    @patch("builtins.print")
    def test_wait_for_revision_before_checking_the_rest(self, _print, site, notebook, git, _release):
        with self.assertRaisesRegex(checks.CheckError, "1 of 1"):
            checks.main()
        site.assert_not_called()
        notebook.reset_mock(side_effect=True)
        git.side_effect = ["docs/locale/zh_CN/tutorials.json", "commit\trefs/heads/docs-release"]
        checks.main()
        self.assertEqual([call.args[1] for call in notebook.call_args_list], ["commit", "commit"])
        git.assert_any_call("ls-tree", "--name-only", "commit", "docs/locale/zh_CN/tutorials.json",
                            "docs/user_guide/models/classification.rst", "docs/_ext/page_sitemaps.py",
                            "docs/_extra/robots.txt", "docs/_extra/llms.txt", "docs/_templates/layout.html")
        git.assert_called_with("ls-remote", "--exit-code", "origin", "refs/heads/docs-release")
        self.assertEqual(site.call_args.args[1:], ("v0.8.0", {"docs/locale/zh_CN/tutorials.json"}))

    @patch.object(checks, "deployed_release", return_value=("original", "v0.8.0"))
    @patch.object(checks, "git")
    @patch.object(checks, "check_notebook")
    @patch.object(checks, "site_checks")
    @patch.object(checks.time, "sleep")
    @patch("sys.argv", ["check_published_docs.py", "--wait-seconds", "900"])
    @patch("builtins.print")
    def test_release_change_during_retry_is_inconclusive(self, output, _sleep, site, notebook, git, _release):
        for source in ("site", "branch"):
            with self.subTest(source=source):
                output.reset_mock()
                tip = "successor" if source == "branch" else "original"
                git.side_effect = ["", f"{tip}\trefs/heads/docs-release"]
                changed = checks.CheckError("wrong Colab revision") if source == "site" else None
                notebook.side_effect = [None, changed]
                navigation = Mock(side_effect=[checks.CheckError("broken 404 navigation"), None])
                site.return_value = [navigation]
                with self.assertRaisesRegex(checks.CheckError, "inconclusive"):
                    checks.main()
                self.assertEqual(navigation.call_count, 2)
                self.assertFalse(any("checks passed" in str(call) for call in output.call_args_list))

    @patch.object(checks.check_rtd_robots, "fetch")
    @patch.object(checks.check_rtd_robots, "inventory", return_value={"en": {}, "zh-cn": {}})
    @patch.object(checks.subprocess, "check_output")
    def test_sitemap_directives_follow_the_deployed_tag(self, git, _inventory, fetch):
        legacy = legacy_policy()
        probes = checks.site_checks(self.session, "v0.8.1", {checks.ROBOTS_SOURCE})
        old = next(probe for probe in probes if probe.func == checks.check_robots)
        git.return_value = fetch.return_value = legacy
        old()
        fetch.return_value = checks.check_rtd_robots.ROBOTS.read_bytes()
        with self.assertRaisesRegex(checks.CheckError, "robots.txt differs"):
            old()
        for invalid in (legacy.replace(b"/sitemap.xml", b"/other.xml"),
                        legacy.replace(b"/en/dev/_images/", b"/en/dev/")):
            git.return_value = fetch.return_value = invalid
            with self.assertRaisesRegex(checks.CheckError, "crawl policy"):
                old()

        probes = checks.site_checks(self.session, "v0.9.0", CURRENT_POLICY_FILES)
        new = next(probe for probe in probes if probe.func == checks.check_robots)
        git.return_value = fetch.return_value = legacy
        with self.assertRaisesRegex(checks.CheckError, "Sitemap"):
            new()

    @patch.object(checks.check_rtd_robots, "fetch")
    @patch.object(checks.check_rtd_robots, "active_versions")
    @patch.object(checks.subprocess, "check_output")
    def test_crawl_policy_matches_the_tag_and_both_live_projects(self, git, inventory, fetch):
        old = checks.site_checks(self.session, "v0.8.0", set())
        self.assertNotIn(checks.check_robots, [probe.func for probe in old])
        probes = checks.site_checks(self.session, "v0.9.0", CURRENT_POLICY_FILES)
        check, = [probe for probe in probes if probe.func == checks.check_robots]
        # The deployed tag has a rule for a planned branch absent from RTD.
        policy = checks.check_rtd_robots.ROBOTS.read_bytes().replace(
            b"Sitemap:", b"Disallow: /zh-cn/preview/\nSitemap:", 1)
        git.return_value = policy
        inventory.return_value = {"latest": {"hidden": False},
                                  "dev": {"hidden": True, "type": "branch", "identifier": "dev"}}
        fetch.side_effect = [policy, b"stale", policy, policy]
        with self.assertRaisesRegex(checks.CheckError, "robots.txt differs"):
            check()
        check()
        self.session.get.assert_not_called()
        self.assertEqual(git.call_args_list, [
            call(["git", "show", "refs/tags/v0.9.0:docs/_extra/robots.txt"], timeout=30)
        ] * 2)
        inventory.side_effect = [{}, {"unplanned": {"hidden": True}}]
        with self.assertRaisesRegex(checks.CheckError, "/zh-cn/unplanned/"):
            check()

    @patch.object(checks.check_rtd_robots, "urlopen")
    @patch.object(checks.subprocess, "check_output")
    def test_crawl_policy_network_errors_are_retryable(self, git, urlopen):
        git.return_value = checks.check_rtd_robots.ROBOTS.read_bytes()
        response = urlopen.return_value.__enter__.return_value
        response.status = 200
        response.geturl.side_effect = lambda: urlopen.call_args.args[0].full_url
        for error in (TimeoutError("read timeout"), IncompleteRead(b"partial")):
            response.read.side_effect = error
            with self.subTest(error=error), self.assertRaisesRegex(checks.CheckError, "readthedocs.org"):
                checks.check_robots("v0.9.0", CURRENT_POLICY_FILES)

    @patch("sys.argv", ["check_published_docs.py", "--target", "dev"])
    @patch.object(checks, "deployed_release", return_value=("commit", "v0.8.0"))
    @patch.object(checks, "git", return_value="")
    @patch.object(checks, "check_robots")
    @patch.object(checks, "check_notebook")
    @patch("builtins.print")
    def test_dev_target_skips_old_tags_and_inactive_versions(self, output, notebook, policy, git, _release):
        checks.main()
        policy.assert_not_called()
        git.return_value = checks.ROBOTS_SOURCE
        policy.return_value = []
        checks.main()
        policy.assert_called_once_with("v0.8.0", {checks.ROBOTS_SOURCE})
        notebook.assert_not_called()
        self.assertEqual([args.args[0] for args in git.call_args_list], ["ls-tree", "ls-tree"])
        self.assertIn("Neither dev edition is active", str(output.call_args))

    @patch.object(checks.check_rtd_robots, "inventory")
    @patch.object(checks.check_rtd_robots, "check_live")
    @patch.object(checks.subprocess, "check_output")
    @patch.object(checks, "git")
    @patch.object(checks, "check_dev")
    def test_active_dev_editions_share_one_remote_revision(self, dev, git, policy, _live, inventory):
        branch = {"dev": {"hidden": True, "type": "branch", "identifier": "dev"}}
        revision = "a" * 40
        git.return_value = f"{revision}\trefs/heads/dev\nrelease\trefs/heads/docs-release"
        inventory.return_value = {"en": branch, "zh-cn": {}}
        self.session.get.return_value = response(body="<urlset/>")
        policy.return_value = legacy_policy()
        checks.check_dev_editions(self.session, "v0.8.1", "release", {checks.ROBOTS_SOURCE})
        dev.assert_called_once_with(self.session, "en", revision)
        inventory.return_value["zh-cn"] = branch
        dev.reset_mock()
        git.reset_mock()
        policy.return_value = checks.check_rtd_robots.ROBOTS.read_bytes()
        checks.check_dev_editions(self.session, "v0.9.0", "release", CURRENT_POLICY_FILES)
        read_tips = call("ls-remote", "--exit-code", "origin", "refs/heads/dev", "refs/heads/docs-release")
        self.assertEqual(git.call_args_list, [read_tips, read_tips])
        self.assertEqual([call.args[1:] for call in dev.call_args_list], [("en", revision), ("zh-cn", revision)])
        self.session.get.return_value = response(body="<loc>https://www.uplift-modeling.com/en/dev/</loc>")
        with self.assertRaisesRegex(checks.CheckError, "version sitemap"):
            checks.check_dev_editions(self.session, "v0.9.0", "release", CURRENT_POLICY_FILES)

    @patch.object(checks, "check_robots")
    @patch.object(checks, "git")
    @patch.object(checks, "check_dev")
    @patch("builtins.print")
    def test_dev_rejects_a_change_of_policy_owner_or_active_languages(self, output, _dev, git, policy):
        tips = "release\trefs/heads/docs-release\n" + "a" * 40 + "\trefs/heads/dev"
        self.session.get.return_value = response(body="<urlset/>")
        policy.return_value = ["en"]
        git.side_effect = [tips, tips.replace("release\t", "successor\t")]
        with self.assertRaisesRegex(checks.CheckError, "docs-release"):
            checks.check_dev_editions(self.session, "v0.9.0", "release", CURRENT_POLICY_FILES)
        git.side_effect = [tips]
        policy.side_effect = [["en"], ["en", "zh-cn"]]
        with self.assertRaisesRegex(checks.CheckError, "Active dev editions"):
            checks.check_dev_editions(self.session, "v0.9.0", "release", CURRENT_POLICY_FILES)
        output.assert_not_called()

    @patch.object(checks, "check_robots", return_value=["en", "zh-cn"])
    @patch.object(checks, "dev_revision", side_effect=["old", "new", "new", "new"])
    @patch.object(checks, "check_dev")
    @patch.object(checks.time, "sleep")
    @patch("builtins.print")
    def test_push_during_dev_check_retries_both_languages(self, output, sleep, dev, *_):
        self.session.get.return_value = response(body="<urlset/>")
        checks.verify([lambda: checks.check_dev_editions(self.session, "v0.9.0", "release", CURRENT_POLICY_FILES)],
                      checks.time.monotonic() + 900)
        sleep.assert_called_once_with(60)
        self.assertEqual([probe.args[1:] for probe in dev.call_args_list], [
            ("en", "old"), ("zh-cn", "old"), ("en", "new"), ("zh-cn", "new")
        ])
        self.assertNotIn("Verified dev at old", str(output.call_args_list))
        self.assertIn("Verified dev at new", str(output.call_args_list))

    def test_dev_checks_served_html_and_both_unlinked_notebook_paths(self):
        directory = "b" * 32
        valid = ('<head><meta name="robots" content="noindex,follow,noimageindex"></head>'
                 '<aside class="dev-notice" data-revision="abc"></aside>'
                 f'<a download="renamed.ipynb" data-sphinx-dir="{directory}" '
                 'href="data:application/octet-stream;base64,e30=">Download</a>')
        pages = [response(body=valid)] * 4
        self.session.get.side_effect = pages + [response(404)] * 4
        checks.check_dev(self.session, "zh-cn", "abc")
        urls = [call.args[0] for call in self.session.get.call_args_list]
        self.assertFalse(any("/latest/" in url for url in urls))
        self.assertEqual(set(urls[-4:]), {checks.ORIGIN + path for path in (
            "/zh-cn/dev/pages.xml", f"/zh-cn/dev/{checks.RETAIL}.ipynb",
            f"/zh-cn/dev/_downloads/{directory}/renamed.ipynb", "/_/downloads/zh-cn/dev/htmlzip/")})
        for index in range(4):
            self.session.get.side_effect = pages + [response(404)] * index + [response()]
            with self.subTest(url=urls[-4 + index]), self.assertRaisesRegex(checks.CheckError, "expected HTTP 404"):
                checks.check_dev(self.session, "zh-cn", "abc")
        for bad in (valid.replace("data:", "https:"), valid.replace(directory, "../other"),
                    valid.replace("data-sphinx-dir", "missing"), valid.replace("renamed", "../renamed"),
                    valid.replace("renamed", "https://example.org/other")):
            self.session.get.side_effect = pages[:3] + [response(body=bad)]
            with self.subTest(bad=bad), self.assertRaises(checks.CheckError):
                checks.check_dev(self.session, "en", "abc")
        for bad in (valid.replace("noindex,", ""), valid.replace(",noimageindex", ""),
                    valid.replace("abc", "stale"), valid + '<link rel="canonical">',
                    valid + '<link hreflang="zh-CN">', valid + '<a href="_downloads/file">'):
            self.session.get.side_effect = [response(body=bad)]
            with self.subTest(bad=bad), self.assertRaises(checks.CheckError):
                checks.check_dev(self.session, "en", "abc")

    def test_new_release_checks_stable_and_chinese_pages(self):
        probes = list(checks.site_checks(self.session, "v0.8.0", {"docs/locale/zh_CN/tutorials.json"}))
        pages = {probe.args[1]: probe.args[2] for probe in probes if probe.func == checks.page}
        latest = "/en/latest/" + checks.COMPARISON
        self.assertEqual(pages["/en/stable/" + checks.COMPARISON], latest)
        self.assertEqual(pages["/en/v0.8.0/" + checks.COMPARISON], latest)
        self.assertIn("/zh-cn/latest/" + checks.METRICS, pages)

    @patch("check_sitemaps.source_pages", return_value={("en", "index.html"), ("zh-cn", "index.html")})
    @patch.object(checks.time, "monotonic", return_value=0)
    @patch.object(checks.time, "sleep")
    @patch("builtins.print")
    def test_sitemaps_retry_until_both_match_the_deployed_tag(self, _print, sleep, _time, sources):
        old = checks.site_checks(self.session, "v0.7.1", set())
        self.assertNotIn(checks.check_sitemaps, [probe.func for probe in old])
        files = {checks.SITEMAP_SOURCE, checks.CHINESE_REGISTRY}
        probes = checks.site_checks(self.session, "v0.8.0", files)
        check, = [probe for probe in probes if probe.func == checks.check_sitemaps]
        en = checks.ORIGIN + "/en/latest/index.html"
        zh = checks.ORIGIN + "/zh-cn/latest/index.html"
        template = f"""
            <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">
              <url><loc>{{}}</loc>
                <xhtml:link rel="alternate" hreflang="en" href="{en}"/>
                <xhtml:link rel="alternate" hreflang="zh-CN" href="{zh}"/>
              </url>
            </urlset>"""
        english = response(body=template.format(en))
        chinese = response(body=template.format(zh))
        stale = response(body=template.format(zh).replace(en, en.replace("latest", "stable")))
        missing = response(body=template.split("<url>")[0] + "</urlset>")
        extra = response(body=template.format(zh).replace("</url>", "<link/></url>"))
        attempts = [response(404), response(body="<urlset>"), stale, missing, extra, chinese]
        self.session.get.side_effect = [result for attempt in attempts for result in (english, attempt)]
        self.assertEqual(checks.verify([check], 900), 1)
        self.assertEqual(sleep.call_count, len(attempts) - 1)
        sources.assert_called_with("refs/tags/v0.8.0")
        urls = [call.args[0] for call in self.session.get.call_args_list]
        self.assertEqual(urls, [url.replace("index.html", "pages.xml") for url in (en, zh)] * len(attempts))

    def test_model_redirects_follow_the_deployed_source_tree(self):
        def redirects(files):
            return {probe.args[1]: probe for probe in checks.site_checks(self.session, "v0.7.1", files)
                    if probe.func == checks.check_redirect}

        before = redirects({"docs/user_guide/models/classification.rst"})
        after = redirects(set())
        moved = {f"/en/{alias}/user_guide/models/classification.html" for alias in ("latest", "stable")}
        inventory = {line.split()[0] for line in checks.REDIRECTS.read_text().splitlines()}
        self.assertEqual(before.keys(), inventory - moved)
        self.assertEqual(after.keys(), inventory)
        for source in moved:
            target = source.replace("classification.html", "index.html")
            self.session.get.side_effect = [response(301, Location=target), response()]
            after[source]()
            self.session.get.side_effect = [response()]
            with self.assertRaisesRegex(checks.CheckError, "expected HTTP 301"):
                after[source]()

    def test_redirect_list_is_unique_and_local(self):
        pairs = [line.split() for line in checks.REDIRECTS.read_text().splitlines()]
        self.assertTrue(pairs)
        self.assertEqual(len(pairs), len({source for source, _ in pairs}))
        for source, target in pairs:
            self.assertRegex(source, "^/[^/]")
            self.assertTrue(target.startswith("/en/"))
            self.assertNotEqual(source, target)
