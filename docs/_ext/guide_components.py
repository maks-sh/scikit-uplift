"""Render translated guide containers after gettext and cross-reference resolution."""

from collections import Counter, defaultdict

from docutils import nodes
from sphinx import addnodes
from sphinx.errors import ExtensionError


class GuideDetails(nodes.container):
    pass


class GuideSummary(nodes.container):
    pass


def prepare_details(app, doctree, docname):
    if app.builder.format != "html":
        return
    for block in list(doctree.findall(nodes.container)):
        if "guide-details" not in block["classes"]:
            continue
        if len(block) < 2 or not isinstance(block[0], nodes.paragraph):
            raise ExtensionError(f"{docname}: guide-details needs a summary paragraph and body")
        summary = GuideSummary("", *block[0].children)
        block.replace_self(GuideDetails("", summary, *block.children[1:], **block.attributes))


def _document_elements(node, docname):
    # singlehtml nests the included documents, so retain the enclosing page
    # when returning from a child toctree.
    if isinstance(node, addnodes.start_of_file):
        docname = node["docname"]
    yield docname, node
    for child in node.children:
        if isinstance(child, nodes.Element):
            yield from _document_elements(child, docname)


def scope_archive_fragments(app, doctree, docname):
    """Disambiguate repeated guide IDs before singlehtml drops the document part of links."""
    if app.builder.name != "singlehtml":
        return
    counts = Counter(key for node in doctree.findall(nodes.Element) for key in node["ids"])
    aliases = defaultdict(dict)
    links = {}
    for page, node in _document_elements(doctree, docname):
        if not page.startswith("user_guide/"):
            continue
        for i, key in enumerate(node["ids"]):
            if counts[key] > 1:
                scoped = f"{page.replace('/', '-')}--{key}"
                node["ids"][i] = scoped
                aliases[page][key] = scoped
                links[app.builder.get_target_uri(page) + "#" + key] = "#" + scoped

    # Local references carry a refid. Cross-document links still have both
    # fragments, e.g. index.html#document-user_guide/models/index#references.
    for page, node in _document_elements(doctree, docname):
        local = aliases.get(page, {})
        if node.get("refid") in local:
            node["refid"] = local[node["refid"]]
        if node.get("backrefs"):
            node["backrefs"] = [local.get(key, key) for key in node["backrefs"]]
        uri = node.get("refuri", "")
        if uri in links:
            node["refuri"] = links[uri]
        elif uri.startswith("#") and uri[1:] in local:
            node["refuri"] = "#" + local[uri[1:]]


def preserve_model_fragments(app, doctree, docname):
    """Restore page-local fragments shared by several model chapters."""
    if app.builder.name != "html" or not docname.startswith("user_guide/models/"):
        return
    prefix = docname.rsplit("/", 1)[-1].replace("_", "-") + "-"
    aliases = {"examples", "when-to-use", "putting-it-all-together", "how-it-works",
               "predicting-uplift", "id1", "id2", "multiple-treatments", "four-customer-types"}
    existing = {key for node in doctree.findall(nodes.Element) for key in node["ids"]}
    for node in doctree.findall(nodes.Element):
        if "python-examples" in node["ids"] and "examples" not in existing:
            node["ids"].append("examples")
            existing.add("examples")
        for key in list(node["ids"]):
            alias = key.removeprefix(prefix)
            if alias in aliases and alias not in existing:
                node["ids"].append(alias)
                existing.add(alias)


# Preserve bookmarks from the former single-page metrics chapter. Values
# without a fragment keep the old fragment on the destination page.
METRIC_BOOKMARKS = {
    "uplift-at-k": "uplift-at-k",
    "uplift-k": "uplift-at-k",
    "uplift-by-percentile": "uplift-by-percentile",
    "id1": "uplift-by-percentile",
    "id2": "/migration#migrate-from-weighted-average-uplift",
    "id4": "uplift-by-percentile",
    "weighted-average-uplift": "/migration#migrate-from-weighted-average-uplift",
    "continuous-outcomes-and-counts": "uplift-by-percentile",
    "continuous-outcome-metrics": "uplift-by-percentile",
    "area-under-uplift-curve": "uplift-curve",
    "uplift-auc": "uplift-curve",
    "area-under-qini-curve": "qini-curve",
    "qini-auc": "qini-curve",
    "cumulative-gain": "cumulative-gain-curve",
    "cumulative-gain-by-audience-size": "cumulative-gain-curve",
    "hillstrom-spend-ranking": "cumulative-gain-curve",
    "comparing-two-rankings": "rate",
    "rank-average-treatment-effect": "rate",
    "plotting-uplift-calibration": "uplift-calibration",
    "uplift-calibration-plot": "uplift-calibration",
    "uplift-calibration-bands": "uplift-calibration",
    "id3": "choosing-an-uplift-metric#cheat-sheet",
    "id5": "choosing-an-uplift-metric#compare-curves",
    "id6": "choosing-an-uplift-metric#compare-curves",
    "qini-reference-areas": "choosing-an-uplift-metric#compare-curves",
    "worked-example": "choosing-an-uplift-metric",
}


def preserve_chapter_fragments(app, doctree, docname):
    if app.builder.name != "html" or not docname.startswith(("user_guide/metrics/", "user_guide/policies/")):
        return
    # Section labels are global in Sphinx, while HTML fragments are page-local.
    prefix = docname.rsplit("/", 1)[-1].replace("_", "-") + "-"
    if docname == "user_guide/policies/index":
        prefix = "policies-"
    existing = {key for node in doctree.findall(nodes.Element) for key in node["ids"]}
    for node in doctree.findall(nodes.Element):
        for key in list(node["ids"]):
            if key.startswith(prefix):
                alias = key[len(prefix):]
                if alias not in existing:
                    node["ids"].append(alias)
                    existing.add(alias)
    # The review used underscores in these two page IDs.
    if docname.endswith(("/uplift-at-k", "/uplift-by-percentile")):
        first = next(doctree.findall(nodes.section))
        first["ids"].append("metric-" + prefix[:-1].replace("-", "_"))
    if docname == "user_guide/metrics/choosing-an-uplift-metric" and "worked-examples" not in existing:
        doctree.ids["python-examples"]["ids"].append("worked-examples")
    if docname != "user_guide/metrics/index":
        return
    section = next(doctree.findall(nodes.section))
    bookmarks = nodes.paragraph(classes=["metric-bookmarks"])
    section += bookmarks
    for old, target in METRIC_BOOKMARKS.items():
        page, _, anchor = target.partition("#")
        dest = page[1:] if page.startswith("/") else "user_guide/metrics/" + page
        url = app.builder.get_relative_uri(docname, dest) + "#" + (anchor or old)
        bookmarks += nodes.reference("", app.env.titles[dest].astext(), internal=True,
                                   refuri=url, ids=[old], classes=["metric-bookmark"])


def metric_scripts(app, pagename, templatename, context, doctree):
    if app.builder.name == "html" and pagename == "user_guide/metrics/index":
        app.add_js_file("js/metric-bookmarks.js", loading_method="defer")


def open_details(translator, node):
    translator.body.append(translator.starttag(node, "details"))


def close_details(translator, node):
    translator.body.append("</details>")


def open_summary(translator, node):
    translator.body.append("<summary>")


def close_summary(translator, node):
    translator.body.append("</summary>")


def setup(app):
    app.add_node(GuideDetails, html=(open_details, close_details))
    app.add_node(GuideSummary, html=(open_summary, close_summary))
    app.connect("doctree-resolved", prepare_details)
    app.connect("doctree-resolved", scope_archive_fragments, priority=800)
    app.connect("doctree-resolved", preserve_model_fragments)
    app.connect("doctree-resolved", preserve_chapter_fragments)
    app.connect("html-page-context", metric_scripts)
    app.add_css_file("css/guide-components.css")
    return {"parallel_read_safe": True, "parallel_write_safe": True}
