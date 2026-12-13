import os
import sys
import datetime
import json
from shutil import copyfile
from collections import Counter
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from docutils import nodes
from sphinx.util.osutil import relative_uri
from sphinx import addnodes, util
from sphinx.util.nodes import traverse_parent

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from sklift import __version__

# Configuration file for the Sphinx documentation builder.
#
# This file only contains a selection of the most common options. For a full
# list see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Path setup --------------------------------------------------------------

# If extensions (or modules to document with autodoc) are in another directory,
# add these directories to sys.path here. If the directory is relative to the
# documentation root, use os.path.abspath to make it absolute, like shown here.
#
# import os
# import sys
# sys.path.insert(0, os.path.abspath('.'))


# -- Project information -----------------------------------------------------

project = 'scikit-uplift'
author = 'Maksim Shevchenko and Contributors'
copyright = "{}, {}".format(datetime.datetime.now().year, author)

# The full version, including alpha/beta/rc tags
release = __version__


# -- General configuration ---------------------------------------------------

# Add any Sphinx extension module names here, as strings. They can be
# extensions coming with Sphinx (named 'sphinx.ext.*') or your custom
# ones.
extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.viewcode",
    "sphinx.ext.mathjax",
    "sphinx.ext.napoleon",
    "myst_parser",
    "sphinx.ext.intersphinx",
    "sphinxcontrib.bibtex",
    "nbsphinx_link",
]

bibtex_bibfiles = ['refs.bib']
bibtex_reference_style = 'author_year'

# Render the saved results. The notebooks use widgets only for download progress.
nbsphinx_execute = "never"
nbsphinx_widgets_path = ""
nbsphinx_requirejs_path = ""
nbsphinx_epilog = """
{% set notebook = env.metadata[env.docname]['nbsphinx-link-target'].as_posix() %}
.. only:: html

    :download:`Download notebook <../../{{ notebook }}>` ·
    `Open in Colab <https://colab.research.google.com/github/maks-sh/scikit-uplift/blob/master/{{ notebook }}>`__
"""
notebook_revision = os.environ.get("READTHEDOCS_GIT_COMMIT_HASH") or "master"

# Keep links to sections published under earlier notebook headings.
NOTEBOOK_SECTION_ALIASES = {
    "tutorials/compare-uplift-models-with-qini": {
        "Try-different-values-of-k": ("Uplift@k-for-ClassTransformation", "Uplift@k-for-TwoModels"),
    },
    "tutorials/criteo-uvet-data-analysis": {
        "Explore-the-Criteo-UVET-bidding-experiment": ("EDA-of-the-Criteo-UVET-bidding-experiment",),
        "Compare-value-and-spend-by-multiplier": ("Count-won-impressions-and-compare-arm-totals",),
        "Select-a-multiplier-on-validation": ("Select-fixed-multipliers-on-validation",),
        "Check-the-selected-multipliers-on-test": ("Evaluate-both-fixed-choices-on-the-held-out-part",),
        "Results": ("Reading-the-result",),
    },
    "tutorials/gym-incentives-data-analysis": {
        "Explore-the-gym-attendance-experiments": ("EDA-of-the-gym-attendance-experiments",),
        "Compare-attendance-by-group": ("Identify-the-participants-and-arms",),
        "Adjust-for-earlier-attendance": ("A-baseline-adjusted-for-earlier-attendance",),
        "Results": ("Reading-the-result",),
    },
    "tutorials/lazada-vouchers-data-analysis": {
        "Explore-the-Lazada-voucher-experiment": ("EDA-of-the-Lazada-voucher-experiment",),
        "Compare-the-training-and-test-groups": ("Voucher-exposure-and-response",),
        "Train-a-first-uplift-model": ("Evaluate-a-two-model-ranking",),
        "Results": ("Reading-the-result",),
    },
    "tutorials/orange-churn-data-analysis": {
        "Explore-the-Orange-Belgium-retention-campaign": ("EDA-of-the-Orange-Belgium-retention-campaign",),
        "Compare-retention-by-group": ("Measure-retention-in-the-randomized-groups",),
        "Compare-two-ways-to-prioritize-calls": ("Compare-call-priorities-on-held-out-customers",),
        "Results": ("Reading-the-result",),
    },
}


def configure_linked_notebook_reader(app, config):
    # Run after nbsphinx registers its suffixes. Otherwise nbsphinx-link adds
    # this format during parsing, invalidating the cached config on every build.
    config.nbsphinx_custom_formats.setdefault(".nblink", ["nbformat.reads", {"as_version": 4}])


def notebook_images(doctree):
    prefix = "https://raw.githubusercontent.com/maks-sh/scikit-uplift/master/docs/_static/images/"
    for image in doctree.findall(nodes.image):
        uri = image["uri"]
        if uri.startswith(prefix):
            yield image, "_static/images/" + uri.removeprefix(prefix)


def record_notebook_dependencies(app, doctree):
    if "nbsphinx-link-target" not in app.env.metadata[app.env.docname]:
        return
    # The tutorial catalog sets the labels in each notebook's sidebar.
    app.env.note_dependency("tutorials.rst")
    app.env.note_dependency("notebook_descriptions.json")
    for _, asset in notebook_images(doctree):
        app.env.note_dependency(asset)
    # Sphinx 5 reuses docutils settings across .nblink files. Once Sphinx has
    # recorded this notebook's dependencies, the next notebook needs a fresh list.
    doctree.settings.record_dependencies.list.clear()


def resolve_notebook_links(app, doctree, docname):
    """Point standalone notebook URLs at the revision, pages and images in this HTML build."""
    if app.builder.format != "html":
        return

    colab = "https://colab.research.google.com/github/maks-sh/scikit-uplift/blob/"
    github = "https://github.com/maks-sh/scikit-uplift/blob/master/"
    published_docs = "https://www.uplift-modeling.com/en/latest/"
    linked_pages = {
        github + metadata["nbsphinx-link-target"].as_posix(): page
        for page, metadata in app.env.metadata.items()
        if "nbsphinx-link-target" in metadata
    }
    is_notebook = "nbsphinx-link-target" in app.env.metadata.get(docname, {})
    is_archive = app.builder.name == "singlehtml" and app.config.language == "en"
    if is_notebook or is_archive:
        linked_pages.update({f"{published_docs}{page}.html": page for page in app.env.found_docs})
        linked_pages[published_docs] = app.config.master_doc

    for link in doctree.findall(nodes.reference):
        uri = link.get("refuri", "")
        source_links = (
            ("https://github.com/maks-sh/scikit-uplift/blob/", "GitHub"),
        )
        source_link = next((prefix for prefix, label in source_links
                            if link.astext() == label and uri.startswith(prefix + "master/notebooks/")), None)
        if source_link:
            path = uri.removeprefix(source_link + "master/")
            link["refuri"] = f"{source_link}{app.config.notebook_revision}/{path}"
        elif uri.startswith(colab + "master/notebooks/"):
            path = uri.removeprefix(colab + "master/")
            link["refuri"] = f"{colab}{app.config.notebook_revision}/{path}"
        elif is_notebook or (is_archive and link.astext() != uri):
            page_url, separator, fragment = uri.partition("#")
            if page_url in linked_pages:
                page_uri = app.builder.get_relative_uri(docname, linked_pages[page_url])
                link["refuri"] = page_uri + separator + fragment
                link["internal"] = True

    if is_notebook:
        for image, asset in notebook_images(doctree):
            image["uri"] = relative_uri(app.builder.get_target_uri(docname).partition("#")[0], asset)

        aliases = NOTEBOOK_SECTION_ALIASES.get(docname, {})
        for section in doctree.findall(nodes.section):
            for anchor in section["ids"][:]:
                if anchor in aliases:
                    section["ids"].extend(aliases[anchor])


def resolve_archive_links(app, tree, docname):
    if app.builder.name != "singlehtml" or app.config.language != "en":
        return

    # Sphinx inserts a document anchor for every inlined file except the root.
    tree.insert(0, nodes.target(ids=["document-" + docname]))
    parts = {part["docname"]: part for part in tree.findall(addnodes.start_of_file)}
    for page, part in parts.items():
        if "nbsphinx-link-target" in app.env.metadata.get(page, {}):
            resolve_notebook_links(app, part, page)

    sections = {
        (section.get("docname", docname), anchor): section
        for section in tree.findall(nodes.section) for anchor in section["ids"]
    }
    occurrences = Counter(anchor for _, anchor in sections)
    pages = {app.builder.get_target_uri(page): page for page in parts}
    for link in tree.findall(nodes.reference):
        uri = link.get("refuri", "")
        url = urlsplit(uri)
        if (not link.get("internal") and not url.scheme and not url.netloc
                and url.path.endswith(("/", ".html"))):
            source = next((s["docname"] for s in traverse_parent(link, nodes.section)
                           if "docname" in s), docname)
            path = url.path + "index" if url.path.endswith("/") else url.path[:-5]
            target = util.docname_join(source, path)
            if target in parts or target == docname:
                uri = app.builder.get_target_uri(target)
                if url.fragment:
                    uri += "#" + url.fragment
                link["refuri"] = uri
                link["internal"] = True

        page_uri, _, fragment = uri.rpartition("#")
        key = (pages.get(page_uri), fragment)
        if occurrences[fragment] > 1 and key in sections:
            # Sphinx drops the page from page#section URLs. Give repeated
            # headings a unique destination while keeping their existing IDs.
            section = sections[key]
            anchor = "document-" + key[0] + "--" + fragment
            if anchor not in section["ids"]:
                section["ids"].append(anchor)
            link["refuri"] = "#" + anchor



def copy_notebook_image_aliases(app, exception):
    """Keep published figure URLs when two notebook plots become one."""
    if exception is not None or app.builder.format != "html":
        return
    image_dir = Path(app.outdir) / app.builder.imagedir
    aliases = json.loads((Path(app.confdir) / "notebook_image_aliases.json").read_text(encoding="utf-8"))
    for old_name, current_name in aliases.items():
        current = image_dir / current_name
        if current.is_file():  # A partial build may omit this notebook.
            copyfile(current, image_dir / old_name)


def set_notebook_image_alt(app, doctree):
    if "nbsphinx-link-target" not in app.env.metadata[app.env.docname]:
        return

    link_path = Path(app.env.doc2path(app.env.docname))
    link = json.loads(link_path.read_text(encoding="utf-8"))
    notebook_path = link_path.parent / link["path"]
    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    descriptions = {}
    for cell in notebook["cells"]:
        for output in cell.get("outputs", []):
            metadata = output.get("metadata", {})
            if metadata.get("filename") and metadata.get("alt"):
                filename = metadata["filename"]
                descriptions[filename] = metadata["alt"]
                # nbconvert appends the MIME extension when the saved filename
                # names another representation (e.g. plot.png -> plot.png.svg).
                for mime, extension in (("image/png", ".png"), ("image/jpeg", ".jpg"),
                                        ("image/svg+xml", ".svg")):
                    if mime in output.get("data", {}) and not filename.endswith(extension):
                        descriptions[filename + extension] = metadata["alt"]

    # nbsphinx uses the saved output filename but does not pass through its alt text.
    for image in doctree.findall(nodes.image):
        filename = Path(image["uri"]).name
        if filename in descriptions:
            image["alt"] = descriptions[filename]


def set_tutorial_language(app, pagename, templatename, context, doctree):
    if app.builder.name == "singlehtml" and app.config.language == "en":
        # This builder does not write search.html or genindex.html.
        context["hasdoc"] = app.env.found_docs.__contains__
    catalog = json.loads((Path(__file__).parent / "notebook_descriptions.json").read_text(encoding="utf-8"))
    entry = catalog.get(pagename.removeprefix("tutorials/"))
    if entry:
        context["notebook_description"] = entry
    if not pagename.startswith("tutorials/"):
        return
    english = pagename.removesuffix("-ru")
    russian = english + "-ru"
    if not {english, russian} <= app.env.found_docs:
        return

    context["language"] = "ru" if pagename == russian else "en"
    if context["pageurl"]:
        context["tutorial_alternates"] = {
            language: urljoin(context["pageurl"], app.builder.get_relative_uri(pagename, page))
            for language, page in (("en", english), ("ru", russian))
        }


def resolve_404_links(app, doctree, docname):
    # sphinx-notfound-page handles the menu and images, but not body links.
    if docname == app.config.notfound_pagename and app.builder.format == "html":
        for link in doctree.findall(nodes.reference):
            if link.get("internal") and "refuri" in link:
                link["refuri"] = urljoin(app.config.notfound_urls_prefix, link["refuri"])


def setup(app):
    app.add_config_value("notebook_revision", "master", "html")
    app.connect("config-inited", configure_linked_notebook_reader, priority=800)
    app.connect("doctree-read", record_notebook_dependencies, priority=900)
    app.connect("doctree-read", set_notebook_image_alt, priority=900)
    app.connect("doctree-resolved", resolve_notebook_links)
    app.connect("doctree-resolved", resolve_archive_links)
    app.connect("html-page-context", set_tutorial_language)
    app.connect("build-finished", copy_notebook_image_aliases)
    if "notfound.extension" in app.extensions:
        app.connect("doctree-resolved", resolve_404_links)


master_doc = 'index'

# Add any paths that contain templates here, relative to this directory.
templates_path = ['_templates']

# List of patterns, relative to source directory, that match files and
# directories to ignore when looking for source files.
# This pattern also affects html_static_path and html_extra_path.
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store', 'Readme.rst', 'AGENTS.md']


# -- Options for HTML output -------------------------------------------------

# The theme to use for HTML and HTML Help pages.  See the documentation for
# a list of builtin themes.
#
html_theme = 'sphinx_rtd_theme'
html_baseurl = os.environ.get('READTHEDOCS_CANONICAL_URL', '')
if html_baseurl:
    # A hosted 404 can be served at any URL. Local HTML uses relative links.
    extensions.append("notfound.extension")

# Add any paths that contain custom static files (such as style sheets) here,
# relative to this directory. They are copied after the builtin static files,
# so a file named "default.css" will overwrite the builtin "default.css".
html_static_path = ['_static']
html_css_files = [
    'css/custom.css',
]
html_js_files = [
    'https://buttons.github.io/buttons.js',
    ('js/external-links.js', {'defer': 'defer'}),
]
html_logo = "./_static/sklift-logo.png"

# Removing the view source link
html_show_sourcelink = False

html_theme_options = {
    'navigation_depth': 3,
}

if (
    os.environ.get('READTHEDOCS_PROJECT') == 'scikit-uplift'
    and os.environ.get('READTHEDOCS_VERSION_TYPE') in ('branch', 'tag')
):
    html_theme_options['analytics_id'] = 'G-FGKE2YFGYT'
    html_js_files.append(('js/notebook-links.js', {'defer': 'defer'}))

trim_footnote_reference_space = True
