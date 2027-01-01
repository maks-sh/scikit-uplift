"""Check the published User Guide URLs and fragment targets in both HTML builds."""

import json
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

from bs4 import BeautifulSoup


class ArchiveGuideAnchors(HTMLParser):
    """Check permalinks in the combined book without loading the notebook DOM."""

    def __init__(self):
        super().__init__()
        self.owner = ""
        self.targets = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        key = attrs.get("id", "")
        if tag == "span" and key.startswith("document-"):
            self.owner = key
        in_guide = self.owner.startswith("document-user_guide/")
        if key:
            previous = self.targets.setdefault(key, self.owner)
            if previous != self.owner and (in_guide or previous.startswith("document-user_guide/")):
                raise ValueError(f"Duplicate archive ID {key} in {previous} and {self.owner}")
        if in_guide and tag == "a" and "headerlink" in attrs.get("class", "").split():
            target = unquote(attrs["href"].removeprefix("#"))
            if self.targets.get(target) != self.owner:
                raise ValueError(f"Misplaced archive permalink #{target} in {self.owner}")


def check_citation_urls(main, page, lookup):
    blocks = main.select("section#references")
    # A references rubric ends at the next rubric or section.
    rubric = main.select_one(".rubric#references")
    if rubric:
        for sibling in rubric.find_next_siblings():
            if sibling.name == "section" or "rubric" in sibling.get("class", []):
                break
            blocks.append(sibling)
    for block in blocks:
        for link in block.select("a.external[href]"):
            url = link["href"].split("#")[0]
            assert url in lookup, (page, url)


def check_references(root):
    registry = Path(__file__).resolve().parents[1] / "_data/references.json"
    papers = json.loads(registry.read_text(encoding="utf-8"))
    catalog = BeautifulSoup((root / "references.html").read_text(encoding="utf-8"), "html.parser")
    entries = catalog.select(".reading-entry")
    assert Counter(e.strong.text for e in entries) == Counter(p["title"] for p in papers)
    lookup = {u: p["title"] for p in papers for u in [p["url"], *p.get("aliases", [])] if u}
    expected = {p["title"]: set() for p in papers}
    for page in root.rglob("*.html"):
        main = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser").select_one('[role="main"]')
        assert any(
            not hint.find_parent("details") and not hint.find_parent(class_="carousel-step")
            for hint in main.select(".admonition.hint")
        ), f"No visible hint on {page}"
        for step in main.select("section.carousel-step"):
            heading = step.find(re.compile(r"^h[1-6]$"), recursive=False)
            title = re.sub(r"^\d+\.\s*", "", heading.get_text(strip=True).rstrip("¶\uf0c1"))
            for image in step.select("img"):
                alt = image.get("alt", "").strip()
                assert alt and alt != title, (page, step["id"], alt)
        if page.parent.name in {"introduction", "models", "metrics", "policies"}:
            examples = main.select_one("section#python-examples")
            assert examples and examples.select_one("pre"), page
            assert examples.select_one('a[href*="tutorials/"]'), page
            assert examples.find_next_sibling("section", id="references"), page
            for block in examples.select("pre"):
                compile(block.get_text(), str(page), "exec")
        if page.name == "references.html":
            continue
        if page == root / "index.html":
            assert len(main.select(".guide-roadmap li a")) == 7, page
            assert main.select_one('.guide-resources a[href="datasets/index.html"]'), page
            assert main.select_one('.guide-resources p#references a[href="references.html"]'), page
        if page == root / "introduction/index.html":
            assert not main.select_one('section#references a[href="../references.html"]'), page
        check_citation_urls(main, page, lookup)
        for link in main.select("a.external[href]"):
            url = link["href"].split("#")[0]
            if url in lookup:
                expected[lookup[url]].add(page.relative_to(root).as_posix())
    for entry in entries:
        actual = {a["href"] for a in entry.select("a.internal")}
        assert actual == expected[entry.strong.text], (entry.strong.text, actual)
    return expected


def check(directory, pages):
    failures = []
    for path, anchors in pages.items():
        file = directory / "user_guide" / path
        if not file.is_file():
            failures.append(f"Missing {file}")
            continue
        page = BeautifulSoup(file.read_text(encoding="utf-8"), "html.parser")
        main = page.select_one('[role="main"]')
        if not main or not main.h1:
            failures.append(f"No guide content at {file}")
            continue
        counts = Counter(node["id"] for node in main.select("[id]"))
        for anchor in anchors:
            if counts[anchor] != 1:
                failures.append(f"{file}#{anchor} has {counts[anchor]} targets")
        if path == "metrics/index.html":
            # A surviving numeric ID must still land on its original topic.
            expected = {
                "id1": "uplift-by-percentile.html#id1",
                "id2": "../../migration.html#migrate-from-weighted-average-uplift",
                "weighted-average-uplift": "../../migration.html#migrate-from-weighted-average-uplift",
                "id3": "choosing-an-uplift-metric.html#cheat-sheet",
                "id4": "uplift-by-percentile.html#id4",
                "id5": "choosing-an-uplift-metric.html#compare-curves",
            }
            for anchor, href in expected.items():
                if not main.find("a", id=anchor, href=href):
                    failures.append(f"Wrong metrics target at {file}#{anchor}")
            for link in main.select("a.metric-bookmark"):
                target, fragment = link["href"].split("#")
                destination = BeautifulSoup((file.parent / target).read_text(encoding="utf-8"), "html.parser")
                if len(destination.find_all(id=fragment)) != 1:
                    failures.append(f"Invalid destination for {file}#{link['id']}")
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"{directory}: {len(pages)} pages, {sum(map(len, pages.values()))} anchors")


if __name__ == "__main__":
    manifest = Path(__file__).with_name("published_guide.json")
    inventory = json.loads(manifest.read_text(encoding="utf-8"))
    en, zh = sys.argv[1:]
    check(Path(en), inventory["en"])
    check(Path(zh), inventory["zh-cn"])
    assert check_references(Path(en) / "user_guide") == check_references(Path(zh) / "user_guide")
