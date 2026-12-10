"""Check links that Sphinx accepts even when they point to the wrong version or format."""
import json
import os
import re
import sys
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from bs4 import BeautifulSoup


@lru_cache(maxsize=None)
def read_html(path):
    return BeautifulSoup(path.read_bytes(), "html.parser")


def check_local_links(article, page):
    for element in article.select("a[href], img[src]"):
        url = urlsplit(element.get("href", element.get("src")))
        if url.scheme or url.netloc:
            continue
        target = (page.parent / unquote(url.path)).resolve() if url.path else page
        assert target.is_file(), (page, url.geturl())
        if url.fragment and target.suffix == ".html":
            fragment = unquote(url.fragment)
            html = read_html(target)
            assert html.find(id=fragment) or html.find("a", attrs={"name": fragment}), (page, url.geturl())


def check_shap_sidebar(site):
    labels = {
        site / "tutorials/uplift-model-shap-values.html": "SHAP values for uplift models in Python (English)",
        site / "tutorials/uplift-model-shap-values-ru.html": "SHAP values for uplift models in Python (Russian)",
    }
    for page in (site / "tutorials.html", *labels):
        sidebar = read_html(page).select_one(".wy-menu-vertical")
        for target, label in labels.items():
            href = "#" if target == page else Path(os.path.relpath(target, page.parent)).as_posix()
            link = sidebar.find("a", href=href)
            assert link and link.get_text(strip=True) == label, (page, href)


def check_tutorials(site, revision, base_url):
    site = site.resolve()
    check_shap_sidebar(site)
    catalog = read_html(site / "tutorials.html").select_one('[role="main"]')
    for anchor in ("id1", "id2", "id3", "uplift-modeling-metrics"):
        assert catalog.find(id=anchor), f"Missing tutorials.html#{anchor}"

    translations = {
        "RetailHero_EN": "RetailHero", "RetailHero": "RetailHero_EN",
        "pipeline_usage_EN": "pipeline_usage_RU", "pipeline_usage_RU": "pipeline_usage_EN",
        "uplift_shap_EN": "uplift_shap_RU", "uplift_shap_RU": "uplift_shap_EN",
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
        html = read_html(page)
        doc = html.select_one('[role="main"]')
        check_local_links(doc, page)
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

        language = "ru" if source.stem == "RetailHero" or source.stem.endswith("_RU") else "en"
        assert html.html["lang"] == language, page
        alternates = html.head.select('link[rel~="alternate"][hreflang]')
        expected_alternates = []
        if base_url:
            canonical = urljoin(base_url.rstrip("/") + "/", "tutorials/" + filename)
            assert [link["href"] for link in html.head.select('link[rel~="canonical"]')] == [canonical], page
        if source.stem in translations:
            target = source.with_name(translations[source.stem] + ".ipynb")
            assert f"]({github}{target.name})" in markdown, download
            assert doc.find("a", href=pages[target]), page
            if base_url:
                other_language = "en" if language == "ru" else "ru"
                expected_alternates = [(language, canonical), (other_language, urljoin(canonical, pages[target]))]
        assert sorted((a["hreflang"], a["href"]) for a in alternates) == sorted(expected_alternates), page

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
    check_tutorials(Path(sys.argv[1]), sys.argv[2], os.environ.get("READTHEDOCS_CANONICAL_URL"))
