"""Check links that Sphinx accepts even when they point to the wrong version or format."""
import json
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup


def article(path):
    return BeautifulSoup(path.read_bytes(), "html.parser").select_one('[role="main"]')


def check_tutorials(site, revision):
    catalog = article(site / "tutorials.html")
    for anchor in ("id1", "id2", "id3", "uplift-modeling-metrics"):
        assert catalog.find(id=anchor), f"Missing tutorials.html#{anchor}"

    translations = {
        "RetailHero_EN": "RetailHero", "RetailHero": "RetailHero_EN",
        "pipeline_usage_EN": "pipeline_usage_RU", "pipeline_usage_RU": "pipeline_usage_EN",
    }
    colab = "https://colab.research.google.com/github/maks-sh/scikit-uplift/blob/"
    github = "https://github.com/maks-sh/scikit-uplift/blob/master/notebooks/"
    published_docs = "https://www.uplift-modeling.com/en/latest/"
    raw_images = "https://raw.githubusercontent.com/maks-sh/scikit-uplift/master/docs/_static/images/"
    links = Path(__file__).resolve().parents[1] / "tutorials"
    pages = {
        (link.parent / json.loads(link.read_text())["path"]).resolve(): link.stem + ".html"
        for link in links.glob("*.nblink")
    }
    for source, filename in pages.items():
        assert catalog.find("a", href="tutorials/" + filename), filename
        page = site / "tutorials" / filename
        doc = article(page)
        download = page.parent / doc.select_one("a[download]")["href"]
        content = download.read_bytes()
        assert content == source.read_bytes(), download
        markdown = "\n".join(
            "".join(cell["source"]) for cell in json.loads(content)["cells"]
            if cell["cell_type"] == "markdown"
        )

        url = f"{colab}{revision}/notebooks/{source.name}"
        assert doc.find("a", string="Open in Colab", href=url), page
        if "colab-badge.svg" in markdown:
            badge = doc.select_one('a > img[src$="/colab-badge.svg"]')
            assert badge and badge.parent["href"] == url, page

        if source.stem in translations:
            target = source.with_name(translations[source.stem] + ".ipynb")
            assert f"]({github}{target.name})" in markdown, download
            assert doc.find("a", href=pages[target]), page

        for url in re.findall(r"\]\((https://[^)]+)\)", markdown):
            if url.startswith(published_docs):
                path, separator, fragment = url.removeprefix(published_docs).partition("#")
                local = path or "index.html"
                if (site / local).is_file():
                    assert doc.find("a", href="../" + local + separator + fragment), (page, url)

        for asset in re.findall(re.escape(raw_images) + r'([^\s")]+)', markdown):
            image = doc.find("img", src=f"../_static/images/{asset}")
            assert image and (page.parent / image["src"]).is_file(), f"{page}: {asset}"


if __name__ == "__main__":
    check_tutorials(Path(sys.argv[1]), sys.argv[2])
