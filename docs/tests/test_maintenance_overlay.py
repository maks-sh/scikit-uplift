"""Keep publication maintenance scoped to the reviewed archive revisions."""

import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys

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


def test_new_revision_keeps_native_build_unchanged(tmp_path, monkeypatch):
    root = checkout(tmp_path, monkeypatch, "a" * 40)
    # A friendly-looking old version name must not opt a new commit into the pin.
    monkeypatch.setenv("READTHEDOCS_VERSION", "v0.1.2")
    assert overlay.install_overlay(root) is False
    assert (root / ".readthedocs.yml").read_text() == "native: true\n"
    assert (root / "docs" / "conf.py").read_text() == "exclude_patterns = ['_build']\n"


def test_isolated_checkout_hook_preserves_future_tag_and_tracked_tools(tmp_path, monkeypatch):
    from setuptools_scm import get_version

    root = tmp_path / "future-release"
    tools = root / "docs" / "maintenance"
    tools.mkdir(parents=True)
    for name in ("install_overlay.py", "readthedocs.yml"):
        shutil.copy2(MODULE_PATH.with_name(name), tools / name)
    (root / "docs" / "conf.py").write_text("# Native future configuration\n")
    (root / ".readthedocs.yml").write_text("native: true\n")

    def git(*arguments):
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
    original_revision = git("rev-parse", "HEAD")
    originals = {path: path.read_bytes() for path in (
        root / ".readthedocs.yml", root / "docs" / "conf.py", tools / "install_overlay.py",
        tools / "readthedocs.yml",
    )}
    assert get_version(root=root) == "9.0.0"

    # Reproduce the documented hook: export beside docs, never over tracked tools.
    isolated = root / ".rtd-maintenance"
    isolated.mkdir()
    archive = subprocess.check_output(
        ["git", "archive", maintenance_revision, "docs/maintenance"], cwd=root)
    subprocess.run(["tar", "-x", "--strip-components=2", "-C", str(isolated)],
                   input=archive, check=True)
    monkeypatch.setenv("READTHEDOCS_PROJECT", "scikit-uplift")
    subprocess.run([sys.executable, str(isolated / "install_overlay.py")], cwd=root, check=True)

    assert (isolated / "install_overlay.py").read_bytes() != future_tool
    assert {path: path.read_bytes() for path in originals} == originals
    assert git("rev-parse", "HEAD") == original_revision
    assert git("status", "--porcelain", "--untracked-files=no") == ""
    assert get_version(root=root) == "9.0.0"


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
