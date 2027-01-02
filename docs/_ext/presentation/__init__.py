from pathlib import Path

from .publication import assets as export_figure_data, prepare_page
from .api_directory import directory, module_body
from .navigation import example_catalog, prepare_reader

HERE = Path(__file__).resolve().parent
DOCS = HERE.parents[1]


def language_options(app, page):
    """Use the same page when translated, otherwise label the homepage link."""
    name = page.removesuffix('-ru') if page.startswith('tutorials/') else page
    current = app.config.html_context['edition_version']
    source = 'zh-cn' if app.config.language == 'zh_CN' else 'en'
    translated = app.config.html_context['translated_paths']
    options = [
        ('en', 'English', 'en', name),
        ('zh-CN', '简体中文', 'zh-cn', name),
    ]
    # A few notebooks have a Russian translation inside the English edition.
    if name in app.config.chinese_tutorials and (DOCS / (name + '-ru.nblink')).is_file():
        options.append(('ru', 'Русский', 'en', name + '-ru'))
    for code, label, edition, target in options:
        if code == 'ru' and source == 'zh-cn' and current == 'dev':
            continue
        cross_project = edition != source
        version = current if not cross_project or current == 'dev' else 'latest'
        # The two dev builds can publish independently. Russian notebooks
        # live in the English project, so EN/RU changes keep the same version.
        fallback = cross_project and (
            current == 'dev' or (name != 'search' and name + '.html' not in translated)
        )
        path = target + '.html'
        if fallback:
            path = '' if current == 'dev' else 'index.html'
        yield dict(code=code, label=label, fallback=fallback,
                   url=f'/{edition}/{version}/{path}')


def page_context(app, page, template, context, tree):
    zh = app.config.language == 'zh_CN'
    context['zh'] = zh
    context['edition'] = 'zh-cn' if zh else 'en'
    context['home'] = page == 'index' and app.builder.name == 'html'
    if context['home']:
        context['body'] = tree['front_page']
    elif app.builder.name == 'html':
        prepare_reader(context, page, zh)
        if page == 'api/index':
            context['body'] = directory(context['body'], zh, context['edition_version'])
        elif page.startswith('api/') and page.count('/') == 2:
            context['body'] = module_body(context['body'], page)
        elif page == 'tutorials':
            context['body'] = example_catalog(context['body'], zh)
    context['language_options'] = list(language_options(app, page))
    context['active_language'] = 'zh-CN' if zh else context['language']


def finish(app, exception):
    if exception or app.builder.format != "html":
        return
    static = Path(app.outdir) / "_static"
    (static / "webpack-macros.html").unlink(missing_ok=True)
    if app.builder.name == "html":
        export_figure_data(static)
        if app.config.html_context['edition_version'] != 'dev':
            (static / 'hillstrom.py').write_bytes((HERE / 'hillstrom.py').read_bytes())


def setup(app):
    # Never cache relative HTML links in doctrees shared with singlehtml.
    app.connect('doctree-resolved', prepare_page, priority=900)
    app.connect('html-page-context', page_context, priority=850)
    app.connect('build-finished', finish)
    return {'parallel_read_safe': True, 'parallel_write_safe': True}
