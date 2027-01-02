"""Check a Chinese HTML build against the corresponding English HTML and gettext output."""
import argparse
import csv
import json
import math
import re
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from babel.messages.pofile import read_po
import nbformat

from check_tutorial_links import (
    HILLSTROM_NOTEBOOKS, check_downloads, check_hillstrom_links, check_local_links, read_html,
)


CHINESE = re.compile(r"[\u4e00-\u9fff]")
LOCALE = Path(__file__).resolve().parents[1] / "locale/zh_CN/LC_MESSAGES"
DOCS = Path(__file__).resolve().parents[1]
X5 = "tutorials/retailhero-uplift-models"


def read_registry(complete):
    registry = json.loads((DOCS / "locale/zh_CN/tutorials.json").read_text(encoding="utf-8"))
    sources = {p.stem for p in (DOCS / "tutorials").glob("*.nblink")}
    catalog = re.findall(r"tutorials/([\w-]+)", (DOCS / "tutorials.rst").read_text(encoding="utf-8"))
    assert len(catalog) == len(sources) and set(catalog) == sources
    canonical = {name.removesuffix("-ru") if name.removesuffix("-ru") in sources else name
                 for name in sources}
    assert registry.keys() <= canonical
    if complete:
        assert registry.keys() == canonical, canonical.symmetric_difference(registry)
    for slug, item in registry.items():
        source = json.loads((DOCS / "tutorials" / (slug + ".nblink")).read_text(encoding="utf-8"))
        stem = Path(source["path"]).stem.removesuffix("_EN")
        assert item["file"] == stem + "_ZH.ipynb", (slug, item["file"])
    assert len({item["file"] for item in registry.values()}) == len(registry)
    assert (set(item["file"] for item in registry.values())
            == {p.name for p in (DOCS.parent / "notebooks").glob("*_ZH.ipynb")})
    return {"tutorials/" + name: item for name, item in registry.items()}


def check_tutorials(zh, index, lessons, base):
    expected = {doc + ".html" for doc in lessons}
    titles = dict(zip(index["docnames"], index["titles"], strict=True))
    assert len(titles) == len(index["docnames"])
    assert {name + ".html" for name in titles if name.startswith("tutorials/")} == expected

    def check_menu(page, selector):
        links = read_html(zh / page).select(selector + " a[href]")
        found = []
        for a in links:
            target = urljoin(base + page, a["href"]).split("#")[0]
            if "/tutorials/" in target:
                assert target.startswith(base) and CHINESE.search(a.text), (page, a)
                if "#" not in a["href"] or a["href"] == "#":
                    found.append(target.removeprefix(base))
        assert set(found) == expected and len(found) == len(expected), (page, found)

    catalog = read_html(zh / "tutorials.html")
    assert not catalog.select('[role="main"] a[href^="http"], [role="main"] a[href*=".ipynb"]')
    check_menu("tutorials.html", '[role="main"]')
    assert catalog.select_one('.site-links a[aria-current="page"][href="#"]')
    downloads = set()
    for name, item in lessons.items():
        filename = name + ".html"
        page = zh / filename
        check_menu(filename, ".bd-docs-nav")
        html = read_html(page)
        assert CHINESE.search(titles[name]) and CHINESE.search(item["title"])
        assert [t["content"] for t in html.select('meta[name="description"]')] == [item["description"]]
        assert CHINESE.search(item["description"])
        doc = html.select_one('[role="main"]')
        assert not doc.select('a[href*="colab.research.google.com"]')
        # Nested Markdown code in a link label can leak raw reST and leave a
        # bare /en/latest/ URL that Sphinx cannot rebase on a tagged build.
        for link in doc.select('a[href*="uplift-modeling.com/"]'):
            assert link.get_text(strip=True) != link["href"], (filename, link)
        expected_files = {item["file"]}
        if name in HILLSTROM_NOTEBOOKS:
            expected_files.update(check_hillstrom_links(page, name, chinese=True))
        files = check_downloads(zh, page, doc.select("a[download]"), expected_files)
        downloads.update(files.values())
        file = files[item["file"]]
        assert page.with_suffix(".ipynb").read_bytes() == file.read_bytes()
        notebook = nbformat.read(file, as_version=4)
        nbformat.validate(notebook)
        code = [cell for cell in notebook.cells if cell.cell_type == "code" and cell.source.strip()]
        assert [cell.execution_count for cell in code] == list(range(1, len(code) + 1)), name
        assert all(CHINESE.search(c.source) or c.source.strip() == '---'
                   for c in notebook.cells if c.cell_type == 'markdown'), name
        outputs = [out for c in code for out in c.outputs]
        assert not any(o.output_type == "error" for o in outputs)
        figures = [o for o in outputs if {"image/png", "image/svg+xml"} & o.get("data", {}).keys()]
        assert len(doc.select(".nboutput img")) == len(figures), name
        assert all(CHINESE.search(o.metadata["alt"]) for o in figures)
    published = {p for p in zh.rglob("*.ipynb") if p.relative_to(zh).parts[0] != ".doctrees"}
    assert published == downloads | {zh / (name + ".ipynb") for name in lessons}
    assert not list(zh.rglob("*.nblink"))
    if (zh / "sitemap.xml").is_file():
        import xml.etree.ElementTree as ET
        urls = {e.text for e in ET.parse(zh / "sitemap.xml").iterfind(".//{*}loc")}
        assert {u for u in urls if "/tutorials/" in u} == {base + page for page in expected}

    lesson = X5 + ".html"
    doc = read_html(zh / lesson).select_one('[role="main"]')
    assert len(doc.select('.nboutput img')) == 4
    assert len(doc.select('div.math')) >= 10
    assert len(doc.select('a[href^="#"]:not(.headerlink)')) >= 10
    for source in ("index", "quick_start", "user_guide/introduction/comparison",
                   "user_guide/models/solo_model", "user_guide/models/revert_label",
                   "user_guide/models/two_models"):
        page = zh / (source + ".html")
        links = read_html(page).select(f'[role="main"] a[href$="{lesson}"]')
        assert links and all((page.parent / a["href"]).resolve() == zh / lesson
                             and "英文" not in a.text for a in links), source
    expected = DOCS.parent / "notebooks/RetailHero_ZH.ipynb"

    # A tutorial must display the same ranking, CSV preview and feature scores
    # in all three languages. Compare the executable cells as well as the text.
    def final_steps(path):
        notebook = nbformat.read(path, as_version=4)
        nbformat.validate(notebook)
        ranking, submission, importance = [c for c in notebook.cells if c.cell_type == "code"][-3:]
        rows = list(csv.reader(submission.outputs[0].text.splitlines()))
        assert rows[0] == ["client_id", "uplift"] and len(rows) > 1
        return ([ranking.source, submission.source, importance.source],
                ranking.outputs[0].data["text/plain"], importance.outputs[0].data["text/plain"],
                rows[1:])

    chinese = final_steps(expected)
    for original in ("RetailHero_EN.ipynb", "RetailHero.ipynb"):
        reference = final_steps(expected.with_name(original))
        assert chinese[:3] == reference[:3], original
        for (key, score), (ref_key, ref_score) in zip(chinese[3], reference[3], strict=True):
            assert key == ref_key and math.isclose(float(score), float(ref_score),
                                                   rel_tol=0, abs_tol=1e-12), key


def check_catalog(name, templates):
    with (templates / (name + ".pot")).open("rb") as src:
        messages = read_po(src, abort_invalid=True)
    with (LOCALE / (name + ".po")).open("rb") as src:
        translated = read_po(src, abort_invalid=True)
    for message in messages:
        if message.id:
            entry = translated.get(message.id)
            assert entry and entry.string.strip() and not entry.fuzzy, (name, message.id)


def check_carousels(html, filename):
    steps = html.select('section.carousel-step')
    scripts = html.select('script[src$="/js/carousel.js"]')
    styles = html.select('link[href$="/css/carousel.css"]')
    assert len(scripts) == len(styles) == int(bool(steps)), filename
    if not steps:
        return
    for label in ("label", "back", "next", "restart", "all", "single"):
        assert CHINESE.search(scripts[0]["data-" + label]), (filename, label)
    # Titles without source locations can disappear from gettext entirely.
    # Check the rendered headings as well as the message catalogs.
    for step in steps:
        heading = step.find(re.compile(r"^h[1-6]$"), recursive=False)
        assert heading and CHINESE.search(heading.text), (filename, step["id"])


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


def check_templates(sites):
    for locale, (_, folder) in sites.items():
        for path in folder.rglob("*.html"):
            filename = path.relative_to(folder).as_posix()
            html = read_html(path)
            robots = html.select('head meta[name="robots" i], head meta[name="googlebot" i]')
            directives = [(tag["name"].lower(), tag.get("content")) for tag in robots]
            expected = [("robots", "noindex,follow")] if filename in {"404.html", "search.html"} else []
            assert directives == expected, (locale, filename, directives)
            desktop = html.select(".site-links > a, .site-links .more a:not(:first-child)")
            mobile = html.select(".mobile-links nav a")
            assert len(desktop) == len(mobile) >= 8, (locale, filename)
            assert [(a["href"], a.text) for a in desktop] == [
                (a["href"], a.text) for a in mobile
            ], (locale, filename)
            assert html.select_one(".more a")["href"] == desktop[4]["href"]
            if filename == "index.html":
                assert len(html.select("#why-sklift.why-row a")) == 3
                assert html.select_one("#synthetic-example #synthetic-note")
                assert html.select_one("#trial #hillstrom-comparison")
                assert html.select_one('.editions summary').text.strip() == 'latest'
            author, = html.select('footer [role="contentinfo"] a[href="https://uk.linkedin.com/in/maks-sh"]')
            assert author.get_text(strip=True) == "Maksim Shevchenko", (locale, filename)
            if filename == "user_guide/models/r_learner.html":
                for selector, en_label, zh_label in (
                    (".site-links", "Navigation menu", "导航菜单"),
                    (".mobile-links nav", "Mobile navigation menu", "移动端导航菜单"),
                    ("nav:has(> .bd-breadcrumbs)", "Breadcrumb", "当前位置"),
                    ("footer.study-footer", "Footer", "页脚"),
                ):
                    label = zh_label if locale == "zh-cn" else en_label
                    landmark, = html.select(selector)
                    assert landmark.get("aria-label") == label, (locale, selector)
            cards = html.select(".translation-feedback")
            if locale == "zh-cn":
                card, = cards
                assert card.find_parent("footer") and "LLM" in card.text
                link, = card.select("a[href]")
                assert link["href"] == "https://github.com/maks-sh/scikit-uplift/issues/290", filename
            else:
                assert not cards, filename


def translated_math(formula):
    # Only the explanatory labels in the equations are localized.
    labels = {
        "Policy gain": "策略增益", "policy": "候选策略", "reference": "参照策略",
        "Uplift": "增量", "Response": "响应",
        "Selected customers": "入选顾客", "Everyone": "全部顾客",
        "Weight": "权重", "Advantage": "优势", "Qini curve": "Qini 曲线",
        "Treatment share": "干预组占比", "Uplift curve": "增量曲线",
    }
    for source, translation in labels.items():
        formula = formula.replace(r"\text{" + source + "}", r"\text{" + translation + "}")
    return formula


def check_pages(en, zh, templates, complete=False):
    lessons = read_registry(complete)
    tutorials = set(lessons) | {"tutorials"}
    pages = {p.relative_to(LOCALE).with_suffix("").as_posix() for p in LOCALE.rglob("*.po")}
    for page in pages:
        check_catalog(page, templates)
    pages.remove("sphinx")  # Jinja template strings
    pages.update(tutorials)
    files = {p.relative_to(zh).as_posix() for p in zh.rglob("*.html")}
    assert files == {p + ".html" for p in pages} | {"search.html"}, files
    data = (zh / "searchindex.js").read_text(encoding="utf-8").strip()
    index = json.loads(data.removeprefix("Search.setIndex(").removesuffix(")"))
    assert set(index["docnames"]) == pages, index["docnames"]
    assert {"增量建模", "数据集", "贡献指南", "项目荣誉榜"} <= index["titleterms"].keys()
    for term, chapter in {
        "干预策略": "policies/index",
        "增量评估": "metrics/index",
        "增量评估指标": "metrics/index",
        "营销预算": "metrics/budget",
        "多种干预": "models/dr_learner",
    }.items():
        hits = index["titleterms"].get(term, [])
        assert index["docnames"].index("user_guide/" + chapter) in (
            [hits] if isinstance(hits, int) else hits
        ), (term, chapter)

    canonical = read_html(zh / "index.html").select_one('link[rel="canonical"]')
    base = urljoin(canonical["href"], "./") if canonical else "https://www.uplift-modeling.com/zh-cn/latest/"
    assert "/zh-cn/" in base, base
    assert read_html(zh / "index.html").select_one('.utilities a[href="search.html"]')
    search = read_html(zh / "search.html").select_one('.bd-search-container form input[name="q"]')
    assert search["placeholder"] == search["aria-label"] == "搜索文档"
    check_tutorials(zh, index, lessons, base)
    for lesson in HILLSTROM_NOTEBOOKS.keys() & lessons.keys():
        # A single download has no local copy of the other notebook.
        for site in (en, zh):
            source = site / (lesson + ".ipynb")
            intro = nbformat.read(source, as_version=4).cells[0].source
            assert not re.search(r"\]\((?:\./)?[\w-]+\.ipynb\)", intro), source

        page = en / (lesson + ".html")
        expected = {HILLSTROM_NOTEBOOKS[lesson] + ".ipynb"} | check_hillstrom_links(page, lesson)
        check_downloads(en, page, read_html(page).select('[role="main"] a[download]'), expected)
    sites = {"zh-cn": (base, zh), "en": ("https://www.uplift-modeling.com/en/latest/", en)}
    check_templates(sites)
    api = read_html(zh / "api/index.html")
    assert api.select_one('[role="main"] a[href="/en/latest/api/index.html"]')
    for _, site in sites.values():
        # Line numbers in the rendered text break Python copied from Markdown.
        quick_start = site / "quick_start.html"
        examples = read_html(quick_start).select(
            '[role="main"] :is(.highlight-python, .highlight-python3, .highlight-py, .highlight-py3) pre'
        )
        assert examples, quick_start
        for number, example in enumerate(examples, 1):
            compile(example.get_text(), f"{quick_start} block {number}", "exec")

        menu = read_html(site / "api/index.html").select_one(".directory")
        assert menu.select_one('#api-migration a[href="../migration.html"]')
        assert len(menu.select('a[href="../migration.html"]')) == 1

        model_dir = site / "user_guide/models"
        models = read_html(model_dir / "index.html")
        # A lesson already linked in the text is omitted from the closing list.
        source = (DOCS / 'user_guide/models/index.rst').read_text(encoding='utf-8')
        chapters = [name + '.html' for name in re.findall(
            r'^   ([\w-]+)$', source.split('.. toctree::', 1)[1], re.M)]
        assert set(chapters) <= {a["href"] for a in models.select('[role="main"] a[href]')}
        assert chapters, site
        meta = models.select_one("#how-do-the-five-meta-learners-estimate-uplift")
        assert meta and meta.select_one("#s-learner-vs-t-learner"), site
        assert meta.select_one("#how-does-an-s-learner-differ-from-a-t-learner"), site
        diagram = models.select_one("#uplift-approaches-map img")
        expected_diagram = "uplift_approaches.zh_CN.svg" if site == zh else "uplift_approaches.svg"
        assert diagram and diagram["src"].endswith(expected_diagram) and diagram.get("alt"), site
        for page in ["index.html", *chapters]:
            menu = read_html(model_dir / page).select(".bd-docs-nav .toctree-l1.current .toctree-l2 > a")
            assert [page if a["href"] == "#" else a["href"] for a in menu] == chapters, (site, page)
    for filename in sorted(files):
        html = read_html(zh / filename)
        check_carousels(html, filename)
        assert html.html["lang"] == "zh-CN" and CHINESE.search(html.title.text), filename
        links = html.select('link[rel="canonical"]')
        assert [link["href"] for link in links] == ([base + filename] if canonical else []), filename
        assert not html.select("link[hreflang]"), filename
        for link in html.select('a[href*="tutorials/"]'):
            target = urljoin(base + filename, link["href"]).split("#")[0]
            if "lang-link" in link.get("class", []):
                assert filename.startswith("tutorials/") and link["hreflang"] in ("en", "ru")
                suffix = "-ru.html" if link["hreflang"] == "ru" else ".html"
                assert target == sites["en"][0] + filename.removesuffix(".html") + suffix
            elif target.startswith(base):
                assert target.removeprefix(base).removesuffix(".html") in lessons, link
            elif "/en/" in target:
                assert target.endswith("-ru.html") and "俄文" in link.text, link
                assert target.removeprefix(sites["en"][0]).removesuffix("-ru.html") in lessons, link
        references = html.select('footer a[href$="changelog.html"]')
        assert [(a.text, urljoin(base + filename, a["href"])) for a in references] == [
            ("版本历史（英文）", sites["en"][0] + "changelog.html"),
        ], filename
        if filename == "404.html":
            home, = html.select('[role="main"] a.internal[href$="index.html"]')
            assert home.get_text(strip=True) == "首页"
            assert urljoin(base + filename, home["href"]) == base + "index.html"
        check_links(html, filename, sites)
        original = read_html(en / filename)
        assert original.html["lang"] == "en", filename
        if filename in {"hall_of_fame.html", "contributing.html"}:
            selector = '[role="main"] a[href^="https://"]'
            assert [a["href"] for a in html.select(selector)] == [
                a["href"] for a in original.select(selector)
            ], filename
        if original.select_one('meta[name="description"]'):
            assert CHINESE.search(html.select_one('meta[name="description"]')["content"]), filename
        for image in html.select('[role="main"] img'):
            assert CHINESE.search(image.get("alt", "")), (filename, image)
            if filename == "user_guide/metrics/uplift-calibration.html" and image["src"].endswith(".svg"):
                assert image["src"].endswith(".zh_CN.svg"), (filename, image)
        for ref in html.select('[role="main"] .xref'):
            assert ref.find_parent("a", href=True), (filename, ref)
        if filename.removesuffix(".html") in tutorials:
            # The catalog is shorter and the notebook has its own headings and examples.
            continue
        for selector in ('[role="main"] pre', '[role="main"] .math'):
            expected = [s.text for s in original.select(selector)]
            if selector.endswith(".math") and filename in {
                "user_guide/metrics/rate.html", "user_guide/metrics/qini-curve.html",
                "user_guide/metrics/policy.html", "user_guide/policies/ab_test.html",
            }:
                expected = [translated_math(formula) for formula in expected]
            assert expected == [s.text for s in html.select(selector)], filename
        for node in original.select('[role="main"] [id]'):
            assert html.find(id=node["id"]), (filename, node["id"])
    print(f"Checked {len(pages)} translated documents, search, navigation, assets and English targets.")
    return lessons


def check_archive(folder, lessons):
    page = folder / "index.html"
    html = read_html(page)
    check_carousels(html, page)
    assert html.html["lang"] == "zh-CN"
    expected = {item["file"] for item in lessons.values()}
    for lesson in HILLSTROM_NOTEBOOKS.keys() & lessons.keys():
        expected.update(check_hillstrom_links(page, lesson, chinese=True, archive=True))
    check_downloads(folder, page, html.select('a[download][href$=".ipynb"]'), expected)
    assert html.select_one('[role="main"] img[src]')
    hall = html.find(id="document-hall_of_fame").find_next("section")
    years = hall.select("#by-year a[href]")
    assert {"2023", "2024", "2025", "2026"} <= {a.text for a in years}
    for link in years:
        target = html.find(id=urlsplit(link["href"]).fragment)
        assert target and target.name == "section" and hall in target.parents, link
        assert target.select_one(".toc-backref").text == link.text, link
    assert not html.select('[href$="search.html"], form[action$="search.html"]')
    check_local_links(html, page)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("en", "zh", "gettext"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--complete", action="store_true")
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    lessons = check_pages(args.en.resolve(), args.zh.resolve(), args.gettext.resolve(), args.complete)
    if args.archive:
        check_archive(args.archive.resolve(), lessons)
