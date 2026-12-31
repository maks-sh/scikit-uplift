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
            # Automatic numbering can leave a valid ID on the wrong figure.
            for anchor, selector in {
                "id1": "#uplift-by-percentile #id1",
                "id2": "#uplift-by-percentile #id2",
                "id3": "#id3 + table#metric-decision-table",
                "id4": "#percentile-response-bars #id4",
                "id5": "#qini-reference-areas #id5",
            }.items():
                if not main.select_one(selector):
                    failures.append(f"Wrong metrics target at {file}#{anchor}")
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"{directory}: {len(pages)} pages, {sum(map(len, pages.values()))} anchors")


if __name__ == "__main__":
    manifest = Path(__file__).with_name("published_guide.json")
    inventory = json.loads(manifest.read_text(encoding="utf-8"))
    en, zh = sys.argv[1:]
    check(Path(en), inventory["en"])
    check(Path(zh), inventory["zh-cn"])
