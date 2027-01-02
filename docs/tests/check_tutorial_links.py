"""Check links that Sphinx accepts even when they point to the wrong version or format."""
import json
import os
import re
import sys
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from bs4 import BeautifulSoup


HILLSTROM_NOTEBOOKS = {
    "tutorials/hillstrom-campaign": "hillstrom_campaign",
    "tutorials/multi-treatment-uplift": "multi_treatment_hillstrom",
    "tutorials/r-learner-weights": "r_learner_hillstrom",
}


@lru_cache(maxsize=None)
def read_html(path):
    return BeautifulSoup(path.read_bytes(), "html.parser")


@lru_cache(maxsize=None)
def html_anchors(path):
    html = read_html(path)
    return {node["id"] for node in html.select("[id]")} | {a["name"] for a in html.select("a[name]")}


def check_local_links(article, page, *, selector="a[href], img[src]", root=None):
    for element in article.select(selector):
        url = urlsplit(element.get("href", element.get("src")))
        if url.scheme or url.netloc:
            continue
        target = (page.parent / unquote(url.path)).resolve() if url.path else page
        assert (root is None or target.is_relative_to(root)) and target.is_file(), (page, url.geturl())
        if url.fragment and target.suffix == ".html":
            fragment = unquote(url.fragment)
            assert fragment in html_anchors(target), (page, url.geturl())


def check_hillstrom_links(page, lesson, *, chinese=False, archive=False):
    """Check the language switch and return any extra download required by the build."""
    html = read_html(page)
    # In singlehtml the prolog follows the document anchor, before the section heading.
    selector = f'[id="document-{lesson}"] + p' if archive else '[role="main"]'
    intro = html.select_one(selector)
    assert intro, page
    stem = HILLSTROM_NOTEBOOKS[lesson]
    en, zh = f"{stem}.ipynb", f"{stem}_ZH.ipynb"
    own, other = (zh, en) if chinese else (en, zh)
    revision = os.environ.get("READTHEDOCS_GIT_COMMIT_HASH")
    if not revision:
        assert intro.select_one(f'a[download][href$="/{other}"]'), page
        return {other}

    root = f"https://github.com/maks-sh/scikit-uplift/blob/{revision}/notebooks/"
    assert intro.find("a", string="GitHub", href=root + own), page
    assert intro.find("a", string="English" if chinese else "简体中文", href=root + other), page
    if not chinese and not archive:
        colab = root.replace("github.com/", "colab.research.google.com/github/")
        assert intro.find("a", string="Open in Colab", href=colab + own), page
    return set()


def check_downloads(site, page, links, expected):
    files = [(page.parent / unquote(a["href"])).resolve() for a in links]
    assert sorted(f.name for f in files) == sorted(expected), page
    notebooks = Path(__file__).resolve().parents[2] / "notebooks"
    for file in files:
        assert file.is_relative_to(site.resolve() / "_downloads"), file
        assert file.read_bytes() == (notebooks / file.name).read_bytes(), file
    return {file.name: file for file in files}


def check_shap_sidebar(site):
    labels = {
        site / "tutorials/uplift-model-shap-values.html": "SHAP values for uplift models in Python (English)",
        site / "tutorials/uplift-model-shap-values-ru.html": "SHAP values for uplift models in Python (Russian)",
    }
    for page in (site / "tutorials.html", *labels):
        catalog = page == site / "tutorials.html"
        sidebar = read_html(page).select_one(".example-index" if catalog else ".bd-docs-nav")
        for target, label in labels.items():
            href = "#" if target == page else Path(os.path.relpath(target, page.parent)).as_posix()
            link = sidebar.find("a", href=href)
            assert link, (page, href)
            if catalog and target.stem.endswith("-ru"):
                assert link.get("lang") == "ru" and link["aria-label"] == label
            else:
                assert link.get_text(strip=True) == (label.removesuffix(" (English)") if catalog else label), (page, href)


def check_dataset_examples(site):
    """Each loader has its own description and a round trip to its worked example."""
    index = read_html(site / "api/datasets/index.html")
    groups = {
        heading.text: {node.text for node in heading.find_next_sibling("ul").select("code")}
        for heading in index.select(".module-groups h2")
    }
    assert groups["Local cache"] == {"get_data_dir", "clear_data_dir"}
    assert groups["Synthetic data"] == {"make_uplift_classification"}
    assert groups["Experiments and competition data"] == {
        path.stem for path in (site / "api/datasets").glob("fetch_*.html")
    }
    titles = set()
    descriptions = set()
    for page in (site / "api/datasets").glob("fetch_*.html"):
        html = read_html(page)
        title = html.title.get_text(strip=True)
        assert title not in titles, (page, title)
        titles.add(title)
        assert title.endswith(f" — {page.stem} — scikit-uplift"), (page, title)
        description, = html.select('meta[name="description"]')
        text = description["content"].strip()
        assert text and text not in descriptions, page
        descriptions.add(text)

        example, = html.select('[role="main"] a[href^="../../tutorials/"]')
        tutorial = (page.parent / urlsplit(example["href"]).path).resolve()
        links = read_html(tutorial).select('[role="main"] a[href]')
        assert any(urlsplit(a["href"]).path == f"../api/datasets/{page.name}" for a in links), tutorial
    assert descriptions, "No dataset loaders found"


def check_tutorials(site, revision, base_url):
    site = site.resolve()
    check_shap_sidebar(site)
    check_dataset_examples(site)
    published_fragments = {
        "tutorials.html": ("id1", "id2", "id3", "uplift-modeling-metrics"),
        "tutorials/criteo-uplift-data-analysis.html": (
            "Explore-the-Criteo-advertising-data",
            "Criteo-Uplift-Prediction-Dataset-in-Python",
            "Load-the-data",
            "What-changes-when-customers-are-grouped-by-ad-exposure?",
            "Train-a-first-uplift-model",
        ),
        "tutorials/criteo-uvet-data-analysis.html": (
            "EDA-of-the-Criteo-UVET-bidding-experiment",
            "Count-won-impressions-and-compare-arm-totals",
            "Select-fixed-multipliers-on-validation",
            "Evaluate-both-fixed-choices-on-the-held-out-part",
            "Reading-the-result",
        ),
        "tutorials/gym-incentives-data-analysis.html": (
            "EDA-of-the-gym-attendance-experiments",
            "Identify-the-participants-and-arms",
            "A-baseline-adjusted-for-earlier-attendance",
            "Reading-the-result",
        ),
        "tutorials/lazada-vouchers-data-analysis.html": (
            "EDA-of-the-Lazada-voucher-experiment",
            "Voucher-exposure-and-response",
            "Evaluate-a-two-model-ranking",
            "Reading-the-result",
        ),
        "tutorials/orange-churn-data-analysis.html": (
            "EDA-of-the-Orange-Belgium-retention-campaign",
            "Measure-retention-in-the-randomized-groups",
            "Compare-call-priorities-on-held-out-customers",
            "Reading-the-result",
        ),
    }
    for filename, anchors in published_fragments.items():
        article = read_html(site / filename).select_one('[role="main"]')
        for anchor in anchors:
            assert len(article.find_all(id=anchor)) == 1, f"Expected one target for {filename}#{anchor}"
    catalog = read_html(site / "tutorials.html").select_one('[role="main"]')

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
        for raw in re.findall(r"\[Colab\]\(([^)]*)\)", markdown):
            assert raw.startswith(colab) and raw.endswith(f"/notebooks/{source.name}"), download
            assert doc.find("a", string="Colab", href=url), page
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
                target = site / local
                if target.is_file():
                    href = "" if target == page else Path(os.path.relpath(target, page.parent)).as_posix()
                    assert doc.find("a", href=href + separator + fragment), (page, url)

        for asset in re.findall(re.escape(raw_images) + r'([^\s")]+)', markdown):
            image = doc.find("img", src=f"../_static/images/{asset}")
            assert image and (page.parent / image["src"]).is_file(), f"{page}: {asset}"


def check_archive(site):
    page = site.resolve() / "index.html"
    html = read_html(page)
    check_local_links(html, page, selector="a[href], img[src], link[href], script[src]", root=page.parent)
    assert not html.select('img[src^="https://raw.githubusercontent.com/maks-sh/scikit-uplift/"]')

    published = "https://www.uplift-modeling.com/en/latest/"
    for link in html.select(f'a[href^="{published}"]'):
        # A printed website address should still open the online documentation.
        target = urlsplit(link["href"].removeprefix(published)).path.removesuffix(".html") or "index"
        if "document-" + target in html_anchors(page):
            assert link.get_text(strip=True) == link["href"], link["href"]

    # In the combined archive both RetailHero links must reach the feature
    # timing warning in the X5 analysis.
    x5 = html.find(id="document-tutorials/x5-retailhero-data-analysis").find_next("section")
    labels = {"X5 feature timing", "Даты в данных X5"}
    links = {label: a["href"] for a in html.select("a[href]")
             if (label := " ".join(a.get_text().split())) in labels}
    assert links.keys() == labels
    for href in links.values():
        url = urlsplit(href)
        target = html.find(id=unquote(url.fragment))
        assert not url.netloc and target and x5 in target.parents, href

    notebooks = Path(__file__).resolve().parents[2] / "notebooks"
    downloads = html.select('a[download][href$=".ipynb"]')
    sources = (notebooks.parent / "docs/tutorials").glob("*.nblink")
    expected = {Path(json.loads(source.read_text())["path"]).name for source in sources}
    for lesson in HILLSTROM_NOTEBOOKS:
        expected.update(check_hillstrom_links(page, lesson, archive=True))
    check_downloads(site, page, downloads, expected)


if __name__ == "__main__":
    if sys.argv[1] == "--archive":
        check_archive(Path(sys.argv[2]))
    else:
        check_tutorials(Path(sys.argv[1]), sys.argv[2], os.environ.get("READTHEDOCS_CANONICAL_URL"))
