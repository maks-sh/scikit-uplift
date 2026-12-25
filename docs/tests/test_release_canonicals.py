from pathlib import Path

import pytest

import check_release_canonicals as checks


def test_markdown_targets(monkeypatch):
    files = "index.md\nuser_guide/models/solo.md\ntutorials/demo.md\napi/index.md\n_static/logo.svg"
    monkeypatch.setattr(checks.subprocess, "check_output", lambda *args, **kwargs: files)
    assert checks.shared_paths("v1.0.0") == {
        ("en", Path("index.html")),
        ("en", Path("user_guide/models/solo.html")),
        ("en", Path("tutorials/demo.html")),
    }


@pytest.fixture
def backport(tmp_path, monkeypatch):
    # The old branch has only the home page. The deployed release also has a guide.
    home = ("en", Path("index.html"))
    guide = ("en", Path("user_guide/new.html"))
    (tmp_path / home[1]).touch()
    monkeypatch.setenv("GITHUB_REF_TYPE", "branch")
    monkeypatch.setenv("GITHUB_REF_NAME", "master")
    paths = {
        "HEAD": {home},
        "refs/remotes/origin/docs-release": {home, guide},
        "v1.0.0": {home, guide},
    }
    monkeypatch.setattr(checks, "release_tags", lambda *args: ["v1.0.0"])
    monkeypatch.setattr(checks, "shared_paths", paths.__getitem__)
    return paths["HEAD"]


def test_backport_can_omit_newer_pages_before_and_after_tagging(tmp_path, backport, monkeypatch, capsys):
    checks.check_published_paths(tmp_path, tmp_path)
    assert "Only safe for a backport" in capsys.readouterr().out
    monkeypatch.setenv("GITHUB_REF_TYPE", "tag")
    monkeypatch.setenv("GITHUB_REF_NAME", "v0.9.1")
    checks.check_published_paths(tmp_path, tmp_path)
    monkeypatch.setenv("GITHUB_REF_NAME", "v1.1.0")
    with pytest.raises(AssertionError, match="new.html"):
        checks.check_published_paths(tmp_path, tmp_path)


@pytest.mark.parametrize("tag", [None, "v0.9.1"])
def test_backport_needs_all_its_targets_on_latest(tmp_path, backport, monkeypatch, tag):
    if tag:
        monkeypatch.setenv("GITHUB_REF_TYPE", "tag")
        monkeypatch.setenv("GITHUB_REF_NAME", tag)
    backport.add(("zh-cn", Path("tutorials/extra.html")))
    with pytest.raises(AssertionError):
        checks.check_published_paths(tmp_path, tmp_path)


@pytest.mark.parametrize("tag", [None, "v0.9.1"])
def test_backport_accepts_only_moves_with_a_deployed_target(tmp_path, backport, monkeypatch, tag):
    if tag:
        monkeypatch.setenv("GITHUB_REF_TYPE", "tag")
        monkeypatch.setenv("GITHUB_REF_NAME", tag)
    backport.add(("en", Path("user_guide/models/classification.html")))

    def inventory(command, **kwargs):
        assert command == ["git", "show", "refs/remotes/origin/docs-release:docs/tests/published_redirects.txt"]
        return checks.subprocess.CompletedProcess(command, 0, stdout=rule)

    monkeypatch.setattr(checks.subprocess, "run", inventory)
    source = "/en/latest/user_guide/models/classification.html"
    for rule in ("", f"{source} /en/latest/user_guide/missing.html"):
        with pytest.raises(AssertionError):
            checks.check_published_paths(tmp_path, tmp_path)
    rule = f"{source} /en/latest/user_guide/new.html"
    checks.check_published_paths(tmp_path, tmp_path)


def test_missing_build_output_is_not_a_backport(tmp_path, backport):
    backport.add(("en", Path("user_guide/new.html")))
    with pytest.raises(AssertionError, match="new.html"):
        checks.check_published_paths(tmp_path, tmp_path)


def test_published_move_requires_target_even_before_tagging(tmp_path, backport, monkeypatch):
    old = ("en", Path("user_guide/models/classification.html"))
    monkeypatch.setattr(checks, "shared_paths", lambda ref: backport | {old} if ref == "v1.0.0" else backport)
    with pytest.raises(AssertionError, match="missing redirect target"):
        checks.check_published_paths(tmp_path, tmp_path)
    target = tmp_path / "user_guide/models/index.html"
    target.parent.mkdir(parents=True)
    target.touch()
    checks.check_published_paths(tmp_path, tmp_path)


def test_latest_moves_exclude_chains_and_cross_site_targets(monkeypatch):
    rules = """\
/en/latest/old.html /en/latest/next.html
/en/latest/next.html /en/latest/new.html
/en/latest/guide.html /zh-cn/latest/guide.html
/en/latest/book.html /en/stable/book.html
/en/latest/exit.html /en/latest/../outside.html
/en/stable/old.html /en/latest/new.html
"""
    monkeypatch.setattr(Path, "read_text", lambda *args, **kwargs: rules)
    assert checks.latest_page_moves() == {("en", "next.html"): "new.html"}
