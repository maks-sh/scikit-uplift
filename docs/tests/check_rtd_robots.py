"""Check the static crawl policy against both public RTD projects using GET only."""
import argparse
import json
import re
from http.client import HTTPException
from pathlib import Path
from urllib.request import Request, urlopen


ORIGIN = "https://www.uplift-modeling.com"
ROBOTS = Path(__file__).resolve().parents[1] / "_extra" / "robots.txt"
PROJECTS = {"en": "scikit-uplift", "zh-cn": "scikit-uplift-zh-cn"}


def fetch(url):
    try:
        request = Request(url, headers={"User-Agent": f"scikit-uplift-robots-check/1.0 (+{ORIGIN})"})
        with urlopen(request, timeout=20) as response:
            if response.status != 200 or response.geturl() != url:
                raise ValueError(f"Expected a direct HTTP 200 from {url}")
            return response.read()
    except (OSError, HTTPException) as error:
        raise ValueError(f"{url}: {error}") from error


def active_versions(project):
    base = f"https://app.readthedocs.org/api/v3/projects/{project}/versions/"
    versions = {}
    while True:
        page = json.loads(fetch(f"{base}?active=true&limit=100&offset={len(versions)}"))
        for version in page["results"]:
            slug = version["slug"]
            if (slug in versions or version["active"] is not True
                    or not isinstance(version["hidden"], bool)):
                raise ValueError(f"{project}: inconsistent inventory at {slug}")
            versions[slug] = version
        if not page["next"]:
            if len(versions) != page["count"] or "latest" not in versions:
                raise ValueError(f"{project}: incomplete inventory")
            return versions
        if not page["results"]:
            raise ValueError(f"{project}: empty page before end of inventory")


def check(policy, planned=()):
    """Accept only our single wildcard group, exact version prefixes and root sitemap."""
    blocked = {"/en/docs-navigation-preview/", *planned}
    for language, project in PROJECTS.items():
        for slug, version in active_versions(project).items():
            path = f"/{language}/{slug}/"
            if slug == "dev":
                if not version["hidden"] or version["type"] != "branch" or version["identifier"] != "dev":
                    raise ValueError(f"{project}: dev must be the hidden dev branch")
            elif version["hidden"]:
                blocked.add(path)
            elif path in blocked:
                raise ValueError(f"{path} is active and visible")
    for path in blocked:
        if (not re.fullmatch(r"/(en|zh-cn)/[a-z0-9][a-z0-9._-]*/", path)
                or path.split("/")[2] in {"dev", "latest", "stable"}):
            raise ValueError(f"Unsafe Disallow path: {path!r}")
    rules = [line.strip() for line in policy.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    expected = ["User-agent: *", *(f"Disallow: {path}" for path in sorted(blocked)),
                f"Sitemap: {ORIGIN}/sitemap.xml"]
    if rules != expected:
        raise ValueError("Expected robots.txt directives in this order:\n" + "\n".join(expected))
    return sorted(blocked)


def check_live(policy):
    for path in ("/en/latest/robots.txt", "/robots.txt"):
        if fetch(ORIGIN + path) != policy:
            raise ValueError(f"{path} differs from the candidate robots.txt")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", action="append", default=[], metavar="/LANG/SLUG/",
                        help="Also require this future hidden path, repeat for each planned path.")
    parser.add_argument("--live", action="store_true", help="Require the deployed files to match the candidate.")
    args = parser.parse_args()
    try:
        policy = ROBOTS.read_bytes()
        blocked = check(policy.decode("utf-8"), args.plan)
        if args.live:
            check_live(policy)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print("EN and ZH checked. Blocked paths:", *blocked)


if __name__ == "__main__":
    main()
