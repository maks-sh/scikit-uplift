"""Keep publication maintenance scoped to the reviewed archive revisions."""

import importlib.util
from pathlib import Path

import pytest


MODULE_PATH = Path(__file__).resolve().parents[1] / "maintenance" / "install_overlay.py"
SPEC = importlib.util.spec_from_file_location("install_overlay", MODULE_PATH)
overlay = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(overlay)


def checkout(tmp_path, monkeypatch, revision):
    (tmp_path / "docs" / "maintenance").mkdir(parents=True)
    (tmp_path / "docs" / "maintenance" / "readthedocs.yml").write_text("legacy: true\n")
    (tmp_path / ".readthedocs.yml").write_text("native: true\n")
    (tmp_path / "docs" / "conf.py").write_text("exclude_patterns = ['_build']\n")
    monkeypatch.setenv("READTHEDOCS_PROJECT", "scikit-uplift")
    monkeypatch.setattr(overlay.subprocess, "check_output", lambda *args, **kwargs: revision + "\n")
    return tmp_path


def test_reviewed_release_gets_overlay_once(tmp_path, monkeypatch):
    root = checkout(tmp_path, monkeypatch, "9e4baa64df5cfeea1b6ce97a41ef5afe0aedac4f")
    assert overlay.install_overlay(root) is True
    first_config = (root / "docs" / "conf.py").read_text()
    assert (root / ".readthedocs.yml").read_text() == "legacy: true\n"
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
