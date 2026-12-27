"""Keep development pages and their downloads out of release search results."""
from pathlib import Path
import re
from urllib.parse import urlsplit

from .page_sitemaps import ORIGIN


def is_dev_build(env):
    """Reject a mismatched RTD checkout before it can publish indexable pages."""
    version = env.get("READTHEDOCS_VERSION")
    branch = env.get("READTHEDOCS_GIT_IDENTIFIER")
    base = env.get("READTHEDOCS_CANONICAL_URL", "").rstrip("/")
    if version != "dev" and branch != "dev" and urlsplit(base).path not in {"/en/dev", "/zh-cn/dev"}:
        return False

    language = env.get("READTHEDOCS_LANGUAGE")
    projects = {"en": "scikit-uplift", "zh-cn": "scikit-uplift-zh-cn"}
    if not (version == branch == "dev" and env.get("READTHEDOCS_VERSION_TYPE") == "branch"
            and language in projects and env.get("READTHEDOCS_PROJECT") == projects[language]
            and base == f"{ORIGIN}/{language}/dev"
            and re.fullmatch("[0-9a-f]{40}", env.get("READTHEDOCS_GIT_COMMIT_HASH", ""))):
        raise ValueError("Inconsistent Read the Docs development version, language or revision")
    return True


def dev_home(app, language):
    # CI serves both languages under one root. Offline downloads need an absolute URL.
    origin = ORIGIN if app.builder.name == "singlehtml" else ""
    return f"{origin}/{language}/dev/"


def set_dev_context(app, pagename, templatename, context, doctree):
    # Suppress canonical and tutorial alternates without changing the 404 URL prefix.
    language = "zh-cn" if app.config.language == "zh_CN" else "en"
    context.update(pageurl="", dev_docs=True, dev_sha=app.config.notebook_revision,
                   dev_release=f"{ORIGIN}/{language}/latest/", dev_english=dev_home(app, "en"),
                   dev_chinese=dev_home(app, "zh-cn"))


def remove_dev_downloads(app, exception):
    """Sphinx copies downloads and nbsphinx also writes a notebook beside each tutorial."""
    if exception or app.builder.name != "html":
        return
    root = Path(app.outdir).resolve()
    copies = [root / "_downloads" / dest for _, dest in app.env.dlfiles.values()]
    copies.extend(root / dest for dest in app.env.nbsphinx_notebooks.values())
    for path in copies:
        if not path.resolve().is_relative_to(root):
            raise ValueError(f"Download outside the development build: {path}")
        path.unlink(missing_ok=True)
