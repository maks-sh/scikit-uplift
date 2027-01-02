"""Check release metadata against the pages built from the same revision for latest."""
import json
import os
import re
import subprocess
import sys
from importlib import metadata
from pathlib import Path


def shared_paths(ref):
    """List the shared HTML targets from a release without executing its code."""
    paths = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", f"{ref}:docs"], text=True).splitlines()
    pages = set()
    for path in paths:
        source = Path(path)
        if source.suffix in {".rst", ".md", ".nblink"} and (
            source.with_suffix("").as_posix() in {"index", "quick_start", "tutorials"}
            or path.startswith(("user_guide/", "tutorials/"))
        ):
            pages.add(("en", source.with_suffix(".html")))
        if path.startswith("locale/zh_CN/LC_MESSAGES/") and path.endswith(".po"):
            page = path.removeprefix("locale/zh_CN/LC_MESSAGES/")
            if page in {"index.po", "quick_start.po"} or page.startswith("user_guide/"):
                pages.add(("zh-cn", Path(page).with_suffix(".html")))
    registry = "locale/zh_CN/tutorials.json"
    if registry in paths:
        lessons = json.loads(subprocess.check_output(["git", "show", f"{ref}:docs/{registry}"]))
        pages.add(("zh-cn", Path("tutorials.html")))
        pages.update(("zh-cn", Path("tutorials") / f"{slug}.html") for slug in lessons)
    return pages


def release_tags(*args):
    tags = subprocess.check_output(["git", "tag", "--list", *args, "v*"], text=True).splitlines()
    return [tag for tag in tags if re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag)]


def is_backport_tag(deployed):
    """Older and equal tags do not advance docs-release after publication."""
    from packaging.version import Version

    if os.environ.get("GITHUB_REF_TYPE") != "tag":
        return False
    current = release_tags("--points-at", deployed)
    assert current, "docs-release must point to a release tag"
    return Version(os.environ["GITHUB_REF_NAME"]) <= max(map(Version, current))


def latest_page_moves(ref=None):
    """Only allow exact, one-hop moves within the same language on latest."""
    if ref is None:
        inventory = Path(__file__).with_name("published_redirects.txt").read_text(encoding="utf-8")
    else:
        # A backport cannot introduce a redirect on the deployed site. Older
        # releases without an inventory must still provide every page directly.
        result = subprocess.run(["git", "show", f"{ref}:docs/tests/published_redirects.txt"],
                                capture_output=True, text=True)
        if result.returncode:
            return {}
        inventory = result.stdout
    rules = dict(line.split() for line in inventory.splitlines())
    moves = {}
    for source, target in rules.items():
        match = re.fullmatch(r"/(en|zh-cn)/latest/(.+[.]html)", source)
        if not match or target in rules:
            continue
        language, page = match.groups()
        destination = re.fullmatch(rf"/{language}/latest/((?:[\w-]+/)*[\w.-]+[.]html)", target)
        if destination:
            moves[language, page] = destination[1]
    return moves


def deployed_targets(ref):
    pages = shared_paths(ref)
    return pages | {(lang, Path(source)) for (lang, source), target in latest_page_moves(ref).items()
                    if (lang, Path(target)) in pages}


def check_published_paths(en, zh):
    deployed = "refs/remotes/origin/docs-release"
    if is_backport_tag(deployed):
        missing = shared_paths("HEAD") - deployed_targets(deployed)
        assert not missing, (os.environ["GITHUB_REF_NAME"], "missing from docs-release", sorted(missing))
        return

    # Frozen links outlive individual releases. git describe can return HEAD
    # itself in tag CI and miss paths removed by this very release.
    releases = release_tags()
    assert releases, "Fetch the release tags before checking published paths"
    sites = {"en": en, "zh-cn": zh}
    published = set().union(*(shared_paths(tag) for tag in releases))
    missing = {(language, page) for language, page in published if not (sites[language] / page).is_file()}
    moves = latest_page_moves()
    for language, page in sorted(missing):
        target = moves.get((language, page.as_posix()))
        if target:
            assert (sites[language] / target).is_file(), (language, page, "missing redirect target", target)
            missing.remove((language, page))
    if not missing:
        return

    # Before tagging, the version is unknown. A backport can omit newer pages
    # only if all of its own canonical targets already exist on docs-release.
    if os.environ.get("GITHUB_REF_TYPE") != "tag":
        own = shared_paths("HEAD")
        if missing.isdisjoint(own) and own <= deployed_targets(deployed):
            print(f"::warning::Only safe for a backport. Missing from a new latest build: {sorted(missing)}")
            return
    raise AssertionError(("Missing published canonical targets", sorted(missing)))


def check_latest_titles(site):
    from check_tutorial_links import read_html

    release = metadata.version("scikit-uplift")
    for path in site.rglob("*.html"):
        head = read_html(path).head
        markers = [meta.get("content") for meta in head.select('meta[name="sklift-release"]')]
        assert markers == [release], (path, markers)
        title = head.title.get_text(strip=True)
        if path == site / "index.html":
            assert title.startswith("scikit-uplift — ") and title.count("scikit-uplift") == 1, (path, title)
        else:
            assert title.endswith(" — scikit-uplift") and release not in title, (path, title)


def check_release(site, latest, language, version):
    from check_tutorial_links import read_html

    assert not (site / "pages.xml").exists(), site
    root = f"https://www.uplift-modeling.com/{language}/"
    files = {page.relative_to(site).as_posix() for page in site.rglob("*.html")}
    assert {"index.html", "404.html", "user_guide/introduction/comparison.html"} <= files
    if language == "en":
        assert "genindex.html" in files
    for filename in sorted(files):
        page = read_html(site / filename)
        assert not page.head.select('meta[name="sklift-release"]'), filename
        if filename == "user_guide/introduction/comparison.html":
            other = "en" if language == "zh-cn" else "zh-cn"
            link, = page.select(".languages .lang-link")
            assert link["href"] == f"/{other}/latest/{filename}", link
            label = "文档" if language == "zh-cn" else "documentation"
            suffix = f" — scikit-uplift {metadata.version('scikit-uplift')} {label}"
            assert page.title.get_text(strip=True).endswith(suffix), (filename, page.title)
        links = page.head.select('link[rel~="canonical"]')
        if version == "stable":
            shared = filename not in {"404.html", "search.html"}
        else:
            shared = filename in {"index.html", "quick_start.html", "tutorials.html"} or filename.startswith(
                ("user_guide/", "tutorials/")
            )
        target = "latest" if shared else version
        expected = f"{root}{target}/{filename}"
        assert [link["href"] for link in links] == [expected], (filename, links)
        if shared:
            assert (latest / filename).is_file(), expected

    home, = read_html(site / "404.html").select('[role="main"] a.internal[href$="index.html"]')
    assert home["href"] == f"/{language}/{version}/index.html", home


if __name__ == "__main__":
    from check_tutorial_links import check_tutorials

    output = Path(sys.argv[1])
    check_published_paths(output / "docs", output / "docs-zh")
    check_latest_titles(output / "docs")
    check_latest_titles(output / "docs-zh")
    check_release(output / "tag", output / "docs", "en", "v1.2.3")
    check_release(output / "stable-en", output / "docs", "en", "stable")
    check_release(output / "stable", output / "docs-zh", "zh-cn", "stable")
    # hreflang follows latest, but downloads and Colab still use the tagged revision.
    check_tutorials(output / "tag", os.environ["READTHEDOCS_GIT_COMMIT_HASH"],
                    "https://www.uplift-modeling.com/en/latest/")
