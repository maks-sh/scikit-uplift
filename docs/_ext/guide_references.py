"""Build the reading list from the links in the translated guide doctrees."""

import json
from pathlib import Path
from urllib.parse import urldefrag

from docutils import nodes
from sphinx.util.nodes import make_refnode

CATALOG = "user_guide/references"
SOURCE = Path(__file__).resolve().parents[1] / "_data/references.json"


def track_registry(app, docname, source):
    if docname == CATALOG:
        app.env.note_dependency(str(SOURCE))


def refresh_catalog(app, env, added, changed, removed):
    if CATALOG in env.found_docs and any(
        page.startswith("user_guide/") for page in added | changed | removed
    ):
        return [CATALOG]
    return []


def citations(env, papers):
    lookup = {url: p["title"] for p in papers for url in [p["url"], *p.get("aliases", [])] if url}
    sources = {title: set() for title in lookup.values()}
    for page in sorted(env.found_docs):
        if page == CATALOG or not page.startswith("user_guide/"):
            continue
        tree = env.get_doctree(page)
        for link in tree.findall(nodes.reference):
            url = urldefrag(link.get("refuri", "")).url
            if url in lookup:
                sources[lookup[url]].add(page)
    return sources


def render(app, tree, docname):
    # SingleHTML resolves the complete book in one pass.
    if app.builder.name == "singlehtml":
        if not any("reading-start" in n["classes"] for n in tree.findall(nodes.container)):
            return
        docname = CATALOG
    if app.builder.format != "html" or not docname.startswith("user_guide/"):
        return
    zh = app.config.language == "zh_CN"
    env = app.env
    if docname == "user_guide/introduction/index":
        return
    if docname != CATALOG:
        for heading in tree.findall(lambda n: isinstance(n, (nodes.title, nodes.rubric))):
            if heading.astext() not in ("References", "参考文献"):
                continue
            label = "浏览全部参考文献" if zh else "Browse all guide references"
            link = make_refnode(app.builder, docname, CATALOG, "", nodes.Text(label))
            if isinstance(heading, nodes.rubric):
                pos = heading.parent.index(heading) + 2
                heading.parent.insert(pos, nodes.paragraph("", "", link))
            else:
                heading.parent += nodes.paragraph("", "", link)
            break
        return

    papers = json.loads(SOURCE.read_text(encoding="utf-8"))
    sources = citations(env, papers)
    for block in list(tree.findall(nodes.container)):
        topic = next((c[8:] for c in block["classes"] if c.startswith("reading-")), None)
        if not topic:
            continue
        for p in papers:
            if topic == "start":
                if not p.get("start"):
                    continue
                link = nodes.reference("", p["authors"], refid="reading-" + p["topic"])
                block += nodes.paragraph("", "", link, nodes.Text(" · " + p["zh" if zh else "en"]))
                continue
            if p["topic"] != topic:
                continue
            entry = nodes.container(classes=["reading-entry"])
            if p.get("start"):
                entry["ids"].append("reading-" + topic)
            title = nodes.strong("", p["title"])
            if p["url"]:
                title = nodes.reference("", "", title, refuri=p["url"])
            entry += nodes.paragraph("", "", title)
            entry += nodes.paragraph("", p["authors"], classes=["reading-authors"])
            entry += nodes.paragraph("", p["zh" if zh else "en"])
            pages = sorted(sources.get(p["title"], []))
            if pages:
                links = nodes.paragraph("", "引用章节 · " if zh else "Cited in · ")
                for i, page in enumerate(pages):
                    if i:
                        links += nodes.Text(" · ")
                    links += make_refnode(
                        app.builder, docname, page, "", nodes.Text(env.titles[page].astext())
                    )
                entry += links
            block += entry


def setup(app):
    app.connect("source-read", track_registry)
    app.connect("env-get-outdated", refresh_catalog)
    app.connect("doctree-resolved", render)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
