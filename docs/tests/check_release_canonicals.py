"""Check release metadata against the pages built from the same revision for latest."""
import json
import os
import subprocess
import sys
from pathlib import Path

from check_tutorial_links import check_tutorials, read_html


def check_published_paths(en, zh):
    # A removed page disappears from both builds of this PR. Also check the
    # previous release so frozen links to latest cannot silently break.
    tag = subprocess.check_output(
        ["git", "describe", "--tags", "--abbrev=0", "--match", "v[0-9]*"], text=True
    ).strip()
    paths = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", f"{tag}:docs"], text=True).splitlines()
    for path in paths:
        if path.startswith(("user_guide/", "tutorials/")) and path.endswith((".rst", ".nblink")):
            assert (en / path).with_suffix(".html").is_file(), (tag, path)
        if path.startswith("locale/zh_CN/LC_MESSAGES/user_guide/") and path.endswith(".po"):
            page = path.removeprefix("locale/zh_CN/LC_MESSAGES/")
            assert (zh / page).with_suffix(".html").is_file(), (tag, page)
    registry = "locale/zh_CN/tutorials.json"
    if registry in paths:
        lessons = json.loads(subprocess.check_output(["git", "show", f"{tag}:docs/{registry}"]))
        for slug in lessons:
            assert (zh / "tutorials" / f"{slug}.html").is_file(), (tag, slug)


def check_release(site, latest, language, version):
    root = f"https://www.uplift-modeling.com/{language}/"
    files = {page.relative_to(site).as_posix() for page in site.rglob("*.html")}
    assert {"index.html", "404.html", "user_guide/introduction/comparison.html"} <= files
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
    check_release(output / "stable", output / "docs-zh", "zh-cn", "stable")
    # hreflang follows latest, but downloads and Colab still use the tagged revision.
    check_tutorials(output / "tag", os.environ["READTHEDOCS_GIT_COMMIT_HASH"],
                    "https://www.uplift-modeling.com/en/latest/")
