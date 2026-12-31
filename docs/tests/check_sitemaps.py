"""Check both latest page sitemaps against the sources at the expected revision."""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

from check_archived_releases import ORIGIN
from check_internal_links import source_pages
from check_tutorial_links import read_html


SITEMAP = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
LINK = "{http://www.w3.org/1999/xhtml}link"


def validate_sitemaps(maps, ref, sites=None):
    """Use tracked pages, not a directory listing that can include stale HTML."""
    groups = defaultdict(dict)
    pages = {"en": {}, "zh-cn": {}}
    for edition, filename in source_pages(ref):
        if filename == "404.html":
            continue
        language = "zh-CN" if edition == "zh-cn" else "en"
        key = filename
        if filename.startswith("tutorials/") and filename.endswith("-ru.html"):
            language = "ru"
            key = filename.removesuffix("-ru.html") + ".html"
        url = f"{ORIGIN}/{edition}/latest/{filename}"
        groups[key][language] = url
        pages[edition][url] = (filename, language, key)

    for edition, expected in pages.items():
        try:
            root = ET.fromstring(maps[edition])
        except (ET.ParseError, LookupError, ValueError) as error:
            raise ValueError(f"{edition}/latest/pages.xml: {error}") from error
        if root.tag != SITEMAP + "urlset":
            raise ValueError(f"Invalid sitemap root for {edition}: {root.tag}")
        seen = set()
        for row in root:
            url = row.findtext(SITEMAP + "loc")
            if row.tag != SITEMAP + "url" or url not in expected:
                raise ValueError(f"Unexpected {edition} sitemap entry: {url}")
            if url in seen:
                raise ValueError(f"Duplicate sitemap entry: {url}")
            seen.add(url)
            filename, language, key = expected[url]
            variants = groups[key] if len(groups[key]) > 1 else {}
            links = row.findall(LINK)
            if len(row) != 1 + len(links):
                raise ValueError(f"{url}: expected one location and only XHTML links")
            actual = [(a.get("hreflang"), a.get("href")) for a in links if a.get("rel") == "alternate"]
            if len(links) != len(variants) or dict(actual) != variants:
                raise ValueError(f"{url}: expected sitemap language links {variants}")
            if sites:
                check_html(sites[edition] / filename, url, language, variants)
        if seen != expected.keys():
            raise ValueError(f"Missing sitemap entries: {sorted(expected.keys() - seen)}")

    if sites:
        index = sites["en"] / "llms.txt"
        assert not (sites["zh-cn"] / "llms.txt").exists(), "Only English latest serves llms.txt"
        assert index.read_bytes() == (Path(__file__).resolve().parents[1] / "_extra/llms.txt").read_bytes()
        check_llms_links(index.read_text(encoding="utf-8"), pages["en"].keys() | pages["zh-cn"].keys())
        translated_paths = {filename for filename, _, _ in pages["zh-cn"].values()}
        for site in sites.values():
            check_menu_paths(site / "_static/js/version-menu.js", translated_paths)


def check_llms_links(text, urls):
    """Each list item in llms.txt should point to a canonical page in a latest sitemap."""
    items = [line for line in text.splitlines() if line.startswith("- ")]
    if not items:
        raise ValueError("No links in llms.txt")
    for line in items:
        match = re.match(r"- \[[^\]]+\]\(([^)]+)\)", line)
        if not match or match.group(1) not in urls:
            raise ValueError(f"Invalid llms.txt entry: {line}")


def check_menu_paths(path, expected):
    """Compare the standalone menu's embedded JSON list with the Chinese sitemap."""
    source = path.read_text(encoding="utf-8")
    match = re.search(r"\binstall\s*\(\s*window\s*,\s*new\s+Set\s*\(\s*(\[.*?\])\s*\)", source, re.DOTALL)
    if not match:
        raise ValueError(f"{path}: missing translation list")
    actual = set(json.loads(match.group(1)))
    if actual != expected:
        raise ValueError(f"{path}: missing translations {sorted(expected - actual)}, "
                         f"unexpected translations {sorted(actual - expected)}")


def check_html(path, url, language, variants):
    html = read_html(path)
    assert html.html["lang"] == language, path
    assert [a["href"] for a in html.head.select('link[rel~="canonical"]')] == [url], path
    for meta in html.head.select('meta[name="robots" i], meta[name="googlebot" i]'):
        assert not re.search(r"\b(noindex|none)\b", meta.get("content", ""), re.I), path
    # HTML already links the English and Russian tutorials. XML adds Chinese.
    for link in html.head.select('link[rel~="alternate"][hreflang]'):
        assert link["href"] == variants.get(link["hreflang"]), path


if __name__ == "__main__":
    sites = {"en": Path(sys.argv[1]), "zh-cn": Path(sys.argv[2])}
    for site in sites.values():
        assert not (site / "sitemap.xml").exists(), f"{site} would override the Read the Docs version sitemap"
    validate_sitemaps({lang: (site / "pages.xml").read_bytes() for lang, site in sites.items()}, "HEAD", sites)
