"""Validate the published notebook pages, including saved figure accessibility.

Usage: python docs/tests/check_notebook_accessibility.py HTML REVISION [BASELINE_HTML]
The optional baseline preserves every published section anchor while allowing new
sections. Run after Sphinx and check_tutorial_links.py.
"""
import json
import re
import shlex
import sys
from collections import Counter
from pathlib import Path

import nbformat
from IPython.core.inputtransformer2 import TransformerManager

from check_tutorial_links import read_html, check_local_links


def check_setup(source, path):
    commands = (
        shlex.split(command.replace('\\\n', ""), comments=True)
        for command in re.findall(r"^%pip install ((?:[^\n]*\\\n)*[^\n]*)", source, re.M)
    )
    requirement = re.compile(r"scikit-uplift(?:>=[0-9]+\.[0-9]+\.[0-9]+)?")
    assert any(("--upgrade" in args or "-U" in args) and any(map(requirement.fullmatch, args))
               for args in commands), (
        path, "The command installing scikit-uplift must request an upgrade"
    )


def check(site, revision, baseline=None):
    docs = Path(__file__).resolve().parents[1]
    descriptions_by_page = json.loads((docs / "notebook_descriptions.json").read_text())
    image_aliases = json.loads((docs / "notebook_image_aliases.json").read_text())
    image_dir = site / "_images"
    for old_name, current_name in image_aliases.items():
        assert (image_dir / old_name).read_bytes() == (image_dir / current_name).read_bytes(), old_name
    sources = set((docs.parent / "notebooks").glob("*.ipynb"))
    linked_sources = set()
    totals = Counter()
    titles, descriptions = set(), set()
    transform = TransformerManager()
    for link in sorted((docs / "tutorials").glob("*.nblink")):
        slug = link.stem
        description = descriptions_by_page[slug]
        source = (link.parent / json.loads(link.read_text())["path"]).resolve()
        linked_sources.add(source)
        notebook = nbformat.read(source, as_version=4)
        nbformat.validate(notebook)
        widget_state = notebook.metadata.get("widgets", {}).get("application/vnd.jupyter.widget-state+json")
        if widget_state is not None:
            assert isinstance(widget_state.get("state"), dict), (source, "Invalid Jupyter widget state")
        markdown = "\n".join(c.source for c in notebook.cells if c.cell_type == "markdown")
        assert len(re.findall(r"^# ", markdown, re.M)) == 1, source
        setup = next(c for c in notebook.cells if c.cell_type == "code")
        check_setup(setup.source, source)
        figure_descriptions = Counter()
        for cell in notebook.cells:
            if cell.cell_type == "code":
                compile(transform.transform_cell(cell.source), str(source), "exec")
                for output in cell.get("outputs", []):
                    if any(k.startswith("image/") for k in output.get("data", {})):
                        assert output.metadata.get("filename") and output.metadata.get("alt"), source
                        figure_descriptions[output.metadata["alt"]] += 1
                        totals["saved_figures"] += 1

        page = site / "tutorials" / (slug + ".html")
        html = read_html(page)
        article = html.select_one('[role="main"]')
        assert len(article.find_all("h1")) == 1, page
        assert len(article.find_all("h2")) >= 3, page
        title = html.title.get_text(strip=True)
        assert title not in titles, title
        titles.add(title)
        metas = html.head.select('meta[name="description"]')
        assert len(metas) == 1 and metas[0]["content"] == description, page
        assert description not in descriptions, page
        descriptions.add(description)
        assert html.html["lang"] == ("ru" if slug.endswith("-ru") else "en"), page
        assert not html.select('meta[name="robots"][content*="noindex"]'), page
        check_local_links(article, page)
        for label, prefix in (
            ("Colab" if "[Colab](" in markdown else "Open in Colab", "https://colab.research.google.com/github/"),
            ("GitHub", "https://github.com/"),
        ):
            url = f'{prefix}maks-sh/scikit-uplift/blob/{revision}/notebooks/{source.name}'
            assert article.find("a", string=label, href=url), (page, label, url)
        rendered_descriptions = Counter(image.get("alt", "") for image in article.find_all("img"))
        assert not (figure_descriptions - rendered_descriptions), (page, figure_descriptions - rendered_descriptions)
        for image in article.find_all("img"):
            assert image.get("alt", "").strip(), (page, image.get("src"))
            assert image["alt"] not in ("plot", "image", "graph"), page
            totals["html_images_with_alt"] += 1
        if baseline:
            old = read_html(baseline / "tutorials" / page.name).select_one('[role="main"]')
            saved_image_urls = {i["src"] for i in old.find_all("img") if i["src"].startswith("../_images/")}
            rendered_urls = {i["src"] for i in article.find_all("img")}
            for url in saved_image_urls:
                name = Path(url).name
                expected = "../_images/" + image_aliases.get(name, name)
                assert expected in rendered_urls, (page, url)
                totals["preserved_figure_urls"] += 1
            for section in old.select("div.section[id], section[id]"):
                assert article.find(id=section["id"]), (page, section["id"])
                totals["preserved_section_anchors"] += 1
        totals["notebooks"] += 1
        totals["html_pages"] += 1
        totals["eda" if source.name.startswith("EDA_") else "tutorial"] += 1
    assert set(descriptions_by_page) == {p.stem for p in (docs / "tutorials").glob("*.nblink")}
    registry = json.loads((docs / "locale/zh_CN/tutorials.json").read_text(encoding="utf-8"))
    chinese_sources = {docs.parent / "notebooks" / item["file"] for item in registry.values()}
    assert not linked_sources & chinese_sources
    expected_sources = linked_sources | chinese_sources
    assert sources == expected_sources, sources ^ expected_sources
    print(json.dumps(dict(totals), indent=2))


if __name__ == "__main__":
    check(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]) if len(sys.argv) > 3 else None)
