"""Smoke-test the real Sphinx configuration with a one-page RTD project."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from bs4 import BeautifulSoup


DOCS = Path(__file__).resolve().parents[1]
PUBLIC = "https://www.uplift-modeling.com/"


def build(src, language, version, verified=""):
    out = src.parent / (language + "-" + version)
    host = PUBLIC if language == "en" else "https://translation.example.org/"
    env = dict(os.environ, READTHEDOCS="True", READTHEDOCS_LANGUAGE=language,
               READTHEDOCS_VERSION=version, READTHEDOCS_VERSION_TYPE="tag" if version.startswith("v") else "branch",
               READTHEDOCS_CANONICAL_URL=f"{host}{language}/{version}/",
               SKLIFT_PAIRED_VERSIONS=verified)
    subprocess.run([sys.executable, "-m", "sphinx", "-qW", "-b", "html", "-c", DOCS, src, out],
                   env=env, check=True)
    return BeautifulSoup((out / "index.html").read_bytes(), "html.parser")


def check(src):
    src.mkdir()
    shutil.copytree(DOCS / "locale", src / "locale")
    (src / "locale/zh_CN/tutorials.json").write_text("{}")
    (src / "index.rst").write_text(
        "Example\n=======\n\n`API <https://www.uplift-modeling.com/en/latest/api/index.html>`_\n"
    )
    for version, verified in [("latest", ""), ("stable", "latest"), ("v1.0", "latest stable")]:
        html = build(src, "en", version, verified)
        assert not html.select('.doc-languages, a[href*="/zh-cn/"]'), version

    html = build(src, "en", "latest", "latest")
    assert html.select_one(".doc-languages a")["href"] == PUBLIC + "zh-cn/latest/index.html"

    for version, verified in [("v1.0", ""), ("stable", "latest stable")]:
        html = build(src, "zh-cn", version, verified)
        english = PUBLIC + "en/" + (version if verified else "latest") + "/"
        assert [a["href"] for a in html.select(".english-references a")] == [
            english + "api/index.html", english + "changelog.html"
        ]
        assert html.select_one('[role="main"] a[href*="api/index.html"]')["href"] == english + "api/index.html"
        assert [a["href"] for a in html.select(".doc-languages a")] == (
            [english + "index.html"] if verified else []
        )
    print("Checked hosted version opt-in and separate Chinese project links.")


if __name__ == "__main__":
    with TemporaryDirectory() as root:
        check(Path(root) / "src")
