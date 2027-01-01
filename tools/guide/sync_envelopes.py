"""Run after generating guide figures. External SVG references cannot load inside img."""

from pathlib import Path
import re
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parent
block = (root / "envelopes.svg").read_text().split("<defs>")[1].split("</defs>")[0].strip()
marker = "<!-- shared envelopes -->"
end = "<!-- end envelopes -->"


def envelope(x, y, scale, kind):
    return f'<use href="#hill-{kind}" transform="translate({x} {y}) scale({scale})"/>'


def original(m):
    x, y, scale, badge = m.groups()
    kind = "mens" if ">M<" in badge else "womens" if ">W<" in badge else "none"
    return envelope(x, y, scale or "1", kind)


def flat(m):
    x, y, badge = m.groups()
    scale = 1.45 if path.name.startswith("eval90") else 1.12
    return envelope(
        round(float(x) - 17 * (scale - 1), 2),
        round(float(y) - 12 * (scale - 1), 2),
        scale,
        "mens" if ">M<" in badge else "none",
    )


for path in (root.parents[1] / "docs/_static/images/user_guide").rglob("*.svg"):
    old = path.read_text()
    if marker not in old and '#mail"' not in old:
        continue
    svg = re.sub(marker + ".*?" + end, "", old, flags=re.S)
    svg = re.sub(
        r'<g transform="translate\((\S+) ([^)]+)\)(?: scale\(([^)]+)\))?(?: rotate\([^)]+\))?"[^>]*>\s*<use href="#mail" */>(.*?)</g>',
        original,
        svg,
        flags=re.S,
    )
    svg = re.sub(
        r'<use xlink:href="#mail" x="([^"]+)" y="([^"]+)"/>\s*(<circle[^>]*/>\s*<text [^>]*>M</text>|<path [^>]*/>\s*<path [^>]*/>)',
        flat,
        svg,
    )
    assert '#mail"' not in svg, path
    svg = re.sub(r'<g id="mail".*?</g>', "", svg, flags=re.S)
    if "url(#paper)" not in svg:
        svg = re.sub(r'<linearGradient id="paper".*?</linearGradient>', "", svg, flags=re.S)
    svg = svg.replace("</defs>", marker + block + end + "</defs>", 1)
    svg = re.sub(r"[ \t]+$", "", svg, flags=re.M)
    ET.fromstring(svg)
    assert marker in svg and 'href="#hill-' in svg, path
    if svg != old:
        path.write_text(svg)
