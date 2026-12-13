import os
import sys
import datetime
import json
from importlib import import_module
from shutil import copyfile
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from docutils import nodes
from sphinx.directives.other import TocTree
from sphinx.errors import ConfigError
from sphinx.util import docname_join, url_re
from sphinx.util.nodes import explicit_title_re
from sphinx.util.osutil import relative_uri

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

locale_dirs = ['locale']
gettext_compact = False
if os.environ.get('READTHEDOCS_LANGUAGE') == 'zh-cn':
    language = 'zh_CN'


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
    if is_notebook:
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
        elif is_notebook:
            page_url, separator, fragment = uri.partition("#")
            if page_url in linked_pages:
                page_uri = app.builder.get_relative_uri(docname, linked_pages[page_url])
                link["refuri"] = page_uri + separator + fragment
                link["internal"] = True

    if is_notebook:
        for image, asset in notebook_images(doctree):
            image["uri"] = relative_uri(app.builder.get_target_uri(docname), asset)

        aliases = NOTEBOOK_SECTION_ALIASES.get(docname, {})
        for section in doctree.findall(nodes.section):
            for anchor in section["ids"][:]:
                if anchor in aliases:
                    section["ids"].extend(aliases[anchor])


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

    # Use the link actually parsed for this language.
    notebook_path = Path(app.srcdir).parent / app.env.metadata[app.env.docname]["nbsphinx-link-target"]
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
    catalog = json.loads((Path(__file__).parent / "notebook_descriptions.json").read_text(encoding="utf-8"))
    entry = catalog.get(pagename.removeprefix("tutorials/"))
    if entry:
        context["notebook_description"] = entry
    if not pagename.startswith("tutorials/"):
        return
    if app.config.language == 'zh_CN' and pagename in app.config.chinese_tutorials:
        context["notebook_description"] = app.config.chinese_tutorials[pagename]["description"]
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


# Only list reviewed pages. Sphinx silently falls back to English for missing
# catalog entries, which would otherwise publish untranslated pages and search hits.
CHINESE_PAGES = [
    'index',
    '404',
    'install',
    'quick_start',
    'contributing',
    'hall_of_fame',
    'user_guide/index',
    'user_guide/introduction/index',
    'user_guide/introduction/comparison',
    'user_guide/introduction/cate',
    'user_guide/introduction/data_collection',
    'user_guide/introduction/clients',
    'user_guide/datasets/index',
    'user_guide/models/index',
    'user_guide/models/classification',
    'user_guide/models/solo_model',
    'user_guide/models/revert_label',
    'user_guide/models/transformed_outcome',
    'user_guide/models/two_models',
    'user_guide/metrics/index',
]

# Keep the original docnames but expose only reviewed Chinese downloads.
TUTORIAL_REGISTRY = 'locale/zh_CN/tutorials.json'


def load_chinese_tutorials(app):
    items = json.loads(Path(app.srcdir, TUTORIAL_REGISTRY).read_text(encoding='utf-8'))
    result = {}
    for slug, item in items.items():
        name = 'tutorials/' + slug
        target = item['file']
        link = Path(app.srcdir, name + '.nblink')
        if slug.endswith('-ru') or Path(slug).name != slug or not link.is_file():
            raise ConfigError(f'Invalid Chinese tutorial: {name}')
        source = json.loads(link.read_text(encoding='utf-8'))['path']
        if (target != Path(source).stem.removesuffix('_EN') + '_ZH.ipynb'
                or not Path(app.srcdir, '..', 'notebooks', target).is_file()):
            raise ConfigError(f'Invalid Chinese tutorial: {name} -> {target}')
        result[name] = item
    return result


PUBLIC_DOCS = "https://www.uplift-modeling.com/"
ENGLISH_DOCS = PUBLIC_DOCS + "en/latest/"


def configure_editions(app, config):
    """Only expose public language pairs explicitly verified by a maintainer."""
    on_rtd = os.environ.get("READTHEDOCS") == "True" or bool(os.environ.get("READTHEDOCS_PROJECT"))
    config.paired_preview = not on_rtd and (
        not config.html_baseurl or os.environ.get("SKLIFT_PAIRED_PREVIEW") == "1"
    )
    version = os.environ.get("READTHEDOCS_VERSION", "")
    verified = os.environ.get("SKLIFT_PAIRED_VERSIONS", "").split()
    if version in verified and os.environ.get("READTHEDOCS_VERSION_TYPE") != "external":
        config.paired_version = version


def add_language_switcher(app, pagename, templatename, context, doctree):
    """Link sibling builds at <language>/<version>/, including local previews."""
    if app.builder.name != "html":
        return
    locale = "zh-cn" if app.config.language == "zh_CN" else "en"
    base = urlsplit(app.config.html_baseurl).path.rstrip("/") + "/"
    if f"/{locale}/" not in base:
        base = f"/{locale}/latest/"
    page = pagename.removesuffix("-ru") if pagename.startswith("tutorials/") else pagename
    translated = (page in CHINESE_PAGES or page in ("search", "tutorials")
                  or page in app.config.chinese_tutorials)
    current = base + app.builder.get_target_uri(pagename)

    def edition_link(lang, target):
        if not app.config.paired_preview:
            version = app.config.paired_version or "latest"
            return f"{PUBLIC_DOCS}{lang}/{version}/" + app.builder.get_target_uri(target)
        path = base.replace(f"/{locale}/", f"/{lang}/", 1) + app.builder.get_target_uri(target)
        # Hosted error pages can be served at arbitrary depths. Other links
        # stay relative so paired builds also work in an extracted archive.
        if page == "404" and app.config.html_baseurl:
            return path
        return relative_uri(current.lstrip("/"), path.lstrip("/"))

    if locale == "zh-cn":
        context["english_references"] = {
            "API 参考（英文）": edition_link("en", "api/index"),
            "版本历史（英文）": edition_link("en", "changelog"),
        }
    if not (app.config.paired_preview or app.config.paired_version):
        return

    links = {}
    for lang in ("en", "zh-cn"):
        target = page if translated or lang == "en" else "index"
        links[lang] = edition_link(lang, "index" if page == "404" else target)
    context["language_links"] = links
    context["chinese_home"] = not translated or page == "404"


def read_chinese_tutorial(app, docname, source):
    lessons = app.config.chinese_tutorials
    if docname == 'tutorials':
        lines = ['实战教程', '========', '',
                 '每篇教程都附有完整的代码和运行结果。下载中文笔记本后，可以在 Jupyter 中运行。', '']
        sections = {}
        for name, item in lessons.items():
            sections.setdefault(item['section'], []).append(f"   {item['title']} <{name}>")
        for section, links in sections.items():
            lines.extend(['.. toctree::', f'   :caption: {section}', '   :maxdepth: 1', '', *links, ''])
        source[0] = '\n'.join(lines)
    elif docname in lessons:
        source[0] = json.dumps({'path': '../../notebooks/' + lessons[docname]['file']})


class TranslatedTocTree(TocTree):
    """Omit untranslated entries before Sphinx checks the toctree targets."""

    def parse_content(self, toctree):
        def included(entry):
            explicit = explicit_title_re.match(entry)
            target = explicit.group(2) if explicit else entry
            if target == 'self' or url_re.match(target):
                return True
            target = self.env.path2doc(target) or target
            doc = docname_join(self.env.docname, target)
            # Leave broken links to Sphinx's normal warning machinery.
            return doc in self.env.found_docs or not Path(self.env.doc2path(doc)).is_file()

        self.content = [entry for entry in self.content if included(entry)]
        return super().parse_content(toctree)


def link_to_original(app, env, node, contnode):
    """Resolve only known targets omitted from the translated tree."""
    target = node['reftarget']
    fragment = ''
    if node['reftype'] == 'doc':
        page = docname_join(node['refdoc'], target)
    elif node['refdomain'] == 'py' and node['reftype'] in ('class', 'func'):
        # Autodoc's anchors include the defining module, unlike public imports.
        name = target.rsplit('.', 1)[-1]
        for section in ('models', 'metrics', 'viz'):
            module = import_module('sklift.' + section)
            if name in module.__all__:
                page = f'api/{section}/{name}'
                fragment = f'#{getattr(module, name).__module__}.{name}'
                break
        else:
            return None
    else:
        return None
    if page in env.found_docs or not Path(env.doc2path(page)).is_file():
        return None
    url = urljoin(ENGLISH_DOCS, page + '.html' + fragment)
    return nodes.reference('', '', contnode, refuri=url)


def localize_original_links(app, doctree, docname):
    """Keep the requested version, including for existing absolute links."""
    base = app.config.html_baseurl.rstrip('/') + '/'
    if app.config.paired_preview and '/zh-cn/' in base:
        english = base.replace('/zh-cn/', '/en/', 1)
    else:
        english = PUBLIC_DOCS + 'en/' + (app.config.paired_version or 'latest') + '/'
    for link in doctree.findall(nodes.reference):
        uri = link.get('refuri', '')
        if uri.startswith(ENGLISH_DOCS) and link.astext() != uri:
            page = uri.removeprefix(ENGLISH_DOCS)
        elif uri.startswith('../') and uri.endswith('.html'):
            # The dataset catalog also contains plain relative HTML links.
            page = docname_join(docname, uri)
            if page.removesuffix('.html') in app.env.found_docs:
                continue
        else:
            continue
        if page.startswith('tutorials/'):
            lesson = page.partition('#')[0].removesuffix('.html').removesuffix('-ru')
            if lesson not in app.config.chinese_tutorials:
                # A partial catalog must not send readers to an unreviewed notebook.
                link.replace_self(nodes.Text(link.astext()))
                continue
        link['refuri'] = urljoin(english, page)
        if '英文' not in link.astext() and '俄文' not in link.astext():
            link += nodes.Text('（俄文）' if page.endswith('-ru.html') else '（英文）')


def prepare_chinese_page(app, doctree):
    # Sphinx tracks each page's own catalog but not these shared inputs.
    app.env.note_dependency('locale/zh_CN/LC_MESSAGES/sphinx.po')
    app.env.note_dependency('locale/zh_CN/search.txt')
    app.env.note_dependency(TUTORIAL_REGISTRY)
    # Sphinx 5 ignores explicit .. title:: directives in gettext catalogs.
    # Set it before the title collector populates both HTML and search results.
    if app.env.docname == 'user_guide/datasets/index':
        doctree['title'] = '用于 Python 增量建模的数据集'


def check_chinese_catalogs(app):
    if app.builder.format == 'html':
        root = Path(app.srcdir, 'locale', 'zh_CN', 'LC_MESSAGES')
        for name in ['sphinx', *CHINESE_PAGES]:
            catalog = root / (name + '.po')
            if not catalog.is_file():
                raise ConfigError(f'Missing Chinese translation catalog: {catalog}')


def configure_chinese_docs(app, config):
    if config.language.lower() == 'zh-cn':
        raise ConfigError('Use -D language=zh_CN for the Sphinx translation catalogs.')
    config.chinese_tutorials = load_chinese_tutorials(app)
    if config.language == 'zh_CN':
        config.include_patterns = [page + ('.md' if page == 'contributing' else '.rst')
                                   for page in CHINESE_PAGES]
        config.include_patterns.append('tutorials.rst')
        config.include_patterns.extend(name + '.nblink' for name in config.chinese_tutorials)
        config.nbsphinx_epilog = ''
        config.nbsphinx_prolog = """
{% set notebook = env.metadata[env.docname]['nbsphinx-link-target'].as_posix() %}
.. only:: html

    :download:`下载中文笔记本（.ipynb） <../../{{ notebook }}>`，在 Jupyter 中打开并运行全部单元格。
"""
        config.html_copy_source = False  # The .rst sources are in English.
        config.html_use_index = False  # The API entries are in the English edition.
        config.html_search_options = {'dict': str(Path(app.srcdir, 'locale/zh_CN/search.txt'))}
        if 'notfound.extension' in app.extensions and config.notfound_urls_prefix:
            # The 404 sidebar concatenates the version prefix and page name.
            config.notfound_urls_prefix = config.notfound_urls_prefix.rstrip('/') + '/'
        app.add_directive('toctree', TranslatedTocTree, override=True)
        app.connect('source-read', read_chinese_tutorial)
        app.connect('builder-inited', check_chinese_catalogs)
        app.connect('doctree-read', prepare_chinese_page, priority=400)
        app.connect('missing-reference', link_to_original)
        app.connect('doctree-resolved', localize_original_links)


def setup(app):
    app.add_config_value("paired_preview", False, "html")
    app.add_config_value("paired_version", "", "html")
    app.connect("config-inited", configure_editions)
    app.add_config_value("notebook_revision", "master", "html")
    app.add_config_value("chinese_tutorials", {}, "env")
    app.connect("config-inited", configure_chinese_docs)
    app.connect("config-inited", configure_linked_notebook_reader, priority=800)
    app.connect("doctree-read", record_notebook_dependencies, priority=900)
    app.connect("doctree-read", set_notebook_image_alt, priority=900)
    app.connect("doctree-resolved", resolve_notebook_links)
    app.connect("html-page-context", set_tutorial_language)
    app.connect("html-page-context", add_language_switcher)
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
