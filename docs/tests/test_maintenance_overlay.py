"""Keep publication maintenance scoped to the reviewed archive revisions."""

import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

import pytest


MODULE_PATH = Path(__file__).resolve().parents[1] / "maintenance" / "install_overlay.py"
SPEC = importlib.util.spec_from_file_location("install_overlay", MODULE_PATH)
overlay = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(overlay)


def checkout(tmp_path, monkeypatch, revision):
    (tmp_path / "docs").mkdir(parents=True)
    (tmp_path / ".readthedocs.yml").write_text("native: true\n")
    (tmp_path / "docs" / "conf.py").write_text("exclude_patterns = ['_build']\n")
    monkeypatch.setenv("READTHEDOCS_PROJECT", "scikit-uplift")
    monkeypatch.setattr(overlay.subprocess, "check_output", lambda *args, **kwargs: revision + "\n")
    monkeypatch.setattr(overlay, "preserved_formats_for_commit", lambda commit: [])
    return tmp_path


def test_reviewed_release_gets_overlay_once(tmp_path, monkeypatch):
    root = checkout(tmp_path, monkeypatch, "9e4baa64df5cfeea1b6ce97a41ef5afe0aedac4f")
    assert overlay.install_overlay(root) is True
    first_config = (root / "docs" / "conf.py").read_text()
    assert ".rtd-maintenance/install_overlay.py --build-html" in (root / ".readthedocs.yml").read_text()
    assert "native: true" not in (root / ".readthedocs.yml").read_text()
    assert overlay.install_overlay(root) is True
    assert (root / "docs" / "conf.py").read_text() == first_config
    assert first_config == "exclude_patterns = ['_build']\n"


def test_htmlzip_job_packages_repaired_html_without_shell_quoting(tmp_path, monkeypatch):
    root = checkout(tmp_path, monkeypatch, "e549140c45eadc6afd5401a1c133edd8a5770037")
    overlay.install_overlay(root)
    config = (root / ".readthedocs.yml").read_text()
    command = config.split("htmlzip:", 1)[1].strip().splitlines()[0].split()
    assert command == ["-", "python", ".rtd-maintenance/package_html.py"]

    tools = root / ".rtd-maintenance"
    tools.mkdir()
    shutil.copy2(MODULE_PATH.with_name("package_html.py"), tools)
    output = root / "build output"
    files = {
        "index.html": b"Home",
        "guide/page.html": b'<link rel="canonical" href="https://example.org/en/latest/guide/page.html">',
        "_static/logo.png": b"\x89PNG",
    }
    for name, data in files.items():
        path = output / "html" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    (output / ".doctrees").mkdir()
    (output / ".doctrees" / "index.doctree").write_bytes(b"cache")

    monkeypatch.setenv("READTHEDOCS_OUTPUT", str(output))
    subprocess.run([sys.executable, command[2]], cwd=root, check=True)
    with zipfile.ZipFile(output / "htmlzip" / "scikit-uplift.zip") as archive:
        assert {f.filename: archive.read(f) for f in archive.infolist() if not f.is_dir()} == files


def test_htmlzip_refuses_incomplete_build(tmp_path, monkeypatch):
    (tmp_path / "html").mkdir()
    monkeypatch.setenv("READTHEDOCS_OUTPUT", str(tmp_path))
    result = subprocess.run(
        [sys.executable, str(MODULE_PATH.with_name("package_html.py"))],
        capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "Missing documentation homepage" in result.stderr
    assert not (tmp_path / "htmlzip" / "scikit-uplift.zip").exists()


def test_new_revision_keeps_native_build_unchanged(tmp_path, monkeypatch):
    root = checkout(tmp_path, monkeypatch, "a" * 40)
    # A friendly-looking old version name must not opt a new commit into the pin.
    monkeypatch.setenv("READTHEDOCS_VERSION", "v0.1.2")
    assert overlay.install_overlay(root) is False
    assert (root / ".readthedocs.yml").read_text() == "native: true\n"
    assert (root / "docs" / "conf.py").read_text() == "exclude_patterns = ['_build']\n"


@pytest.mark.parametrize("requested_revision", ["tag", "post-tag"])
def test_documented_checkout_hook_preserves_native_version_and_tracked_tools(tmp_path, requested_revision):
    from setuptools_scm import get_version

    source = tmp_path / "future-release"
    tools = source / "docs" / "maintenance"
    tools.mkdir(parents=True)
    for name in ("install_overlay.py", "readthedocs.yml"):
        shutil.copy2(MODULE_PATH.with_name(name), tools / name)
    (source / "docs" / "conf.py").write_text("# Native future configuration\n")
    (source / ".readthedocs.yml").write_text("native: true\n")

    def git(*arguments, root=source):
        return subprocess.check_output(["git", *arguments], cwd=root, text=True).strip()

    def commit(message):
        git("add", ".")
        git("-c", "user.name=Publication test", "-c", "user.email=publication@example.invalid",
            "commit", "-qm", message)

    git("init", "-q")
    commit("Capture pinned maintenance tools")
    maintenance_revision = git("rev-parse", "HEAD")
    future_tool = b"# A future release owns different tracked maintenance tools.\n"
    (tools / "install_overlay.py").write_bytes(future_tool)
    commit("Prepare a future release")
    git("tag", "v9.0.0")
    tagged_revision = git("rev-parse", "HEAD")
    assert get_version(root=source) == "9.0.0"
    (source / "after-release.txt").write_text("One native commit after the release tag.\n")
    commit("Continue native development")
    post_tag_revision = git("rev-parse", "HEAD")
    post_tag_version = get_version(root=source)
    assert post_tag_version.startswith("9.0.1.dev1+")
    original_revision = tagged_revision if requested_revision == "tag" else post_tag_revision
    expected_version = "9.0.0" if requested_revision == "tag" else post_tag_version
    tracked_paths = (".readthedocs.yml", "docs/conf.py", "docs/maintenance/install_overlay.py",
                     "docs/maintenance/readthedocs.yml")
    originals = {path: (source / path).read_bytes() for path in tracked_paths}

    remote = tmp_path / "origin.git"
    subprocess.run(["git", "clone", "--bare", str(source), str(remote)], check=True)
    root = tmp_path / "checkout"
    root.mkdir()
    # Execute the actual runbook rather than duplicating its checkout commands.
    # A shallow clone must fail the tag/distance assertions below.
    commands = MODULE_PATH.with_name("README.md").read_text().split("```sh\n", 1)[1].split("```", 1)[0]
    commands = commands.replace("MAINTENANCE_COMMIT_SHA", maintenance_revision)
    environment = {**os.environ, "READTHEDOCS_PROJECT": "scikit-uplift",
                   "READTHEDOCS_GIT_CLONE_URL": remote.as_uri(),
                   "READTHEDOCS_GIT_IDENTIFIER": "refs/tags/v9.0.0" if requested_revision == "tag"
                   else post_tag_revision}
    subprocess.run(["sh", "-eu", "-c", commands], cwd=root, env=environment, check=True)

    isolated = root / ".rtd-maintenance"
    assert (isolated / "install_overlay.py").read_bytes() != future_tool
    assert {path: (root / path).read_bytes() for path in originals} == originals
    assert git("rev-parse", "HEAD", root=root) == original_revision
    assert git("rev-parse", "refs/tags/v9.0.0", root=root) == tagged_revision
    assert git("rev-parse", "--is-shallow-repository", root=root) == "false"
    assert git("rev-list", "--count", "v9.0.0..HEAD", root=root) == (
        "0" if requested_revision == "tag" else "1")
    assert git("status", "--porcelain", "--untracked-files=no", root=root) == ""
    assert get_version(root=root) == expected_version


def test_other_project_is_not_modified(tmp_path, monkeypatch):
    root = checkout(tmp_path, monkeypatch, "9e4baa64df5cfeea1b6ce97a41ef5afe0aedac4f")
    monkeypatch.setenv("READTHEDOCS_PROJECT", "another-project")
    with pytest.raises(RuntimeError, match="only for scikit-uplift"):
        overlay.install_overlay(root)
    assert (root / ".readthedocs.yml").read_text() == "native: true\n"
    assert (root / "docs" / "conf.py").read_text() == "exclude_patterns = ['_build']\n"


@pytest.mark.parametrize("revision,tag", list(overlay.PUBLISHED_RELEASES.items()))
@pytest.mark.parametrize("alias", ["tag", "latest", "stable"])
def test_html_build_uses_original_release_for_every_alias(tmp_path, monkeypatch, revision, tag, alias):
    root = checkout(tmp_path, monkeypatch, revision)
    monkeypatch.setenv("READTHEDOCS_VERSION", tag if alias == "tag" else alias)
    assert overlay.install_overlay(root) is True
    calls = []
    monkeypatch.setattr(overlay.subprocess, "run", lambda *args, **kwargs: calls.append((args, kwargs)))
    output = root / "output"
    overlay.build_html(output, root)
    assert len(calls) == 1
    (command,), options = calls[0]
    if revision in overlay.HISTORICAL_WARNINGS:
        assert command[-2] == "-w"
        command = command[:-2]
    assert command == [
        sys.executable, "-m", "sphinx", "-W", "--keep-going",
        "-D", "release=" + tag.removeprefix("v"), "-D", "version=" + tag.removeprefix("v"),
        "-d", str(output.parent / ".doctrees"),
        "-b", "html", "docs", str(output),
    ]
    assert options == {"cwd": root, "check": True}


def test_html_build_refuses_unreviewed_revision(tmp_path, monkeypatch):
    root = checkout(tmp_path, monkeypatch, "a" * 40)
    monkeypatch.setenv("READTHEDOCS_VERSION", "v0.6.0")
    calls = []
    monkeypatch.setattr(overlay.subprocess, "run", lambda *args, **kwargs: calls.append(args))
    with pytest.raises(RuntimeError, match="requires a reviewed release"):
        overlay.build_html(root / "output", root)
    assert calls == []


def test_known_markup_diagnostics_do_not_allow_failed_autodoc(tmp_path):
    revision = "f24ecc8f620ad6cc50300e856b845a80762635a2"
    warning_file = tmp_path / "warnings.log"
    known = overlay.HISTORICAL_WARNINGS[revision]
    warning_file.write_text("\n".join(str(tmp_path) + "/" + line for line in known))
    assert overlay.only_historical_warnings(tmp_path, revision, warning_file)
    with warning_file.open("a") as stream:
        stream.write("\nWARNING: autodoc: failed to import function 'sklift.models.SoloModel'\n")
    assert not overlay.only_historical_warnings(tmp_path, revision, warning_file)
    assert not overlay.only_historical_warnings(tmp_path, "a" * 40, warning_file)


@pytest.mark.parametrize("formats", [[], ["pdf"], ["epub"], ["pdf", "epub"]])
def test_only_verified_original_formats_are_selected(tmp_path, monkeypatch, formats):
    root = checkout(tmp_path, monkeypatch, "9e4baa64df5cfeea1b6ce97a41ef5afe0aedac4f")
    monkeypatch.setattr(overlay, "preserved_formats_for_commit", lambda commit: formats)
    overlay.install_overlay(root)
    config = (root / ".readthedocs.yml").read_text()
    assert "  - htmlzip\n" in config
    for format_ in ("pdf", "epub"):
        assert (f"  - {format_}\n" in config) == (format_ in formats)
        assert (f'--format {format_}\n' in config) == (format_ in formats)


def test_missing_original_download_does_not_replace_native_yaml(tmp_path, monkeypatch):
    root = checkout(tmp_path, monkeypatch, "9e4baa64df5cfeea1b6ce97a41ef5afe0aedac4f")

    def missing(commit):
        raise ValueError("Archived download checksum mismatch")
    monkeypatch.setattr(overlay, "preserved_formats_for_commit", missing)
    with pytest.raises(ValueError, match="checksum mismatch"):
        overlay.install_overlay(root)
    assert (root / ".readthedocs.yml").read_text() == "native: true\n"
