import os
import sys
import datetime
import json
import re
from base64 import b64encode
from importlib import import_module
from shutil import copyfile
from collections import Counter
from functools import partial
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from docutils import nodes
from sphinx.directives.other import TocTree
from sphinx.errors import ConfigError
from sphinx.util import docname_join, url_re
from sphinx.util.nodes import explicit_title_re
from sphinx.util.osutil import relative_uri
from sphinx import addnodes, util
from sphinx.util.nodes import traverse_parent
from sphinx.writers.html5 import HTML5Translator

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "_ext")))
from sklift import __version__
from docs._ext.dev_docs import dev_home, is_dev_build, remove_dev_downloads, set_dev_context
from docs._ext.page_sitemaps import ORIGIN, latest_base, translated_documents, write_sitemap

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
dev_docs = is_dev_build(os.environ)

locale_dirs = ['locale']
gettext_compact = False
if os.environ.get('READTHEDOCS_LANGUAGE') == 'zh-cn':
    language = 'zh_CN'


# -- General configuration ---------------------------------------------------

# Add any Sphinx extension module names here, as strings. They can be
# extensions coming with Sphinx (named 'sphinx.ext.*') or your custom
# ones.
extensions = [
    "carousel",
    "guide_components",
    "guide_references",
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
# A downloaded notebook cannot link to its own revision or assume its translation is beside it.
nbsphinx_prolog = """
{% if env.docname in ('tutorials/hillstrom-campaign', 'tutorials/multi-treatment-uplift', 'tutorials/r-learner-weights') %}
{% set zh = env.config.language == 'zh_CN' %}
{% if env.docname == 'tutorials/hillstrom-campaign' %}
.. title:: {{ '用 Python 做增量建模：Hillstrom 邮件营销案例' if zh else 'Uplift modeling in Python: a Hillstrom case study' }}

{% endif %}
{% set zh_file = env.config.chinese_tutorials[env.docname]['file'] %}
{% set en_file = zh_file.replace('_ZH.ipynb', '.ipynb') %}
{% set translation = en_file if zh else zh_file %}
{% set label = 'English' if zh else '简体中文' %}
.. only:: html

{% if env.config.notebook_revision %}
{% set root = 'https://github.com/maks-sh/scikit-uplift/blob/' ~ env.config.notebook_revision ~ '/notebooks/' %}
    `GitHub <{{ root }}{{ zh_file if zh else en_file }}>`__ ·
    `{{ label }} <{{ root }}{{ translation }}>`__
{% else %}
    :download:`{{ label }} (.ipynb) <../../notebooks/{{ translation }}>`
{% endif %}
{% endif %}
"""
nbsphinx_epilog = """
{% set notebook = env.metadata[env.docname]['nbsphinx-link-target'].as_posix() %}
.. only:: html

    :download:`Download notebook <../../{{ notebook }}>`{% if env.config.notebook_revision %} ·
    `Open in Colab <https://colab.research.google.com/github/maks-sh/scikit-uplift/blob/{{ env.config.notebook_revision }}/{{ notebook }}>`__{% endif %}
"""
# A local build may contain notebooks that have never been pushed to GitHub.
notebook_revision = os.environ.get("READTHEDOCS_GIT_COMMIT_HASH") or ""

# Keep links to sections published under earlier notebook headings.
NOTEBOOK_SECTION_ALIASES = {
    "tutorials/retailhero-uplift-models": {
        "短信该发给谁？用-X5-RetailHero-数据比较九种模型方案": ("短信该发给谁？用-X5-RetailHero-数据比较五种增量模型",),
    },
    "tutorials/compare-uplift-models-with-qini": {
        "Try-different-values-of-k": ("Uplift@k-for-ClassTransformation", "Uplift@k-for-TwoModels"),
    },
    "tutorials/criteo-uplift-data-analysis": {
        "Criteo-uplift-modeling-with-LightGBM-and-a-Qini-curve": (
            "Explore-the-Criteo-advertising-data",
            "Criteo-Uplift-Prediction-Dataset-in-Python",
        ),
        "How-to-load-the-Criteo-dataset-in-Python": ("Load-the-data",),
        "What-is-the-difference-between-treatment-and-exposure?": (
            "What-changes-when-customers-are-grouped-by-ad-exposure?",
        ),
        "How-to-train-an-uplift-model-with-LightGBM": ("Train-a-first-uplift-model",),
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
    "tutorials/uplift-metrics": {
        "Compare-visit-rates-across-the-full-sample": ("Find-the-weighted-average-uplift",),
        "比较整个验证集的到店率": ("计算加权平均增量",),
    },
    "tutorials/uplift-model-shap-values": {
        "SHAP-values-for-a-T-learner-(TLearner)": ("SHAP-values-for-a-T-learner-(TwoModels)",),
        "拆解-T-learner（TLearner）的-SHAP-值": ("拆解-T-learner（TwoModels）的-SHAP-值",),
    },
    "tutorials/uplift-model-shap-values-ru": {
        "SHAP-для-двух-независимых-моделей-(TLearner)": ("SHAP-для-двух-независимых-моделей-(TwoModels)",),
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

    # Preserve links embedded in existing notebooks on an unversioned build.
    revision = app.config.notebook_revision or "master"
    for link in doctree.findall(nodes.reference):
        uri = link.get("refuri", "")
        source_links = (
            ("https://github.com/maks-sh/scikit-uplift/blob/", "GitHub"),
        )
        source_link = next((prefix for prefix, label in source_links
                            if link.astext() == label and uri.startswith(prefix + "master/notebooks/")), None)
        if source_link:
            path = uri.removeprefix(source_link + "master/")
            link["refuri"] = f"{source_link}{revision}/{path}"
        elif uri.startswith(colab + "master/notebooks/"):
            path = uri.removeprefix(colab + "master/")
            link["refuri"] = f"{colab}{revision}/{path}"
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


def set_campaign_diagrams(app, pagename, templatename, context, doctree):
    if doctree is not None:
        context['has_campaign_diagrams'] = any(
            'campaign-flow' in node['classes'] for node in doctree.findall(nodes.container)
        )


def set_release_metadata(app, pagename, templatename, context, doctree):
    context["latest_docs"] = bool(latest_base(app))
    # Sphinx generates indexes without a doctree. Include them on stable,
    # but keep error and search pages tied to the version the reader opened.
    if app.builder.name != "html" or not context["pageurl"] or pagename in {"404", "search", "opensearch"}:
        return
    base = urlsplit(app.config.html_baseurl)
    if base.scheme != "https" or base.netloc != "www.uplift-modeling.com":
        return
    release = re.fullmatch(r"/(en|zh-cn)/(stable|v\d+\.\d+\.\d+)/?", base.path)
    if not release:
        return

    # stable follows the current release. On frozen tags, keep version-specific
    # references (API, installation and release notes) independently addressable.
    language, version = release.groups()
    shared = pagename in {"index", "quick_start", "tutorials"} or pagename.startswith(("user_guide/", "tutorials/"))
    if version == "stable" or shared:
        context["pageurl"] = urljoin(context["pageurl"], f"/{language}/latest/{app.builder.get_target_uri(pagename)}")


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
    if app.config.language == 'zh_CN' and pagename in app.config.chinese_tutorials:
        context["notebook_description"] = app.config.chinese_tutorials[pagename]["description"]
        return
    english = pagename.removesuffix("-ru")
    russian = english + "-ru"
    if not {english, russian} <= app.env.found_docs:
        return

    context["language"] = "ru" if pagename == russian else "en"
    context["has_russian_tutorial"] = True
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
    'api/index',
    'migration',
    'contributing',
    'papers_in_practice',
    'hall_of_fame',
    'user_guide/index',
    'user_guide/references',
    'user_guide/introduction/index',
    'user_guide/introduction/comparison',
    'user_guide/introduction/cate',
    'user_guide/introduction/data_collection',
    'user_guide/introduction/clients',
    'user_guide/introduction/evaluating-uplift-models',
    'user_guide/datasets/index',
    'user_guide/models/index',
    'user_guide/models/solo_model',
    'user_guide/models/revert_label',
    'user_guide/models/transformed_outcome',
    'user_guide/models/two_models',
    'user_guide/models/r_learner',
    'user_guide/models/dr_learner',
    'user_guide/models/x_learner',
    'user_guide/metrics/qini-curve',
    'user_guide/metrics/index',
    'user_guide/metrics/uplift-at-k',
    'user_guide/metrics/uplift-by-percentile',
    'user_guide/metrics/cumulative-gain-curve',
    'user_guide/metrics/rate',
    'user_guide/metrics/uplift-calibration',
    'user_guide/metrics/choosing-an-uplift-metric',
    'user_guide/policies/index',
    'user_guide/policies/choosing-a-treatment',
    'user_guide/metrics/policy',
    'user_guide/metrics/uplift-curve',
    'user_guide/metrics/budget',
    'user_guide/metrics/validation',
    'user_guide/policies/ab_test',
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


ENGLISH_DOCS = f"{ORIGIN}/en/latest/"


def read_chinese_tutorial(app, docname, source):
    lessons = app.config.chinese_tutorials
    if docname == 'tutorials':
        lines = ['实战教程', '========', '',
                 '.. meta::',
                 '   :description: 通过 Python 笔记本学习如何用真实实验数据比较增量模型、选择触达对象并评估干预策略。', '',
                 '每篇教程都附有完整的代码和运行结果。下载中文笔记本后，可以在 Jupyter 中运行。', '']
        sections = {}
        for name, item in lessons.items():
            sections.setdefault(item['section'], []).append(f"   {item['title']} <{name}>")
        for section, links in sections.items():
            lines.extend(['.. toctree::', f'   :caption: {section}', '   :maxdepth: 1', '', *links, ''])
        source[0] = '\n'.join(lines)
    elif docname in lessons:
        source[0] = json.dumps({'path': '../../notebooks/' + lessons[docname]['file']})


class DevHTMLTranslator(HTML5Translator):
    """Keep the original download button and filename without a public file URL."""

    def visit_download_reference(self, node):
        if "filename" not in node:
            return super().visit_download_reference(node)
        _, source = self.builder.env.relfn2path(node["reftarget"], self.builder.current_docname)
        path = Path(source)
        data = b64encode(path.read_bytes()).decode("ascii")
        attrs = {"class": "reference download internal", "download": path.name,
                 "href": "data:application/octet-stream;base64," + data}
        # Retain Sphinx's directory ID so the live check can probe the removed copy
        # from this build without publishing a link or guessing the release filename.
        if path.suffix == ".ipynb":
            attrs["data-sphinx-dir"] = Path(node["filename"]).parent.name
        self.body.append(self.starttag(node, "a", "", **attrs))
        self.context.append("</a>")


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


def fix_chinese_archive_years(app, doctree, docname):
    if app.builder.name != 'singlehtml':
        return
    # Numeric headings get page-local IDs such as id2. Other chapters
    # already use those IDs when Sphinx combines the pages.
    for hall in doctree.findall(nodes.section):
        if 'hall-of-fame' not in hall['ids']:
            continue
        years = {}
        for section in hall.findall(nodes.section):
            title = section[0].astext()
            if title.isdigit() and len(title) == 4:
                anchor = 'hall-of-fame-' + title
                years[section['ids'][0]] = anchor
                section['ids'][0] = anchor
        for link in hall.findall(nodes.reference):
            if link.get('refid') in years:
                link['refid'] = years[link['refid']]


def chinese_archive_context(app, pagename, templatename, context, doctree):
    if app.builder.name == 'singlehtml':
        # The archive contains no separate search page.
        context['hasdoc'] = app.env.found_docs.__contains__


def localize_original_links(app, doctree, docname):
    """Label references to the original English and Russian pages."""
    destination = dev_home(app, "en") if dev_docs else ENGLISH_DOCS
    for link in doctree.findall(nodes.reference):
        uri = link.get('refuri', '')
        if app.builder.name == 'singlehtml' and 'source_doc' in link:
            target = docname_join(link['source_doc'], uri.removesuffix('.html'))
            if target in app.env.found_docs:
                link['refuri'] = app.builder.get_target_uri(target)
                continue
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
        link['refuri'] = urljoin(destination, page)
        if '英文' not in link.astext() and '俄文' not in link.astext():
            link += nodes.Text('（俄文）' if page.endswith('-ru.html') else '（英文）')


def prepare_chinese_page(app, doctree):
    # RTD reuses HTML doctrees for singlehtml. Remember the source page
    # before Sphinx joins the documents, but defer URL generation.
    for link in doctree.findall(nodes.reference):
        uri = link.get('refuri', '')
        if uri.endswith('.html') and not url_re.match(uri):
            link['source_doc'] = app.env.docname

    # Sphinx tracks each page's own catalog but not these shared inputs.
    app.env.note_dependency('locale/zh_CN/LC_MESSAGES/sphinx.po')
    app.env.note_dependency('locale/zh_CN/search.txt')
    app.env.note_dependency(TUTORIAL_REGISTRY)
    # Sphinx 5 ignores explicit .. title:: directives in gettext catalogs.
    # Set it before the title collector populates both HTML and search results.
    titles = {
        'user_guide/datasets/index': '用于 Python 增量建模的数据集',
        'user_guide/models/index': '用 Python 实现增量建模方法',
    }
    if app.env.docname in titles:
        doctree['title'] = titles[app.env.docname]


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
    config.html_theme_options['search_bar_text'] = '搜索文档' if config.language == 'zh_CN' else 'Search the docs'
    config.chinese_tutorials = load_chinese_tutorials(app)
    # Include the reviewed paths in the standalone script used on frozen releases.
    translated = translated_documents(app.srcdir, CHINESE_PAGES, config.chinese_tutorials)
    config.html_context["translated_paths"] = sorted(name + ".html" for name in translated)
    if config.language == 'zh_CN':
        config.include_patterns = [page + ('.md' if page == 'contributing' else '.rst')
                                   for page in CHINESE_PAGES]
        config.include_patterns.append('tutorials.rst')
        config.include_patterns.extend(name + '.nblink' for name in config.chinese_tutorials)
        config.nbsphinx_epilog = ''
        config.nbsphinx_prolog += """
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
        app.connect('doctree-resolved', fix_chinese_archive_years)
        app.connect('html-page-context', chinese_archive_context)


def keep_chapters_in_menu(app, doctree):
    if app.env.docname not in ('user_guide/models/index', 'user_guide/metrics/index', 'user_guide/policies/index'):
        return
    # Sphinx nests the chapter list under the last H2 (References). Keep only
    # the chapter links in the navigation, leaving the page headings intact.
    toc = app.env.tocs[app.env.docname]
    sections = next(toc.findall(nodes.bullet_list, include_self=False), None)
    if sections is not None:
        sections[:] = list(sections.findall(addnodes.toctree))


guide_metadata = json.loads(
    (Path(__file__).parent / "_ext" / "guide_metadata.json").read_text(encoding="utf-8")
)


def set_guide_metadata(app, pagename, templatename, context, doctree):
    if not pagename.startswith("user_guide/") or app.builder.name != "html":
        return
    language = (app.config.language or "en").lower().replace("_", "-")
    entry = guide_metadata.get(language, {}).get(pagename[len("user_guide/"):])
    if entry:
        context["guide_title"], context["guide_description"] = entry
        context["metatags"] = re.sub(
            r'<meta\b[^>]*name="description"[^>]*>', '', context.get("metatags", ""), flags=re.I
        )


def configure_root_files(app):
    # RTD serves both files at the domain root from the English default version.
    if (latest_base(app) == f'{ORIGIN}/en/latest/'
            and os.getenv('READTHEDOCS_PROJECT', 'scikit-uplift') == 'scikit-uplift'
            and os.getenv('READTHEDOCS_LANGUAGE', 'en') == 'en'):
        app.config.html_extra_path = ['_extra/robots.txt', '_extra/llms.txt']


def setup(app):
    app.connect("builder-inited", configure_root_files)
    app.connect("html-page-context", set_guide_metadata)
    app.add_config_value("notebook_revision", "", "env")
    app.add_config_value("chinese_tutorials", {}, "env")
    app.connect("config-inited", configure_chinese_docs)
    app.connect("config-inited", configure_linked_notebook_reader, priority=800)
    app.connect("doctree-read", keep_chapters_in_menu, priority=900)
    app.connect("doctree-read", record_notebook_dependencies, priority=900)
    app.connect("doctree-read", set_notebook_image_alt, priority=900)
    app.connect("doctree-resolved", resolve_notebook_links)
    app.connect("doctree-resolved", resolve_archive_links)
    app.connect("html-page-context", set_campaign_diagrams)
    # Build hreflang links from the canonical page URL.
    app.connect("html-page-context", set_release_metadata, priority=400)
    if dev_docs:
        app.set_translator("html", DevHTMLTranslator)
        app.connect("html-page-context", set_dev_context, priority=450)
        app.connect("build-finished", remove_dev_downloads)
    app.connect("html-page-context", set_tutorial_language)
    app.connect("build-finished", copy_notebook_image_aliases)
    app.connect("build-finished", partial(write_sitemap, chinese_pages=CHINESE_PAGES))
    if "notfound.extension" in app.extensions:
        app.connect("doctree-resolved", resolve_404_links)


master_doc = 'index'

# Add any paths that contain templates here, relative to this directory.
templates_path = ['_templates']

# List of patterns, relative to source directory, that match files and
# directories to ignore when looking for source files.
# This pattern also affects html_static_path and html_extra_path.
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store', 'Readme.rst', 'AGENTS.md', 'maintenance/**']


# -- Options for HTML output -------------------------------------------------

# The theme to use for HTML and HTML Help pages.  See the documentation for
# a list of builtin themes.
#
html_theme = 'pydata_sphinx_theme'
extensions.append('docs._ext.presentation')
html_baseurl = os.environ.get('READTHEDOCS_CANONICAL_URL', '')
if html_baseurl:
    # A hosted 404 can be served at any URL. Local HTML uses relative links.
    extensions.append("notfound.extension")

# Add any paths that contain custom static files (such as style sheets) here,
# relative to this directory. They are copied after the builtin static files,
# so a file named "default.css" will overwrite the builtin "default.css".
html_static_path = ['_static']
html_css_files = ['study.css', 'home.css']
if dev_docs:
    html_copy_source = False
    html_css_files.append('css/dev-notice.css')
html_js_files = [(name, {'defer': 'defer'}) for name in
                 ('js/external-links.js', 'js/version-menu.js', 'study.js', 'home.js')]
html_show_sourcelink = False
html_context = {
    'default_mode': 'auto',
    'edition_version': (os.environ.get('READTHEDOCS_VERSION')
                        or urlsplit(html_baseurl).path.rstrip('/').split('/')[-1] or 'latest'),
}
html_theme_options = dict(
    navigation_depth=4, navbar_start=[], navbar_center=[], navbar_end=[],
    navbar_persistent=[], primary_sidebar_end=[], footer_start=['copyright'],
    footer_end=[], secondary_sidebar_items=['guide-toc'],
    article_header_start=['reader-breadcrumbs'],
)
html_sidebars = {'index': [], 'tutorials': [], 'user_guide/index': [],
                 'api/index': [], 'papers_in_practice': [], '**': ['sidebar-nav-bs']}

if (
    not dev_docs
    and os.environ.get('READTHEDOCS_PROJECT') in ('scikit-uplift', 'scikit-uplift-zh-cn')
    and os.environ.get('READTHEDOCS_VERSION_TYPE') in ('branch', 'tag')
):
    html_theme_options['analytics'] = {'google_analytics_id': 'G-FGKE2YFGYT'}
    html_context['theme_analytics_id'] = 'G-FGKE2YFGYT'
    html_js_files.append(('js/notebook-links.js', {'defer': 'defer'}))

trim_footnote_reference_space = True
