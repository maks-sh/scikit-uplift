"""Check the public dev HTML and the offline copy before separating them."""
import argparse
import json
import os
import re
import subprocess
from base64 import b64encode
from importlib import metadata
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile

from bs4 import BeautifulSoup, SoupStrainer
from packaging.version import Version

import sklift
from check_archived_releases import ORIGIN, PROJECT
from check_guide_anchors import ArchiveGuideAnchors
from check_internal_links import HOSTS
from check_rtd_robots import check_images


def download_sources(language):
    """Resolve each download from its source, independently of the HTML links."""
    docs = PROJECT / "docs"
    sources = {
        "index.html": PROJECT / "CITATION.bib",
        "user_guide/metrics/uplift-calibration.html": docs / "_examples/uplift_calibration.py",
        "user_guide/models/two_models.html": docs / "_static/images/TwoModels_multiple_treatments.png",
    }
    if language == "zh-cn":
        lessons = json.loads((docs / "locale/zh_CN/tutorials.json").read_text(encoding="utf-8"))
        for slug, lesson in lessons.items():
            sources[f"tutorials/{slug}.html"] = PROJECT / "notebooks" / lesson["file"]
    else:
        for link in (docs / "tutorials").glob("*.nblink"):
            target = json.loads(link.read_text(encoding="utf-8"))["path"]
            sources[f"tutorials/{link.stem}.html"] = link.parent / target
    return sources


def check_page(name, text, language, revision, version, archive, source=None, offline=None):
    if archive:
        anchors = ArchiveGuideAnchors()
        anchors.feed(text)
        anchors.close()
    # Avoid building a DOM for the large notebook outputs in singlehtml.
    tags = SoupStrainer(["head", "meta", "link", "aside", "a"])
    page = BeautifulSoup(text, "html.parser", parse_only=tags)
    robots = page.select('meta[name="robots" i]')
    if (len(robots) != 1 or not robots[0].find_parent("head")
            or robots[0].get("content", "").lower().replace(" ", "") != "noindex,follow,noimageindex"):
        raise ValueError(f"{name}: expected one robots noindex,follow,noimageindex in head")
    if page.select_one('link[rel~="canonical" i], link[hreflang]'):
        raise ValueError(f"{name}: unexpected canonical or hreflang")
    if "G-FGKE2YFGYT" in text:
        raise ValueError(f"{name}: release analytics enabled")

    if not archive:
        downloads = page.select("a[download]")
        expected_count = 0 if source is None else 1
        if page.select_one('a[href*="_downloads/"]') or len(downloads) != expected_count:
            raise ValueError(f"{name}: unexpected dev download links")
        if source is not None:
            expected = "data:application/octet-stream;base64," + b64encode(source.read_bytes()).decode("ascii")
            if downloads[0]["download"] != source.name or downloads[0].get("href") != expected:
                raise ValueError(f"{name}: incorrect embedded download for {source.name}")
            if source.suffix == ".ipynb":
                directory = downloads[0].get("data-sphinx-dir", "")
                if not re.fullmatch(r"[a-f0-9]{32}", directory):
                    raise ValueError(f"{name}: missing Sphinx download directory ID")
                if offline is not None and not (offline / "_downloads" / directory / source.name).is_file():
                    raise ValueError(f"{name}: Sphinx download path differs from the offline copy")

    notices = page.select("aside.dev-notice")
    if (len(notices) != 1 or notices[0].get("data-revision") != revision
            or notices[0].get("data-version") != version):
        raise ValueError(f"{name}: expected one dev notice for {revision} ({version})")
    other = "en" if language == "zh-cn" else "zh-cn"
    links = {a["href"] for a in notices[0].select("a[href]")}
    switch = f"/{other}/dev/"
    for link in page.select("a.lang-link"):
        if link.get("hreflang", "").lower() == other and link["href"] != switch:
            raise ValueError(f"{name}: language switch must open {switch}")
    destinations = {ORIGIN + switch} if archive else {switch, ORIGIN + switch}
    if f"{ORIGIN}/{language}/latest/" not in links or links.isdisjoint(destinations):
        raise ValueError(f"{name}: missing release or language link in dev notice")
    if language == "zh-cn":
        for a in page.select('a[href*="/api/"]'):
            url = urlsplit(a["href"])
            if url.hostname and url.hostname not in HOSTS:
                continue
            if re.search(r"/(?:en|zh-cn)/(latest|stable|v[0-9.]+)/api/", url.path):
                raise ValueError(f"{name}: release API link {a['href']}")


def documents(root, archive):
    """Read CI's Sphinx output or RTD's single, optionally prefixed HTML ZIP."""
    def is_html(name):
        if name.name in {"pages.xml", "sitemap.xml", "robots.txt", "llms.txt"}:
            raise ValueError(f"Unexpected dev file: {name}")
        if not archive and ("_downloads" in name.parts or name.suffix.lower() in {
            ".ipynb", ".py", ".bib", ".zip", ".pdf", ".epub"
        }):
            raise ValueError(f"Unexpected standalone dev download: {name}")
        return name.suffix.lower() == ".html"

    zips = list(root.glob("*.zip")) if archive else []
    if zips:
        if len(zips) != 1:
            raise ValueError(f"{root}: expected a single HTML ZIP")
        with ZipFile(zips[0]) as bundle:
            for entry in bundle.infolist():
                name = Path(entry.filename)
                if is_html(name):
                    yield name, bundle.read(entry).decode("utf-8")
    else:
        for path in root.rglob("*"):
            if path.is_file() and is_html(path.relative_to(root)):
                yield path.relative_to(root), path.read_text(encoding="utf-8")


def check_output(root, language, revision, version, archive=False, sources=None, offline=None):
    required = {"index.html"} if archive else {"index.html", "404.html", "search.html"}
    if not archive:
        check_images(root, language)
    sources = sources or {}
    required.update(sources)
    count = 0
    for name, text in documents(root, archive):
        check_page(name, text, language, revision, version, archive, sources.get(name.as_posix()), offline)
        required.discard(name.name if archive else name.as_posix())
        count += 1
    if required:
        raise ValueError(f"{root}: missing {sorted(required)}")
    return count


def check_version(version, revision, description):
    # A branch may be exactly on a tag. Otherwise verify setuptools-scm's distance
    # and hash, so a cached wheel or a checkout with missing history cannot pass.
    tag, distance, _ = description.rsplit("-", 2)
    parsed = Version(version)
    if int(distance) == 0:
        matches = version == tag.removeprefix("v")
    else:
        node = (parsed.local or "").split(".")[0]
        matches = (parsed.dev == int(distance) and re.fullmatch(r"g[0-9a-f]{7,40}", node)
                   and revision.startswith(node[1:]))
    if not matches or version == "0+unknown":
        raise ValueError(f"Package version {version} does not match {description}")


def check_build(html, htmlzip):
    language = os.environ["READTHEDOCS_LANGUAGE"]
    if os.environ["READTHEDOCS_VERSION"] != "dev" or language not in {"en", "zh-cn"}:
        raise ValueError("Expected an English or Simplified Chinese dev build")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if revision != os.environ["READTHEDOCS_GIT_COMMIT_HASH"]:
        raise ValueError(f"Build revision does not match HEAD {revision}")
    version = metadata.version("scikit-uplift")
    description = subprocess.check_output(
        ["git", "describe", "--tags", "--match", "v[0-9]*", "--long", "HEAD"], text=True
    ).strip()
    check_version(version, revision, description)
    if version != sklift.__version__:
        raise ValueError(f"Invalid scikit-uplift version {version} (imported {sklift.__version__})")
    # CI keeps the unpacked Sphinx files. RTD can supply a ZIP instead.
    unpacked = None if any(htmlzip.glob("*.zip")) else htmlzip
    pages = check_output(html, language, revision, version, sources=download_sources(language), offline=unpacked)
    archive_pages = check_output(htmlzip, language, revision, version, archive=True)
    print(f"{language}/dev {revision} ({version}): checked {pages} HTML and {archive_pages} archive pages")


def check_deployed_images(html, language, ref):
    # CI has the release branch. RTD only checks out dev. Before the first
    # tagged policy, dev must stay inactive and only the candidate can be checked.
    path = "docs/_extra/robots.txt"
    if subprocess.check_output(["git", "ls-tree", "--name-only", ref, path]):
        policy = subprocess.check_output(["git", "show", f"{ref}:{path}"], text=True)
        rules = re.findall(r"^Disallow: (/(?:en|zh-cn)/dev/\S+)$", policy, re.MULTILINE)
        check_images(html, language, rules)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("htmlzip", type=Path)
    parser.add_argument("published", nargs="?", help="Also check image coverage in this release ref.")
    args = parser.parse_args()
    check_build(args.html, args.htmlzip)
    if args.published:
        check_deployed_images(args.html, os.environ["READTHEDOCS_LANGUAGE"], args.published)
