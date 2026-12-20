"""Do not let the archive check silently skip cross-version 404 navigation."""

import pytest

import check_archived_releases as checks


@pytest.mark.parametrize("target,wrong_version", [
    ("/en/v0.1.2/index.html", False),
    ("https://example.org/en/latest/help.html", False),
    ("/en/latest/index.html", True),
    ("https://scikit-uplift.readthedocs.io/en/latest/api/index.html", True),
])
def test_404_navigation_preserves_its_requested_version(tmp_path, target, wrong_version):
    root = tmp_path / "html"
    root.mkdir()
    (root / "index.html").write_text(
        '<html><head><title>scikit-uplift 0.1.2 documentation</title></head>'
        '<body><main>Original release article.</main></body></html>')
    (root / "404.html").write_text(
        '<html><head><title>404 Page Not Found</title></head><body>'
        f'<a href="{target}">Help</a></body></html>')
    processor = checks.load("fix_html")
    if wrong_version:
        with pytest.raises(AssertionError, match="404 URL changed version"):
            checks.check_html(root, "v0.1.2", "0.1.2", processor)
    else:
        checks.check_html(root, "v0.1.2", "0.1.2", processor)
