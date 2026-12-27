"""Check both dev documentation formats before Read the Docs uploads them."""
import os
import re
import subprocess
import sys
from importlib import metadata
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile

from bs4 import BeautifulSoup, SoupStrainer
from packaging.version import Version

import sklift
from check_archived_releases import ORIGIN
from check_internal_links import HOSTS


def check_page(name, text, language, revision, version, archive):
    # Avoid building a DOM for the large notebook outputs in singlehtml.
    tags = SoupStrainer(["head", "meta", "link", "aside", "a"])
    page = BeautifulSoup(text, "html.parser", parse_only=tags)
    robots = page.select('meta[name="robots" i]')
    if (len(robots) != 1 or not robots[0].find_parent("head")
            or robots[0].get("content", "").lower().replace(" ", "") != "noindex,follow"):
        raise ValueError(f"{name}: expected one robots noindex,follow in head")
    if page.select_one('link[rel~="canonical" i], link[hreflang]'):
        raise ValueError(f"{name}: unexpected canonical or hreflang")
    if "G-FGKE2YFGYT" in text:
        raise ValueError(f"{name}: release analytics enabled")

    notices = page.select("aside.dev-notice")
    if (len(notices) != 1 or notices[0].get("data-revision") != revision
            or notices[0].get("data-version") != version):
        raise ValueError(f"{name}: expected one dev notice for {revision} ({version})")
    other = "en" if language == "zh-cn" else "zh-cn"
    links = {a["href"] for a in notices[0].select("a[href]")}
    switch = f"/{other}/dev/"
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
        if name.name in {"pages.xml", "sitemap.xml", "robots.txt"}:
            raise ValueError(f"Unexpected dev file: {name}")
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
            if is_html(path):
                yield path.relative_to(root), path.read_text(encoding="utf-8")


def check_output(root, language, revision, version, archive=False):
    required = {"index.html"} if archive else {"index.html", "404.html", "search.html"}
    count = 0
    for name, text in documents(root, archive):
        check_page(name, text, language, revision, version, archive)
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
    pages = check_output(html, language, revision, version)
    offline = check_output(htmlzip, language, revision, version, archive=True)
    print(f"{language}/dev {revision} ({version}): checked {pages} HTML and {offline} archive pages")


if __name__ == "__main__":
    check_build(*map(Path, sys.argv[1:]))
