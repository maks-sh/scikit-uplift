"""Install the pinned publication configuration after the original Git checkout.

This runs before Read the Docs reads its YAML configuration, so it deliberately
uses only the Python standard library. It never checks out or changes a Git ref.
"""

import argparse
from collections import Counter
import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


# The 14 published release revisions observed in the RTD active-version list.
# Eligibility is based on HEAD, including when latest/stable alias these commits.
PUBLISHED_RELEASES = {
    "f24ecc8f620ad6cc50300e856b845a80762635a2": "v0.1.0",
    "7854df262776eaef217fab6a3770d7505477893b": "v0.1.1",
    "9e4baa64df5cfeea1b6ce97a41ef5afe0aedac4f": "v0.1.2",
    "3eef25490579f12eaefd8726d44b8310ad2ca241": "v0.2.0",
    "7c1e88a017c97d9be55605e740bc2ae03be311be": "v0.3.0",
    "412b4904397628d1e1101b7c6c4a561cc2ef38f5": "v0.3.1",
    "e9de7abbb327fd461c1fe8bea5c4a1f25d0a823e": "v0.3.2",
    "c9dd56aa0277e81ef7c4be62bf2fd33432e46f36": "v0.4.0",
    "e549140c45eadc6afd5401a1c133edd8a5770037": "v0.4.1",
    "e132f1285641fc7b5e2b762c5035b4e31da18b0c": "v0.5.0",
    "0038e659428f6e7a49b935b850651cd9a9db3f54": "v0.5.1",
    "48046b8671784c43dc941b7925fc76239caa11cf": "v0.6.0",
    "930a6e9dc7a2cc05f58075caee0988c0219ad8ff": "v0.7.0",
    "7c1b2b6af75724e103fc75bf2e8b070d80fb1d05": "v0.7.1",
}
# These immutable releases contain historical markup diagnostics. Keep their
# rendered pages, but accept only these exact locations/messages, once each.
HISTORICAL_WARNINGS = {
    "f24ecc8f620ad6cc50300e856b845a80762635a2": [
        'docs/tutorials.rst:10: WARNING: Duplicate explicit target name: "nbviewer".',
        'docs/tutorials.rst:10: WARNING: Duplicate explicit target name: "github".',
        "docs/Readme.rst: WARNING: document isn't included in any toctree",
    ],
    "7854df262776eaef217fab6a3770d7505477893b": [
        "sklift/metrics/metrics.py:docstring of sklift.metrics.metrics.response_rate_by_percentile:11: ERROR: Unexpected indentation.",
        "sklift/metrics/metrics.py:docstring of sklift.metrics.metrics.response_rate_by_percentile:12: WARNING: Block quote ends without a blank line; unexpected unindent.",
        "sklift/metrics/metrics.py:docstring of sklift.metrics.metrics.response_rate_by_percentile:17: ERROR: Unexpected indentation.",
        "sklift/metrics/metrics.py:docstring of sklift.metrics.metrics.response_rate_by_percentile:20: WARNING: Block quote ends without a blank line; unexpected unindent.",
        "sklift/viz/base.py:docstring of sklift.viz.base.plot_uplift_by_percentile:13: ERROR: Unexpected indentation.",
        "sklift/viz/base.py:docstring of sklift.viz.base.plot_uplift_by_percentile:16: WARNING: Block quote ends without a blank line; unexpected unindent.",
        "docs/Readme.rst: WARNING: document isn't included in any toctree",
    ],
}
UNUSED_BIBLIOGRAPHY = {
    "7c1e88a017c97d9be55605e740bc2ae03be311be",
    "412b4904397628d1e1101b7c6c4a561cc2ef38f5",
    "e9de7abbb327fd461c1fe8bea5c4a1f25d0a823e",
}
EXCLUDE_MARKER = "# scikit-uplift publication maintenance: exclude build tools"
EXCLUDE_CONFIG = """
# scikit-uplift publication maintenance: exclude build tools
exclude_patterns = list(globals().get("exclude_patterns", []))
if "maintenance/**" not in exclude_patterns:
    exclude_patterns.append("maintenance/**")
"""
BIBLIOGRAPHY_MARKER = "# scikit-uplift publication maintenance: unused historical bibliography"
DOWNLOAD_JOBS_MARKER = "      # Insert verified original download jobs here.\n"
DOWNLOAD_FORMATS_MARKER = "  # Insert verified original download formats here.\n"


def preserved_formats_for_commit(revision):
    path = Path(__file__).with_name("preserve_downloads.py")
    spec = importlib.util.spec_from_file_location("preserve_downloads", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.preserved_formats_for_commit(revision)


def publication_config(template, revision):
    formats = preserved_formats_for_commit(revision)
    if len(set(formats)) != len(formats) or set(formats) - {"pdf", "epub"}:
        raise ValueError("Unexpected preserved download formats")
    if DOWNLOAD_JOBS_MARKER not in template or DOWNLOAD_FORMATS_MARKER not in template:
        raise ValueError("Publication template is missing download insertion markers")
    jobs = "".join(
        f"      {format_}:\n"
        f'        - python docs/maintenance/preserve_downloads.py "$READTHEDOCS_OUTPUT" --format {format_}\n'
        for format_ in formats
    )
    return template.replace(DOWNLOAD_JOBS_MARKER, jobs).replace(
        DOWNLOAD_FORMATS_MARKER, "".join(f"  - {format_}\n" for format_ in formats)
    )


def install_overlay(repository_root=None):
    if os.environ.get("READTHEDOCS_PROJECT") != "scikit-uplift":
        raise RuntimeError("This publication overlay is only for scikit-uplift")

    root = Path(repository_root) if repository_root else Path(__file__).resolve().parents[2]
    original_commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    eligible = original_commit in PUBLISHED_RELEASES
    if eligible:
        source = root / "docs" / "maintenance" / "readthedocs.yml"
        destination = root / ".readthedocs.yml"
        if (root / ".readthedocs.yaml").exists():
            raise RuntimeError("Resolve the additional .readthedocs.yaml before applying this overlay")
        # Verify originals before selecting formats: dropping a format in RTD
        # would remove the previously published download.
        configured = publication_config(source.read_text(encoding="utf-8"), original_commit)
        destination.write_text(configured, encoding="utf-8")

    # The exported tools must stay out of Sphinx even on newer revisions that
    # use their own build configuration and dependencies.
    sphinx_config = root / "docs" / "conf.py"
    if sphinx_config.is_file():
        original_config = sphinx_config.read_text(encoding="utf-8")
        if EXCLUDE_MARKER not in original_config:
            sphinx_config.write_text(original_config.rstrip() + "\n" + EXCLUDE_CONFIG, encoding="utf-8")
        if original_commit in UNUSED_BIBLIOGRAPHY and BIBLIOGRAPHY_MARKER not in original_config:
            # These exact sources declare refs.bib but contain neither the
            # file nor any citation/bibliography directive that needs it.
            with sphinx_config.open("a", encoding="utf-8") as stream:
                stream.write("\n" + BIBLIOGRAPHY_MARKER + "\nbibtex_bibfiles = []\n")
    if not eligible:
        print("Kept native build configuration for revision:", original_commit)
        return False
    print("Installed documentation publication overlay; original HEAD:", original_commit)
    return True


def only_historical_warnings(root, revision, warning_file):
    if not warning_file.is_file():
        return False
    text = warning_file.read_text(encoding="utf-8")
    text = re.sub(r"\x1b\[[0-9;]*m", "", text).replace(str(root) + os.sep, "")
    records = [line.strip() for line in text.splitlines() if line.strip()]
    allowed = HISTORICAL_WARNINGS.get(revision, [])
    return bool(records) and Counter(records) <= Counter(allowed)


def build_html(output, repository_root=None):
    """Build a reviewed release with version metadata from its original commit."""
    if os.environ.get("READTHEDOCS_PROJECT") != "scikit-uplift":
        raise RuntimeError("This publication overlay is only for scikit-uplift")
    root = Path(repository_root) if repository_root else Path(__file__).resolve().parents[2]
    original_commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    tag = PUBLISHED_RELEASES.get(original_commit)
    if tag is None:
        raise RuntimeError("Legacy HTML build requires a reviewed release revision")
    release = tag.removeprefix("v")
    command = [sys.executable, "-m", "sphinx", "-W", "--keep-going",
               "-D", "release=" + release, "-D", "version=" + release,
               "-b", "html", "docs", str(output)]
    if original_commit not in HISTORICAL_WARNINGS:
        subprocess.run(command, cwd=root, check=True)
        return
    with tempfile.TemporaryDirectory(prefix="sklift-archive-warnings-") as temporary:
        warning_file = Path(temporary) / "warnings.log"
        try:
            subprocess.run(command + ["-w", str(warning_file)], cwd=root, check=True)
        except subprocess.CalledProcessError as error:
            if error.returncode != 1 or not only_historical_warnings(root, original_commit, warning_file):
                raise
            print("Preserved historical markup diagnostics for", tag,
                  "; all diagnostics matched the reviewed archive locations")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-html", type=Path, metavar="OUTPUT")
    args = parser.parse_args()
    if args.build_html is None:
        install_overlay()
    else:
        build_html(args.build_html)
