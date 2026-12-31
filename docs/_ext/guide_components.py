"""Render translated guide containers after gettext and cross-reference resolution."""

from docutils import nodes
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


def preserve_model_fragments(app, doctree, docname):
    """Restore page-local fragments shared by several model chapters."""
    if app.builder.name != "html" or not docname.startswith("user_guide/models/"):
        return
    prefix = docname.rsplit("/", 1)[-1].replace("_", "-") + "-"
    aliases = {"examples", "when-to-use", "putting-it-all-together", "how-it-works",
               "predicting-uplift", "id1", "id2", "multiple-treatments", "four-customer-types"}
    existing = {key for node in doctree.findall(nodes.Element) for key in node["ids"]}
    for node in doctree.findall(nodes.Element):
        for key in list(node["ids"]):
            alias = key.removeprefix(prefix)
            if alias in aliases and alias not in existing:
                node["ids"].append(alias)
                existing.add(alias)


def preserve_metric_fragments(app, doctree, docname):
    # Numeric IDs were published by Docutils. Keep them page-local because
    # the tutorial catalog already defines global labels with the same names.
    if app.builder.name != "html" or docname != "user_guide/metrics/index":
        return
    aliases = {
        "weighted-average-uplift": "id2",
        "metric-decision-table": "id3",
        "percentile-response-bars": "id4",
    }
    for node in doctree.findall(nodes.Element):
        for target, alias in aliases.items():
            if target in node["ids"] and alias not in node["ids"]:
                node["ids"].append(alias)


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
    app.connect("doctree-resolved", preserve_model_fragments)
    app.connect("doctree-resolved", preserve_metric_fragments)
    app.add_css_file("css/guide-components.css")
    return {"parallel_read_safe": True, "parallel_write_safe": True}
