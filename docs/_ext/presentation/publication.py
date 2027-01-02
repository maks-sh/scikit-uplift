"""Use the same rendered content for PyData's article and Sphinx's search index."""
import ast
from base64 import b64encode
import csv
import json
from pathlib import Path

from docutils import nodes
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer
from sphinx import addnodes

from .synthetic import BASE_VISITORS, GROUPS, INITIAL_GAINS, PATHS, GROUP_SIZE

HERE = Path(__file__).resolve().parent
EXPERIMENT = json.loads((HERE / 'aggregate.json').read_text())
RATES = json.loads((HERE / 'rates.json').read_text())
POINT = EXPERIMENT['rows'][20]


def assets(path):
    """Export the plotted data only, never the individual customer records."""
    rows = EXPERIMENT['rows']
    with (path / 'hillstrom-rankings.csv').open('w', newline='') as output:
        writer = csv.DictWriter(output, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def example_data():
    # These are the visitors added within each group at the initial 100-email quota.
    def contributions(score):
        ranks = sorted(range(len(GROUPS)), key=lambda i: score(*GROUPS[i]), reverse=True)
        return [GROUP_SIZE * (p1 - p0) / 100 if ranks.index(i) * GROUP_SIZE < 100 else None
                for i, (p0, p1) in enumerate(GROUPS)]
    return list(zip(GROUPS, contributions(lambda a, b: b), contributions(lambda a, b: b - a)))


def prepare_page(app, tree, page):
    if app.builder.name != 'html' or page not in {
            'index', 'user_guide/index', 'user_guide/metrics/index', 'contributing',
            'user_guide/models/index', 'tutorials'}:
        return
    zh = app.config.language == 'zh_CN'
    context = dict(zh=zh, dev=app.config.html_context['edition_version'] == 'dev',
                   revision=app.config.notebook_revision, experiment=EXPERIMENT, rates=RATES, point=POINT,
                   pathto=lambda name: app.builder.get_relative_uri(page, name))

    def render(name):
        return nodes.raw('', app.builder.templates.render(name + '.html', context), format='html')

    def section(parent, anchor, title, name, before=None):
        part = nodes.section(ids=[anchor])
        part += nodes.title('', title)
        part += render(name)
        if before is None:
            parent += part
        else:
            parent.insert(parent.index(before), part)

    sections = list(tree.findall(nodes.section))
    root = sections[0]
    if page == 'index':
        download, = tree.findall(addnodes.download_reference)
        code = (HERE / 'example.py').read_text()
        narrow = code.replace('import LogisticRegression', 'import (\n    LogisticRegression,\n)')
        narrow = narrow.replace('import make_uplift_classification',
                                'import (\n    make_uplift_classification,\n)')
        narrow = narrow.replace('(random_state=42)', '(\n    random_state=42\n)')
        assert ast.dump(ast.parse(code)) == ast.dump(ast.parse(narrow))
        source = HERE.parents[2] / 'CITATION.bib'
        bib = source.read_text().strip().split('\n\n')
        url = ('data:application/octet-stream;base64,' + b64encode(source.read_bytes()).decode('ascii')
               if context['dev'] else '_downloads/' + download['filename'])
        assert len(bib) == 2
        context.update(top_anchor=root['ids'][0], base_visitors=BASE_VISITORS,
                       synthetic_groups=GROUPS, synthetic_paths=PATHS, breakdown=example_data(),
                       initial_gains=INITIAL_GAINS, bib_url=url,
                       entries=bib, example=highlight(code, PythonLexer(), HtmlFormatter(nowrap=True)),
                       compact=highlight(narrow, PythonLexer(), HtmlFormatter(nowrap=True)))
        # Retain the original page metadata, downloads, URI and title in Sphinx.
        # Replace the article before indexing so search hits follow the moved material.
        landing = render('landing')
        tree['front_page'] = landing.astext()
        root[:] = [root[0], landing]
    elif page == 'tutorials':
        if not zh:
            root.insert(1, render('notebook-links'))
        root.insert(2, render('practice-link'))
    elif page == 'user_guide/models/index':
        references = next(s for s in sections if 'references' in s['ids'])
        root.insert(root.index(references), render('upgrade'))
    elif page == 'user_guide/index':
        citations = next(s for s in sections if 'citations' in s['ids'])
        citations += render('bibtex-note')
        section(root, 'further-reading', '延伸阅读' if zh else 'Further reading', 'reading')
    elif page == 'user_guide/metrics/index':
        # The old cumulative-gain fragment now redirects to a separate chapter.
        examples = next(s for s in sections if 'python-examples' in s['ids'])
        section(root, 'hillstrom-ranking', 'Hillstrom 邮件试验中的累积增益' if zh else
                'Cumulative gain in the Hillstrom email experiment', 'methods', before=examples)
    elif page == 'contributing':
        section(root, 'community', '社区' if zh else 'Community', 'community')
