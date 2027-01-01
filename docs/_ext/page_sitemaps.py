"""Build one page sitemap per latest edition, separately from RTD's version sitemap."""
import os
from pathlib import Path
from xml.etree import ElementTree as ET


ORIGIN = "https://www.uplift-modeling.com"


def translated_documents(srcdir, chinese_pages, tutorials):
    """Reviewed translations shared by the sitemap and the language selector."""
    catalogs = Path(srcdir, "locale/zh_CN/LC_MESSAGES")
    translated = {"tutorials", *tutorials}
    translated.update(name for name in chinese_pages if (catalogs / (name + ".po")).is_file())
    return translated - {"404"}


def latest_base(app):
    """Identify a latest HTML build even when other versions share its canonical URLs."""
    edition = "zh-cn" if app.config.language == "zh_CN" else "en"
    base = f"{ORIGIN}/{edition}/latest/"
    if (app.builder.name == "html" and app.config.html_baseurl.rstrip("/") == base.rstrip("/")
            and os.environ.get("READTHEDOCS_VERSION", "latest") == "latest"):
        return base
    return None


def write_sitemap(app, exception, chinese_pages):
    if app.builder.name not in {"html", "singlehtml"}:
        return

    # A failed rebuild or a different HTML output must not retain the old map.
    output = Path(app.outdir, "pages.xml")
    output.unlink(missing_ok=True)
    base = latest_base(app)
    if exception or not base:
        return

    chinese = app.config.language == "zh_CN"

    # Each RTD build sees only its own HTML. Use the same reviewed sources
    # as the Chinese builder and the same Russian pairs as the HTML links.
    docs = app.env.found_docs - {"404"}
    translated = translated_documents(app.srcdir, chinese_pages, app.config.chinese_tutorials)
    root = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9",
                      attrib={"xmlns:xhtml": "http://www.w3.org/1999/xhtml"})
    for name in sorted(docs):
        uri = app.builder.get_target_uri(name)
        if not Path(app.outdir, uri).is_file():
            raise FileNotFoundError(f"Missing sitemap page: {uri}")
        entry = ET.SubElement(root, "url")
        ET.SubElement(entry, "loc").text = base + uri

        original = name.removesuffix("-ru") if name.startswith("tutorials/") else name
        if original not in docs:
            continue
        variants = {"en": original}
        if original in translated:
            variants["zh-CN"] = original
        russian = original + "-ru"
        if original.startswith("tutorials/") and (
            russian in docs or (chinese and Path(app.srcdir, russian + ".nblink").is_file())
        ):
            variants["ru"] = russian
        if len(variants) > 1:
            for language, doc in variants.items():
                directory = "zh-cn" if language == "zh-CN" else "en"
                url = f"{ORIGIN}/{directory}/latest/{app.builder.get_target_uri(doc)}"
                ET.SubElement(entry, "xhtml:link", rel="alternate", hreflang=language, href=url)

    ET.indent(root)
    ET.ElementTree(root).write(output, encoding="utf-8", xml_declaration=True)
