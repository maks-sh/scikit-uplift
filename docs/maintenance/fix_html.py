"""Repair publication metadata and 404 URLs without changing release source files."""

import argparse
import html
import json
import re
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit

from bs4 import BeautifulSoup


SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}\Z")
PROJECT_HOSTS = {"www.uplift-modeling.com", "scikit-uplift.readthedocs.io"}


def add_missing_404(root, version_root, version):
    """Early releases have no error page and otherwise fall back to latest's menu."""
    if (root / "404.html").exists() or (root / "404/index.html").exists() or not (root / "index.html").is_file():
        return False
    destinations = (("index.html", "Version homepage"), ("install.html", "Installation"),
                    ("quick_start.html", "Quick Start"), ("api/index.html", "API reference"),
                    ("tutorials.html", "Tutorials"))
    links = "".join(f'<li><a href="{version_root}{path}">{label}</a></li>'
                    for path, label in destinations if (root / path).is_file())
    search = (f'<form action="{version_root}search.html"><label>Search this version '
              '<input name="q" type="search"></label><button>Search</button></form>') if (
        root / "search.html"
    ).is_file() else ""
    (root / "404.html").write_text(
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>404 Page Not Found — scikit-uplift</title></head><body><main>'
        '<h1>404 Page Not Found</h1><p>This page is not available in documentation version '
        f'{html.escape(version)}.</p><nav aria-label="This documentation version"><ul>{links}</ul></nav>'
        f'{search}</main></body></html>', encoding="utf-8"
    )
    return True


def canonical_version(filename, version):
    """Keep the policy accepted in PR305, including versioned API references."""
    if filename in {"404.html", "404/index.html", "search.html", "opensearch.html"}:
        return version
    shared = filename in {"index.html", "quick_start.html", "tutorials.html"} or filename.startswith(
        ("user_guide/", "tutorials/")
    )
    if version == "stable" or (re.fullmatch(r"v\d+\.\d+\.\d+", version) and shared):
        return "latest"
    return version


def repair_alternates(page, page_url, origin, version):
    """Keep translated tutorial metadata on the same version as its canonical."""
    hosts = PROJECT_HOSTS | {urlsplit(origin).hostname}
    for link in page.head.select('link[rel~="alternate"][hreflang][href]'):
        target = urlsplit(urljoin(page_url, link["href"]))
        if target.hostname not in hosts:
            continue
        match = re.fullmatch(r"/([a-z][a-z0-9-]*)/([^/]+)/(.*)", target.path)
        if not match:
            continue
        language, original_version, filename = match.groups()
        if original_version not in {version, "latest", "stable"}:
            continue
        metadata_version = canonical_version(filename, version)
        link["href"] = f"{origin}/{language}/{metadata_version}/{filename}" + (
            "?" + target.query if target.query else ""
        ) + ("#" + target.fragment if target.fragment else "")


def absolute_404_url(value, page_url, version_root):
    if not value or value.startswith("#"):
        return value
    url = urlsplit(value)
    # Historical 404 body text hard-coded the latest homepage.
    if url.hostname in PROJECT_HOSTS and url.path in {
        "/en/latest/", "/en/latest/index.html"
    }:
        return version_root + "index.html"
    if url.scheme or url.netloc or value.startswith("/"):
        return value
    resolved = urlsplit(urljoin(page_url, value))
    return resolved.path + ("?" + resolved.query if resolved.query else "") + (
        "#" + resolved.fragment if resolved.fragment else ""
    )


def repair_404(page, page_url, version_root):
    count = 0
    for element in page.find_all(True):
        for attribute in ("href", "src", "action", "poster"):
            if attribute in element.attrs:
                old = element[attribute]
                new = absolute_404_url(old, page_url, version_root)
                if old != new:
                    element[attribute] = new
                    count += 1
        if "data-url_root" in element.attrs:
            element["data-url_root"] = version_root
        if "srcset" in element.attrs and "data:" not in element["srcset"]:
            candidates = []
            for candidate in element["srcset"].split(","):
                fields = candidate.strip().split()
                if fields:
                    fields[0] = absolute_404_url(fields[0], page_url, version_root)
                    candidates.append(" ".join(fields))
            element["srcset"] = ", ".join(candidates)
        if element.name == "script" and not element.get("src") and element.string:
            element.string.replace_with(re.sub(
                r"(\bURL_ROOT\s*:\s*)(['\"])[^'\"]*\2",
                lambda match: match[1] + match[2] + version_root + match[2],
                str(element.string),
            ))
    robots = page.head.find("meta", attrs={"name": re.compile(r"^robots$", re.I)})
    if robots is None:
        robots = page.new_tag("meta", attrs={"name": "robots"})
        page.head.append(robots)
    robots["content"] = "noindex,follow"
    return count


def repair_tree(root, version, origin, language="en"):
    if not SLUG.fullmatch(version) or version in {".", ".."}:
        raise ValueError("Invalid documentation version")
    if not re.fullmatch(r"[a-z][a-z0-9-]*", language):
        raise ValueError("Invalid documentation language")
    parsed = urlsplit(origin)
    if parsed.scheme != "https" or not parsed.netloc or parsed.path not in {"", "/"} or (
        parsed.username or parsed.password or parsed.query or parsed.fragment
    ):
        raise ValueError("Origin must be an HTTPS origin without a path")
    origin = origin.rstrip("/")
    version_root = f"/{language}/{version}/"
    summary = {"version": version, "pages": 0, "not_found_pages": 0, "repaired_404_attributes": 0,
               "added_404": add_missing_404(root, version_root, version)}
    for path in sorted(root.rglob("*.html")):
        filename = path.relative_to(root).as_posix()
        if filename.startswith("_static/"):
            continue
        page = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
        if page.head is None:
            continue
        canonical = page.head.find_all("link", rel=lambda rel: rel and "canonical" in rel.lower().split())
        link = canonical[0] if canonical else page.new_tag("link", rel="canonical")
        for duplicate in canonical[1:]:
            duplicate.decompose()
        target_version = canonical_version(filename, version)
        link["href"] = f"{origin}/{language}/{target_version}/{quote(filename, safe='/-._~')}"
        if not canonical:
            page.head.append(link)
        repair_alternates(page, origin + version_root + filename, origin, version)

        is_404 = filename in {"404.html", "404/index.html"}
        if is_404:
            summary["not_found_pages"] += 1
            summary["repaired_404_attributes"] += repair_404(
                page, origin + version_root + filename, version_root
            )

        # html.parser adds a newline after a doctype. Do not accumulate it on rebuilds.
        rendered = re.sub(r"(<!DOCTYPE[^>]*>)\s*", r"\1\n", str(page), count=1, flags=re.I)
        path.write_text(rendered, encoding="utf-8")
        summary["pages"] += 1
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--origin", default="https://www.uplift-modeling.com")
    parser.add_argument("--language", default="en")
    args = parser.parse_args()
    if not args.root.is_dir():
        parser.error("HTML root must exist")
    print(json.dumps(repair_tree(args.root, args.version, args.origin, args.language)))
