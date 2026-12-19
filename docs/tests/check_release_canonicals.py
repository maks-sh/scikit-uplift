"""Check release metadata against the pages built from the same revision for latest."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from packaging.version import Version

from check_tutorial_links import check_tutorials, read_html


def shared_paths(ref):
    """List the shared HTML targets from a release without executing its code."""
    paths = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", f"{ref}:docs"], text=True).splitlines()
    pages = set()
    for path in paths:
        if path in {"index.rst", "quick_start.rst", "tutorials.rst"} or (
            path.startswith(("user_guide/", "tutorials/")) and path.endswith((".rst", ".nblink"))
        ):
            pages.add(("en", Path(path).with_suffix(".html")))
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


def check_published_paths(en, zh):
    # Older and equal tags do not advance docs-release. Their target pages
    # have to exist on the deployed branch, not just in the candidate build.
    if os.environ.get("GITHUB_REF_TYPE") == "tag":
        deployed = "refs/remotes/origin/docs-release"
        current = release_tags("--points-at", deployed)
        assert current, "docs-release must point to a release tag"
        candidate = os.environ["GITHUB_REF_NAME"]
        if Version(candidate) <= max(map(Version, current)):
            missing = shared_paths("HEAD") - shared_paths(deployed)
            assert not missing, (candidate, "missing from docs-release", sorted(missing))
            return

    # Frozen links outlive individual releases. git describe can return HEAD
    # itself in tag CI and miss paths removed by this very release.
    releases = release_tags()
    assert releases, "Fetch the release tags before checking published paths"
    sites = {"en": en, "zh-cn": zh}
    for tag in releases:
        for language, page in shared_paths(tag):
            assert (sites[language] / page).is_file(), (tag, language, page)


def check_release(site, latest, language, version):
    root = f"https://www.uplift-modeling.com/{language}/"
    files = {page.relative_to(site).as_posix() for page in site.rglob("*.html")}
    assert {"index.html", "404.html", "user_guide/introduction/comparison.html"} <= files
    if language == "en":
        assert "genindex.html" in files
    for filename in sorted(files):
        page = read_html(site / filename)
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
    output = Path(sys.argv[1])
    check_published_paths(output / "docs", output / "docs-zh")
    check_release(output / "tag", output / "docs", "en", "v1.2.3")
    check_release(output / "stable-en", output / "docs", "en", "stable")
    check_release(output / "stable", output / "docs-zh", "zh-cn", "stable")
    # hreflang follows latest, but downloads and Colab still use the tagged revision.
    check_tutorials(output / "tag", os.environ["READTHEDOCS_GIT_COMMIT_HASH"],
                    "https://www.uplift-modeling.com/en/latest/")
