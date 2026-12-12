"""Check a Chinese HTML build against the corresponding English HTML and gettext output."""
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from babel.messages.pofile import read_po

from check_tutorial_links import read_html


CHINESE = re.compile(r"[\u4e00-\u9fff]")
LOCALE = Path(__file__).resolve().parents[1] / "locale/zh_CN/LC_MESSAGES"


def check_catalog(name, templates):
    with (templates / (name + ".pot")).open("rb") as src:
        messages = read_po(src, abort_invalid=True)
    with (LOCALE / (name + ".po")).open("rb") as src:
        translated = read_po(src, abort_invalid=True)
    for message in messages:
        if message.id:
            entry = translated.get(message.id)
            assert entry and entry.string.strip() and not entry.fuzzy, (name, message.id)


def check_links(html, filename, sites):
    for tag in html.select("a[href], img[src], script[src], link[href], form[action]"):
        href = tag.get("href") or tag.get("src") or tag.get("action") or ""
        url = urlsplit(urljoin(sites["zh-cn"][0] + filename, href))
        for prefix, folder in sites.values():
            if url.geturl().startswith(prefix):
                target = folder / unquote(url.path.removeprefix(urlsplit(prefix).path))
                assert target.is_file(), (filename, href)
                if target.suffix == ".html" and url.fragment:
                    assert read_html(target).find(id=unquote(url.fragment)), (filename, href)
                break
        else:
            assert url.hostname != urlsplit(sites["zh-cn"][0]).hostname, (filename, href)


def check_pages(en, zh, templates):
    pages = {p.relative_to(LOCALE).with_suffix("").as_posix() for p in LOCALE.rglob("*.po")}
    for page in pages:
        check_catalog(page, templates)
    pages.remove("sphinx")  # Jinja template strings
    files = {p.relative_to(zh).as_posix() for p in zh.rglob("*.html")}
    assert files == {p + ".html" for p in pages} | {"search.html"}, files
    data = (zh / "searchindex.js").read_text(encoding="utf-8").strip()
    index = json.loads(data.removeprefix("Search.setIndex(").removesuffix(")"))
    assert set(index["docnames"]) == pages, index["docnames"]
    assert {"增量建模", "数据集"} <= index["titleterms"].keys()

    canonical = read_html(zh / "index.html").select_one('link[rel="canonical"]')
    base = urljoin(canonical["href"], "./") if canonical else "https://www.uplift-modeling.com/zh-cn/latest/"
    assert "/zh-cn/" in base, base
    sites = {"zh-cn": (base, zh), "en": (base.replace("/zh-cn/", "/en/", 1), en)}
    for filename in sorted(files):
        html = read_html(zh / filename)
        assert html.html["lang"] == "zh-CN" and CHINESE.search(html.title.text), filename
        links = html.select('link[rel="canonical"]')
        assert [link["href"] for link in links] == ([base + filename] if canonical else []), filename
        assert not html.select("link[hreflang]"), filename
        check_links(html, filename, sites)
        original = read_html(en / filename)
        assert original.html["lang"] == "en", filename
        if original.select_one('meta[name="description"]'):
            assert CHINESE.search(html.select_one('meta[name="description"]')["content"]), filename
        for image in html.select('[role="main"] img'):
            assert CHINESE.search(image.get("alt", "")), (filename, image)
        for ref in html.select('[role="main"] .xref'):
            assert ref.find_parent("a", href=True), (filename, ref)
        for selector in ('[role="main"] pre', '[role="main"] .math'):
            assert [s.text for s in original.select(selector)] == [s.text for s in html.select(selector)], filename
        for node in original.select('[role="main"] [id]'):
            assert html.find(id=node["id"]), (filename, node["id"])
    print(f"Checked {len(pages)} translated documents, search, navigation, assets and English targets.")


if __name__ == "__main__":
    check_pages(*(Path(arg).resolve() for arg in sys.argv[1:]))
