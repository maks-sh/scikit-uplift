"""Read-only HTTP checks for the public documentation served by Read the Docs."""
import argparse
import re
import subprocess
import time
from functools import partial
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

from check_archived_releases import ORIGIN, load
import check_rtd_robots
from check_sitemaps import validate_sitemaps


COMPARISON = "user_guide/introduction/comparison.html"
METRICS = "tutorials/uplift-metrics.html"
RETAIL = "tutorials/retailhero-uplift-models"
REDIRECTS = Path(__file__).with_name("published_redirects.txt")
CHINESE_REGISTRY = "docs/locale/zh_CN/tutorials.json"
SITEMAP_SOURCE = "docs/_ext/page_sitemaps.py"
ROBOTS_SOURCE = "docs/_extra/robots.txt"
LLMS_SOURCE = "docs/_extra/llms.txt"
LAYOUT_SOURCE = "docs/_templates/layout.html"
CLASSIFICATION_SOURCE = "docs/user_guide/models/classification.rst"
CLASSIFICATION_REDIRECTS = {
    "/en/latest/user_guide/models/classification.html",
    "/en/stable/user_guide/models/classification.html",
}


class CheckError(Exception):
    """A public response does not match the expected release."""


def require(condition, detail):
    if not condition:
        raise CheckError(detail)


def git(*args):
    return subprocess.check_output(["git", *args], text=True, timeout=30).strip()


def deployed_release():
    commit = git("rev-parse", "refs/remotes/origin/docs-release^{commit}")
    tags = [tag for tag in git("tag", "--points-at", commit).splitlines()
            if re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag)]
    require(tags, "docs-release must point to a release tag")
    return commit, max(tags, key=lambda tag: tuple(map(int, tag[1:].split("."))))


def fetch(session, path, status):
    require(path.startswith("/") and not path.startswith("//"), f"Invalid site path {path!r}")
    response = session.get(ORIGIN + path, allow_redirects=False, timeout=(5, 15))
    require(response.status_code == status, f"{path}: expected HTTP {status}, got {response.status_code}")
    return response


def page(session, path, canonical, *, version=None, anchor=None, alternates=None):
    response = fetch(session, path, 200)
    html = BeautifulSoup(response.content, "html.parser", from_encoding="utf-8")
    links = [link.get("href") for link in html.select('head link[rel~="canonical"]')]
    require(links == [ORIGIN + canonical], f"{path}: expected canonical {canonical}, got {links!r}")
    if "/latest/" in path:
        directives = [response.headers.get("X-Robots-Tag", "")]
        robots = html.select('meta[name="robots" i], meta[name="googlebot" i]')
        directives.extend(meta.get("content", "") for meta in robots)
        require(not re.search(r"\b(noindex|noimageindex|none)\b", ",".join(directives), re.I),
                f"{path}: blocked by robots")
    title = html.title.get_text(strip=True) if html.title else ""
    require(title and "404 Page Not Found" not in title and ".dev" not in title, f"{path}: invalid title {title!r}")
    if version:
        releases = [meta.get("content") for meta in html.select('head meta[name="sklift-release"]')]
        home = path.endswith("/latest/index.html")
        if home or ("/latest/" in path and releases):
            require(releases == [version], f"{path}: expected version {version}, got {releases!r}")
            if home:
                require(title.startswith("scikit-uplift — ") and title.count("scikit-uplift") == 1,
                        f"{path}: unexpected title {title!r}")
            else:
                require(title.endswith(" — scikit-uplift"), f"{path}: unexpected title {title!r}")
        else:
            # Archives and releases published before the shorter titles carry the version here.
            require(f"scikit-uplift {version} " in title, f"{path}: expected version {version}, got {title!r}")
    if anchor:
        require(html.find(id=anchor) or html.find("a", attrs={"name": anchor}), f"{path}: missing #{anchor}")
    for language, target in (alternates or {}).items():
        found = [a.get("href") for a in html.select(f'link[rel~="alternate"][hreflang="{language}"]')]
        require(found == [ORIGIN + target], f"{path}: expected {language} alternate {target}, got {found!r}")
    return html


def check_notebook(session, commit):
    path = "/en/latest/" + METRICS
    html = page(session, path, path, anchor="Read-the-Qini-curve")
    filename = "uplift_metrics_tutorial.ipynb"
    colab = f"https://colab.research.google.com/github/maks-sh/scikit-uplift/blob/{commit}/notebooks/{filename}"
    require(html.find("a", href=colab), f"{path}: missing Colab link for {commit}")
    link = html.select_one(f'a[download][href$="/{filename}"]')
    require(link, f"{path}: missing {filename} download")
    url = urljoin(ORIGIN + path, link["href"])
    prefix = re.escape(ORIGIN + "/en/latest/_downloads/")
    require(re.fullmatch(prefix + r"[a-f0-9]+/" + re.escape(filename), url), f"{path}: unexpected download {url!r}")
    data = fetch(session, urlsplit(url).path, 200).content
    expected = subprocess.check_output(["git", "show", f"{commit}:notebooks/{filename}"])
    require(data == expected, f"{path}: download differs from {filename} at {commit}")


def check_404(session, root):
    path = root + "missing/section/published-docs-check.html"
    html = BeautifulSoup(fetch(session, path, 404).content, "html.parser")
    for selector, attr, name in (("a[href]", "href", "quick_start.html"), ("form[action]", "action", "search.html")):
        links = [urljoin(ORIGIN + path, a[attr]) for a in html.select(selector)]
        require(ORIGIN + root + name in links, f"{path}: missing navigation to {root}{name}")


def check_redirect(session, source, target):
    response = fetch(session, source, 301)
    actual = urljoin(ORIGIN + source, response.headers.get("Location", ""))
    require(actual == ORIGIN + target, f"{source}: expected Location {target}, got {actual!r}")
    # Request only the configured destination, never an arbitrary Location.
    path, anchor = urldefrag(target)
    destination = fetch(session, path, 200)
    if path.endswith(".css"):
        require("text/css" in destination.headers.get("Content-Type", ""), f"{target}: expected a stylesheet")
    if anchor:
        html = BeautifulSoup(destination.content, "html.parser")
        require(html.find(id=anchor) or html.find("a", attrs={"name": anchor}), f"{source}: missing {target}")


def check_sitemaps(session, tag):
    maps = {lang: fetch(session, f"/{lang}/latest/pages.xml", 200).content for lang in ("en", "zh-cn")}
    try:
        validate_sitemaps(maps, f"refs/tags/{tag}")
    except ValueError as error:
        # The two projects can finish publishing at different times.
        raise CheckError(str(error)) from error


def check_dev(session, language, revision):
    root = f"/{language}/dev/"
    missing = [root + "pages.xml", root + RETAIL + ".ipynb", f"/_/downloads/{language}/dev/htmlzip/"]
    for name in ("", "api/index.html", "search.html", RETAIL + ".html"):
        path = root + name
        html = BeautifulSoup(fetch(session, path, 200).content, "html.parser", from_encoding="utf-8")
        robots = html.select('meta[name="robots" i]')
        require(len(robots) == 1 and robots[0].find_parent("head")
                and robots[0].get("content", "").lower().replace(" ", "") == "noindex,follow,noimageindex",
                f"{path}: missing dev robots directives")
        require(not html.select_one('link[rel~="canonical" i], link[hreflang]'),
                f"{path}: unexpected canonical or hreflang")
        notices = html.select("aside.dev-notice")
        require(len(notices) == 1 and notices[0].get("data-revision") == revision,
                f"{path}: expected dev revision {revision}")
        require(not html.select_one('a[href*="_downloads/"]'), f"{path}: public download link")
        if name == RETAIL + ".html":
            # The release can use a different notebook. Only probe a local path
            # under this edition using the ID and filename from its own build.
            links = html.select('a[download$=".ipynb"]')
            require(len(links) == 1 and links[0].get("href", "").startswith("data:application/octet-stream;base64,"),
                    f"{path}: expected one embedded notebook")
            directory = links[0].get("data-sphinx-dir", "")
            filename = links[0]["download"]
            require(re.fullmatch(r"[a-f0-9]{32}", directory) and re.fullmatch(r"[\w.-]+\.ipynb", filename),
                    f"{path}: invalid Sphinx download path")
            missing.append(f"{root}_downloads/{directory}/{filename}")
    for path in missing:
        fetch(session, path, 404)


def check_robots(tag, deployed_files):
    # Use the deployed tag, including its reviewed rules for still-inactive versions.
    policy = subprocess.check_output(["git", "show", f"refs/tags/{tag}:{ROBOTS_SOURCE}"], timeout=30)
    try:
        text = policy.decode("utf-8")
        reserved = re.findall(r"^Disallow: (/[^/\s]+/[^/\s]+/)$", text, re.MULTILINE)
        versions = check_rtd_robots.inventory()
        # The two page sitemap directives shipped with llms.txt. Older tags list only the version sitemap.
        check_rtd_robots.check(text, reserved, versions=versions, page_sitemaps=LLMS_SOURCE in deployed_files)
        check_rtd_robots.check_live(policy)
    except (KeyError, TypeError, ValueError) as error:
        raise CheckError(f"Read the Docs crawl policy: {error}") from error
    return sorted(language for language, inventory in versions.items() if "dev" in inventory)


def dev_revision(release_commit):
    """Read both branch tips together so the checked crawl policy still applies."""
    try:
        tips = git("ls-remote", "--exit-code", "origin", "refs/heads/dev", "refs/heads/docs-release").splitlines()
    except subprocess.SubprocessError as error:
        raise CheckError(f"Could not confirm the documentation revisions: {error}") from error
    release = f"{release_commit}\trefs/heads/docs-release"
    require(release in tips, f"docs-release no longer points to {release_commit}. Rerun with a fresh checkout.")
    tips.remove(release)
    require(len(tips) == 1 and re.fullmatch(r"[0-9a-f]{40}\trefs/heads/dev", tips[0]),
            "Expected a single dev branch tip")
    return tips[0].split()[0]


def check_dev_editions(session, tag, release_commit, deployed_files):
    """Retry all active languages together if the branch moves during verification."""
    active = check_robots(tag, deployed_files)
    if not active:
        print("Skipping dev checks. Neither dev edition is active.")
        return
    revision = dev_revision(release_commit)
    require(b"/dev/" not in fetch(session, "/sitemap.xml", 200).content, "dev found in the version sitemap")
    for language in active:
        check_dev(session, language, revision)
    require(check_robots(tag, deployed_files) == active, "Active dev editions changed during verification")
    require(dev_revision(release_commit) == revision, f"dev moved during verification of {revision}")
    print(f"Verified dev at {revision} ({', '.join(active)}).")


def site_checks(session, tag, deployed_files):
    if ROBOTS_SOURCE in deployed_files:
        yield partial(check_robots, tag, deployed_files)
    chinese = CHINESE_REGISTRY in deployed_files
    version = tag[1:]
    if SITEMAP_SOURCE in deployed_files:
        yield partial(check_sitemaps, session, tag)
    # A cached home page can predate the marker. Check the deployed template to decide whether to require it.
    home_version = None
    if LAYOUT_SOURCE in deployed_files and "sklift-release" in git("show", f"refs/tags/{tag}:{LAYOUT_SOURCE}"):
        home_version = version
    for language in (["en", "zh-cn"] if chinese else ["en"]):
        root = f"/{language}/latest/"
        home = root + "index.html"
        yield partial(page, session, home, home, version=home_version)
        for name in ("quick_start.html", COMPARISON, "tutorials.html"):
            yield partial(page, session, root + name, root + name, version=version)
        if language == "zh-cn":
            yield partial(page, session, root + METRICS, root + METRICS, version=version)
        yield partial(check_404, session, root)

    for section in ("metrics", "models", "viz"):
        path = f"/en/latest/api/{section}/index.html"
        yield partial(page, session, path, path, version=version)

    translations = {"en": f"/en/latest/{RETAIL}.html", "ru": f"/en/latest/{RETAIL}-ru.html"}
    for path in translations.values():
        yield partial(page, session, path, path, version=version, alternates=translations)

    # The initial 0.7.1 stable build predates the stable canonical policy.
    stable = "/en/stable/" + COMPARISON
    yield partial(page, session, stable, stable if tag == "v0.7.1" else "/en/latest/" + COMPARISON, version=version)
    for archive in sorted(set(load("install_overlay").PUBLISHED_RELEASES.values()) | {tag}):
        name = "index.html" if archive in {"v0.1.0", "v0.1.1", "v0.1.2"} else COMPARISON
        yield partial(page, session, f"/en/{archive}/{name}", "/en/latest/" + name,
                      version=archive[1:] if name == COMPARISON else None)
    api = f"/en/{tag}/api/models/index.html"
    yield partial(page, session, api, api, version=version)
    yield partial(check_404, session, f"/en/{tag}/")
    for line in REDIRECTS.read_text(encoding="utf-8").splitlines():
        source, target = line.split()
        # The default branch can contain the move before docs-release publishes it.
        if source in CLASSIFICATION_REDIRECTS and CLASSIFICATION_SOURCE in deployed_files:
            continue
        yield partial(check_redirect, session, source, target)


def verify(checks, deadline):
    """Retry only unsuccessful checks while Read the Docs builds and caches settle."""
    pending = list(checks)
    total = len(pending)
    retrying = False
    while True:
        failed = []
        for index, check in enumerate(pending):
            # Always run the first pass, even with --wait-seconds=0.
            if retrying and time.monotonic() >= deadline:
                failed.extend(pending[index:])
                break
            try:
                check()
            except (CheckError, requests.RequestException) as error:
                print(f"  {error!s}", flush=True)
                failed.append(check)
        if not failed:
            return total
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise CheckError(f"{len(failed)} of {total} published documentation checks failed")
        print(f"Retrying {len(failed)} failed checks...", flush=True)
        time.sleep(min(60, remaining))
        pending = failed
        retrying = True


def confirm_revision(session, commit):
    """Reject mixed results if another publication overlapped the checks."""
    try:
        # A cached notebook can still match after the release branch has advanced.
        session.headers["Cache-Control"] = "no-cache"
        check_notebook(session, commit)
        ref = "refs/heads/docs-release"
        tip = git("ls-remote", "--exit-code", "origin", ref)
        require(tip == f"{commit}\t{ref}", f"docs-release no longer points to {commit}")
    except (CheckError, requests.RequestException, subprocess.SubprocessError) as error:
        raise CheckError(
            f"Result inconclusive. Could not confirm the same release after the checks ({error}). "
            "Rerun the full check once publication finishes."
        ) from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=("release", "dev"), default="release")
    parser.add_argument("--wait-seconds", type=int, default=0)
    args = parser.parse_args()
    commit, tag = deployed_release()
    sources = (CHINESE_REGISTRY, CLASSIFICATION_SOURCE, SITEMAP_SOURCE, ROBOTS_SOURCE, LLMS_SOURCE, LAYOUT_SOURCE)
    deployed_files = set(git("ls-tree", "--name-only", commit, *sources).splitlines())
    with requests.Session() as session:
        session.headers["User-Agent"] = "scikit-uplift published documentation check"
        deadline = time.monotonic() + args.wait_seconds
        if args.target == "dev":
            if ROBOTS_SOURCE not in deployed_files:
                print(f"Skipping dev checks. {tag} predates the crawl policy.")
                return
            verify([partial(check_dev_editions, session, tag, commit, deployed_files)], deadline)
            return

        print(f"Checking {ORIGIN} for {tag} ({commit})", flush=True)
        # Wait for the exact revision before testing URLs that can also pass on the old site.
        total = verify([partial(check_notebook, session, commit)], deadline)
        total += verify(site_checks(session, tag, deployed_files), deadline)
        confirm_revision(session, commit)
        print(f"All {total} published documentation checks passed.")


if __name__ == "__main__":
    try:
        main()
    except CheckError as error:
        raise SystemExit(str(error))
