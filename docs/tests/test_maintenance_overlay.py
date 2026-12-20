"""Keep publication maintenance scoped to the reviewed archive revisions."""

import importlib.util
from pathlib import Path
import sys

import pytest


MODULE_PATH = Path(__file__).resolve().parents[1] / "maintenance" / "install_overlay.py"
SPEC = importlib.util.spec_from_file_location("install_overlay", MODULE_PATH)
overlay = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(overlay)


def checkout(tmp_path, monkeypatch, revision):
    (tmp_path / "docs" / "maintenance").mkdir(parents=True)
    (tmp_path / "docs" / "maintenance" / "readthedocs.yml").write_text(
        MODULE_PATH.with_name("readthedocs.yml").read_text())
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
    assert "docs/maintenance/install_overlay.py --build-html" in (root / ".readthedocs.yml").read_text()
    assert "native: true" not in (root / ".readthedocs.yml").read_text()
    assert overlay.install_overlay(root) is True
    assert (root / "docs" / "conf.py").read_text() == first_config
    namespace = {}
    exec(first_config, namespace)
    assert namespace["exclude_patterns"] == ["_build", "maintenance/**"]


def test_new_revision_keeps_native_build_and_excludes_tools(tmp_path, monkeypatch):
    root = checkout(tmp_path, monkeypatch, "a" * 40)
    # A friendly-looking old version name must not opt a new commit into the pin.
    monkeypatch.setenv("READTHEDOCS_VERSION", "v0.1.2")
    assert overlay.install_overlay(root) is False
    assert (root / ".readthedocs.yml").read_text() == "native: true\n"
    namespace = {}
    exec((root / "docs" / "conf.py").read_text(), namespace)
    assert namespace["exclude_patterns"] == ["_build", "maintenance/**"]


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
