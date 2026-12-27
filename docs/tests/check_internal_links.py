"""Check the rendered site without making HTTP requests or following redirects."""
import argparse
import json
import re
import subprocess
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from check_archived_releases import ORIGIN, archive_targets
from check_release_canonicals import is_backport_tag, latest_page_moves, release_tags


HOSTS = {"www.uplift-modeling.com", "uplift-modeling.com", "scikit-uplift.readthedocs.io",
         "docs.example.org"}


class Page(HTMLParser):
    """Collect links and anchors in one pass, including the theme and sidebar."""

    def __init__(self, path):
        super().__init__()
        self.anchors = set()
        self.links = set()
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if not value:
                continue
            if name == "id" or (tag == "a" and name == "name"):
                self.anchors.add(value)
            if name in {"href", "src", "action", "poster"}:
                self.links.add(value)
            if name == "srcset":
                # Commas inside a data URL are part of the URL.
                for url in re.findall(r"(?:^|,)\s*(data:[^\s]+|[^\s,]+)", value):
                    self.links.add(url)


@lru_cache(maxsize=None)
def source_pages(ref):
    """Map tracked Sphinx sources to public paths without checking out old code."""
    files = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", f"{ref}:docs"], text=True
    ).splitlines()
    pages = set()
    catalog = "locale/zh_CN/LC_MESSAGES/"
    for name in files:
        path = Path(name)
        if path.suffix in {".rst", ".md", ".nblink"} and path.parts[0] not in {
            "Readme.rst", "AGENTS.md", "maintenance", "_build", "locale"
        }:
            pages.add(("en", path.with_suffix(".html").as_posix()))
        if name.startswith(catalog) and name.endswith(".po") and path.name != "sphinx.po":
            pages.add(("zh-cn", name.removeprefix(catalog).removesuffix(".po") + ".html"))
    registry = "locale/zh_CN/tutorials.json"
    if registry in files:
        lessons = json.loads(subprocess.check_output(["git", "show", f"{ref}:docs/{registry}"]))
        pages.add(("zh-cn", "tutorials.html"))
        pages.update(("zh-cn", f"tutorials/{slug}.html") for slug in lessons)
    return pages


def check_target(source, href, sites, pages, tags, archived, deferred, *, dev=False):
    lang, filename = source
    href = href.strip()
    url = urlsplit(urljoin(f"https://docs.example.org/{lang}/test-version/{filename}", href))
    if url.scheme not in {"http", "https"} or url.hostname not in HOSTS:
        return
    if filename == "404.html" and not (href.startswith(("/", "#")) or urlsplit(href).scheme):
        return "relative link breaks on a nested 404"
    path = unquote(url.path) if url.path else "/"
    if path == "/":
        path = "/en/latest/index.html"
    match = re.fullmatch(r"/(en|zh-cn)/([^/]+)(?:/(.*))?", path)
    if not match or ".." in path.split("/") or "//" in path:
        return "invalid documentation path"
    language, version, name = match.groups()
    if version == "test-version" and url.hostname != "docs.example.org":
        return "test version on public host"
    name = name or ""
    if ".doctrees" in name.split("/"):
        return "link to private Sphinx cache"
    if not name or name.endswith("/"):
        name += "index.html"
    fragment = unquote(url.fragment)
    key = (language, name)
    if version in tags:
        target = f"/{language}/{version}/{name}"
        if fragment:
            if f"{target}#{fragment}" not in archived:
                return "unverified archive anchor (see docs/AGENTS.md)"
        elif target not in archived and key not in source_pages("refs/tags/" + version):
            return "page missing from release tag"
        return
    if version not in {"test-version", "latest", "stable"} and not (dev and version == "dev"):
        return "unknown documentation version"
    if version in {"latest", "stable"} and deferred is not None:
        # A backport cannot tell us which anchors exist on the deployed site.
        destination = urljoin(f"{ORIGIN}/{lang}/test-version/{filename}", href)
        deferred.add((f"{lang}/{filename}", destination))
        return
    if name.endswith(".html"):
        if key not in pages:
            return "missing HTML page"
        if fragment and fragment not in pages[key].anchors:
            return "missing anchor"
    elif not (sites[language] / name).is_file():
        return "missing resource"


def check_site(sites, tags, archived, published, *, backport=False, dev=False):
    deferred = set() if backport else None
    pages = {(lang, path.relative_to(root).as_posix()): Page(path)
             for lang, root in sites.items() for path in root.rglob("*.html")
             if ".doctrees" not in path.relative_to(root).parts}
    moves = latest_page_moves()
    errors = [f"{lang}/{name}: published page removed"
              for lang, name in sorted(published - pages.keys())
              if (lang, moves.get((lang, name))) not in pages]
    for lang in sites:
        if (lang, "index.html") not in pages:
            errors.append(f"{lang}: missing site index")
    for source, page in sorted(pages.items()):
        for href in sorted(page.links):
            try:
                problem = check_target(source, href, sites, pages, tags, archived, deferred, dev=dev)
            except ValueError:
                problem = "malformed URL"
            if problem:
                errors.append(f"{'/'.join(source)}: {href} ({problem})")
    if deferred:
        print(f"::warning::Verify {len(deferred)} links and anchors manually on the deployed site for this backport.")
        for source_page, target in sorted(deferred):
            print(f"  {source_page} -> {target}")
    if not errors:
        print(f"Scanned {len(pages)} pages and {sum(len(p.links) for p in pages.values())} links")
    return errors


def published_pages(ref):
    # A backport should preserve its own starting pages, not later additions.
    base = subprocess.check_output(["git", "merge-base", "HEAD", ref], text=True).strip()
    return source_pages(base)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("english", type=Path)
    parser.add_argument("chinese", type=Path)
    parser.add_argument("--dev", action="store_true", help="Resolve /LANG/dev/ against these preview builds.")
    parser.add_argument("--published", default="refs/remotes/origin/docs-release")
    args = parser.parse_args()
    problems = check_site({"en": args.english, "zh-cn": args.chinese}, set(release_tags()),
                          archive_targets(), published_pages(args.published),
                          backport=is_backport_tag(args.published), dev=args.dev)
    if problems:
        raise SystemExit("\n".join(problems))
