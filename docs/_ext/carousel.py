"""Keep slides as ordinary, linkable Sphinx sections in every output format."""

from html import escape

from docutils import nodes
from docutils.parsers.rst import directives
from sphinx.util.docutils import SphinxDirective
from sphinx.util.nodes import nested_parse_with_titles
from sphinx.writers.html5 import HTML5Translator


class Carousel(SphinxDirective):
    has_content = True
    option_spec = {'local': directives.flag}

    def run(self):
        self.assert_has_content()
        group = nodes.container()
        # Docutils needs the document to keep source locations on nested
        # headings. Sphinx uses them to extract titles for translation.
        group.document = self.state.document
        nested_parse_with_titles(self.state, self.content, group)
        # A named link target can precede the first section.
        steps = [node for node in group if not isinstance(node, nodes.target)]
        if len(steps) < 2 or not all(isinstance(step, nodes.section) for step in steps):
            raise self.error('A carousel needs at least two sections. Start with a step heading.')
        steps[0]['classes'].append('carousel-start')
        for step in steps:
            step['classes'].append('carousel-step')
        # Local examples retain their headings and anchors without adding
        # every step to the surrounding chapter's table of contents.
        return [group] if 'local' in self.options else group.children


class CarouselArchiveTranslator(HTML5Translator):
    """Keep step headings valid when singlehtml nests pages inside chapters."""

    def visit_title(self, node):
        if 'carousel-step' not in node.parent['classes'] or self.section_level <= 6:
            return super().visit_title(node)

        # The carousel uses the heading for its accessible navigation labels.
        level = self.section_level
        self.section_level = 6
        try:
            super().visit_title(node)
        finally:
            self.section_level = level


def worked_examples(app, doctree, docname):
    """Use a native disclosure in HTML. Keep the book and other formats expanded."""
    if app.builder.name != 'html':
        return
    for group in doctree.findall(nodes.container):
        if 'learner-example' not in group['classes'] or not isinstance(group[0], nodes.rubric):
            continue
        label = escape(group[0].astext())
        group[0] = nodes.raw('', f'<details><summary>{label}</summary>', format='html')
        group += nodes.raw('', '</details>', format='html')


def carousel_assets(app, pagename, templatename, context, doctree):
    if doctree is None:
        return
    context['has_carousel'] = any(
        'carousel-start' in node['classes'] for node in doctree.findall(nodes.section)
    )


def setup(app):
    app.add_directive('carousel', Carousel)
    app.set_translator('singlehtml', CarouselArchiveTranslator)
    app.connect('doctree-resolved', worked_examples)
    app.connect('html-page-context', carousel_assets)
    return {'parallel_read_safe': True, 'parallel_write_safe': True}
