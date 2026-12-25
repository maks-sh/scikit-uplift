"""Build every reviewed archive without changing a release tag or publishing it.

Run from the repository root after installing maintenance/requirements.txt and
Pandoc: python docs/tests/check_archived_releases.py OUTPUT_DIRECTORY
"""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import unquote, urljoin, urlsplit
import zipfile

from bs4 import BeautifulSoup


PROJECT = Path(__file__).resolve().parents[2]
ORIGIN = "https://www.uplift-modeling.com"


def load(name):
    spec = importlib.util.spec_from_file_location(name, PROJECT / "docs/maintenance" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_html(root, version, release, processor):
    assert not list(root.rglob(".doctrees")), "Sphinx caches must stay outside published HTML"
    pages = {path.relative_to(root).as_posix(): BeautifulSoup(path.read_bytes(), "html.parser")
             for path in root.rglob("*.html") if "_static" not in path.relative_to(root).parts}
    assets = {path.relative_to(root): sha256(path) for path in root.rglob("*")
              if path.is_file() and path.suffix != ".html"}
    processor.repair_tree(root, version, ORIGIN)
    counts = {"pages": 0, "hreflang": 0, "preserved_pages": 0, "notebooks": 0}
    for filename, before in pages.items():
        after = BeautifulSoup((root / filename).read_bytes(), "html.parser")
        if not after.head:
            continue
        title = after.title.get_text() if after.title else ""
        assert "0+unknown" not in title and ".dev" not in title, (filename, title)
        if "documentation" in title and filename not in {"404.html", "404/index.html"}:
            assert release in title, (filename, title, release)
        error = filename in {"404.html", "404/index.html", "search.html", "opensearch.html"}
        shared = filename in {"index.html", "quick_start.html", "tutorials.html"} or filename.startswith(
            ("user_guide/", "tutorials/"))
        canonical_version = "latest" if not error and (version == "stable" or shared) else version
        expected = f"{ORIGIN}/en/{canonical_version}/{filename}"
        assert [link["href"] for link in after.head.select('link[rel~="canonical"]')] == [expected], filename
        for alternate in after.head.select('link[rel~="alternate"][hreflang]'):
            url = urlsplit(urljoin(f"{ORIGIN}/en/{version}/{filename}", alternate["href"]))
            if url.hostname == urlsplit(ORIGIN).hostname:
                assert url.path.split("/")[2] == canonical_version, (filename, alternate)
            counts["hreflang"] += 1
        if filename not in {"404.html", "404/index.html"}:
            assert str(before.select_one('[role="main"]') or before.main) == str(
                after.select_one('[role="main"]') or after.main), filename
            assert [node.get("href") for node in before.body.select("[href]")] == [
                node.get("href") for node in after.body.select("[href]")], filename
            counts["preserved_pages"] += 1
        counts["pages"] += 1
    for filename, digest in assets.items():
        assert sha256(root / filename) == digest, filename
        counts["notebooks"] += filename.suffix == ".ipynb"
    for filename in ("404.html", "404/index.html"):
        if not (root / filename).is_file():
            continue
        error_page = BeautifulSoup((root / filename).read_bytes(), "html.parser")
        assert any("noindex" in node.get("content", "") for node in error_page.select('meta[name="robots"]'))
        for base in (f"{ORIGIN}/en/{version}/api/metrics/missing.html",
                     f"{ORIGIN}/en/{version}/tutorials/deep/missing.html"):
            for node in error_page.select("a[href], link[href], img[src], script[src], form[action]"):
                attribute = next(key for key in ("href", "src", "action") if node.has_attr(key))
                value = node[attribute]
                if value.startswith("#"):
                    continue
                target = urlsplit(urljoin(base, value))
                prefix = f"/en/{version}/"
                if target.hostname in {urlsplit(ORIGIN).hostname, "scikit-uplift.readthedocs.io"}:
                    parts = target.path.split("/")
                    if len(parts) > 3 and parts[1] in {"en", "zh-cn"}:
                        assert parts[2] == version, (filename, "404 URL changed version", value)
                if target.hostname == urlsplit(ORIGIN).hostname and target.path.startswith(prefix):
                    local = root / unquote(target.path.removeprefix(prefix))
                    if target.path.endswith("/"):
                        local /= "index.html"
                    assert local.is_file(), (filename, value)
    first = {path.relative_to(root): sha256(path) for path in root.rglob("*.html")}
    processor.repair_tree(root, version, ORIGIN)
    assert first == {path.relative_to(root): sha256(path) for path in root.rglob("*.html")}
    subprocess.run(
        [sys.executable, str(PROJECT / "docs/maintenance/package_html.py")],
        env=dict(os.environ, READTHEDOCS_OUTPUT=str(root.parent)),
        check=True,
    )
    archive = root.parent / "htmlzip" / "scikit-uplift.zip"
    with zipfile.ZipFile(archive) as saved:
        assert not any(".doctrees" in Path(name).parts for name in saved.namelist())
        for filename in first:
            assert saved.read(filename.as_posix()) == (root / filename).read_bytes(), filename
    return counts


def archive_targets(inventory=Path(__file__).with_name("archive_targets.txt")):
    """Expand common generated files only for the releases built by this workflow."""
    versions = load("install_overlay").PUBLISHED_RELEASES.values()
    targets = set()
    for entry in inventory.read_text(encoding="utf-8").splitlines():
        if "{version}" in entry:
            targets.update(entry.replace("{version}", tag) for tag in versions)
        else:
            targets.add(entry)
    return targets


def checkout_release(source, commit):
    source.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "clone", "--quiet", "--shared", "--no-checkout", str(PROJECT), str(source)], check=True)
    subprocess.run(["git", "checkout", "--quiet", "--detach", commit], cwd=source, check=True)


def archive_root(output, version, language):
    return output / version / ("html" if language == "en" else "html-zh-cn")


def build_environment(commit, version, language):
    return dict(os.environ, READTHEDOCS="True", READTHEDOCS_PROJECT="scikit-uplift",
                READTHEDOCS_VERSION=version, READTHEDOCS_LANGUAGE=language,
                READTHEDOCS_GIT_COMMIT_HASH=commit, READTHEDOCS_CANONICAL_URL=f"{ORIGIN}/{language}/{version}/")


def build_native_targets(output, targets, legacy):
    """Render only the languages and tags referenced outside the maintenance overlay."""
    releases = set()
    for entry in targets:
        _, language, tag, _ = entry.split("/", 3)
        assert language in {"en", "zh-cn"} and re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag), entry
        if tag not in legacy:
            releases.add((tag, language))
    for tag, language in sorted(releases):
        commit = subprocess.check_output(
            ["git", "rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}"], cwd=PROJECT, text=True
        ).strip()
        source = output / "sources" / f"{tag}-{language}"
        checkout_release(source, commit)
        html = archive_root(output, tag, language)
        html.parent.mkdir(parents=True, exist_ok=True)
        env = build_environment(commit, tag, language)
        with (html.parent / f"build-{language}.log").open("w") as log:
            subprocess.run([sys.executable, "-m", "sphinx", "-W", "-E", "-b", "html", "docs", str(html)],
                           cwd=source, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)


def check_archive_targets(output, targets):
    """Check generated files and historical deep links against the rebuilt archives."""
    for entry in sorted(targets):
        path, _, fragment = entry.partition("#")
        _, language, version, name = path.split("/", 3)
        assert language in {"en", "zh-cn"} and version.startswith("v"), entry
        assert not Path(name).is_absolute() and not {"..", ".doctrees"}.intersection(path.split("/")), entry
        page = archive_root(output, version, language) / name
        assert page.is_file(), entry
        if fragment:
            assert name.endswith(".html"), entry
            html = BeautifulSoup(page.read_bytes(), "html.parser")
            assert html.find(id=fragment) or html.find("a", attrs={"name": fragment}), entry


def main(output):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    installer = load("install_overlay")
    processor = load("fix_html")
    downloads = load("preserve_downloads")
    manifest = json.loads(downloads.MANIFEST.read_text())
    results = []
    for commit, tag in installer.PUBLISHED_RELEASES.items():
        source = output / "sources" / tag
        checkout_release(source, commit)
        shutil.copytree(PROJECT / "docs/maintenance", source / ".rtd-maintenance")
        versions = [tag, "latest", "stable"] if tag == "v0.7.1" else [tag]
        for version in versions:
            destination = output / version
            html = destination / "html"
            destination.mkdir(parents=True, exist_ok=True)
            env = build_environment(commit, version, "en")
            tool = source / ".rtd-maintenance/install_overlay.py"
            with (destination / "build.log").open("w") as log:
                for command in ([sys.executable, str(tool)],
                                [sys.executable, str(tool), "--build-html", str(html)]):
                    subprocess.run(command, cwd=source, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
            assert subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip() == commit
            counts = check_html(html, version, tag.removeprefix("v"), processor)
            formats = downloads.preserved_formats_for_commit(commit)
            for format_ in formats:
                receipt = json.loads(subprocess.check_output(
                    [sys.executable, str(source / ".rtd-maintenance/preserve_downloads.py"),
                     str(destination), "--format", format_], cwd=source, env=env, text=True))
                expected = manifest["releases"][commit]["formats"][format_]
                file = destination / format_ / f"scikit-uplift.{format_}"
                assert file.stat().st_size == expected["byte_size"] == receipt["byte_size"]
                assert sha256(file) == expected["sha256"] == receipt["sha256"]
            counts["preserved_formats"] = formats
            results.append(dict(version=version, release=tag, commit=commit, **counts))
            (output / "results.json").write_text(json.dumps(results, indent=2) + "\n")
            print(json.dumps(results[-1]), flush=True)
    targets = archive_targets()
    build_native_targets(output, targets, installer.PUBLISHED_RELEASES.values())
    check_archive_targets(output, targets)
    print(f"Checked {len(installer.PUBLISHED_RELEASES)} original releases and latest/stable aliases.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python docs/tests/check_archived_releases.py OUTPUT_DIRECTORY")
    main(Path(sys.argv[1]))
