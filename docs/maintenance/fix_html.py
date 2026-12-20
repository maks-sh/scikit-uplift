"""Repair publication metadata and 404 URLs without changing release source files."""

import argparse
import html
import json
import posixpath
import re
import shutil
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


def repair_tree(root, version, origin, script, language="en"):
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
    output_script = root / "_static/js/version-menu.js"
    output_script.parent.mkdir(parents=True, exist_ok=True)
    if script.resolve() != output_script.resolve():
        shutil.copyfile(script, output_script)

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

        is_404 = filename in {"404.html", "404/index.html"}
        if is_404:
            summary["not_found_pages"] += 1
            summary["repaired_404_attributes"] += repair_404(
                page, origin + version_root + filename, version_root
            )

        menu = [script for script in page.find_all("script") if (
            script.has_attr("data-sklift-version-menu") or
            urlsplit(script.get("src", "")).path.endswith("/version-menu.js")
        )]
        for old in menu:
            old.decompose()
        menu_url = version_root + "_static/js/version-menu.js" if is_404 else posixpath.relpath(
            "_static/js/version-menu.js", posixpath.dirname(filename) or "."
        )
        menu_script = page.new_tag("script", src=menu_url)
        menu_script["defer"] = "defer"
        menu_script["data-sklift-version-menu"] = ""
        page.head.append(menu_script)
        api_version = page.head.find("meta", attrs={"name": "readthedocs-addons-api-version"})
        if api_version is None:
            api_version = page.new_tag("meta", attrs={"name": "readthedocs-addons-api-version"})
            page.head.insert(0, api_version)
        api_version["content"] = "1"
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
    parser.add_argument("--script", type=Path, required=True)
    args = parser.parse_args()
    if not args.root.is_dir() or not args.script.is_file():
        parser.error("HTML root and version menu script must exist")
    print(json.dumps(repair_tree(args.root, args.version, args.origin, args.script, args.language)))
