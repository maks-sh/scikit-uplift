"""Check the published User Guide URLs and fragment targets in both HTML builds."""

import json
import sys
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup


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
                "id2": "uplift-by-percentile.html#weighted-average-uplift",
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
