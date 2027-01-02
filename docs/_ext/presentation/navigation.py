"""Adapt the rendered navigation without changing Sphinx's document graph."""
from bs4 import BeautifulSoup


def chapter_topics(chapter, zh):
    """Keep independent lessons at chapter level and count the visible topics."""
    topics = chapter.details.ul
    # Sphinx nests the Introduction's toctree beneath its last local heading.
    nested = topics.select_one('a[href="introduction/index.html#references"] + ul')
    if nested:
        for lesson in nested.find_all('li', recursive=False):
            lesson['class'] = ['toctree-l2']
            topics.append(lesson.extract())
        nested.decompose()
    size = len(topics.find_all('li', recursive=False))
    label = f'{size} 个主题' if zh else ('1 topic' if size == 1 else f'{size} topics')
    chapter.summary.string = label
    chapter.summary['aria-label'] = f'{chapter.a.get_text(strip=True)} · {label}'


def chapter_list(body, toc, zh):
    """Keep the seven-step roadmap separate from the book's six chapters."""
    overview = toc.find('ul', recursive=False)
    caption = toc.select_one('p.caption')
    caption['class'] = ['rubric']
    caption.string = '章节目录' if zh else 'Chapters'
    roadmap = body.select_one('.guide-roadmap > p:first-child')
    roadmap['class'] = ['rubric']
    anchors = ('about-this-guide', 'why-uplift', 'prerequisites', 'roadmap', 'chapters')
    for title, anchor in zip(body.select('p.rubric:not([id])'), anchors):
        title.attrs.update({'id': anchor, 'role': 'heading', 'aria-level': '2'})
    overview['class'] = ['chapter-list']
    for chapter in overview.find_all('li', recursive=False):
        entry = chapter.find('a', recursive=False)
        entry.wrap(body.new_tag('p'))
        topics = chapter.find('ul', recursive=False)
        if not topics:
            continue
        details = body.new_tag('details')
        details.extend([body.new_tag('summary'), topics.extract()])
        chapter.append(details)
        chapter_topics(chapter, zh)


def other_lessons(body, toc, zh):
    """Retain contextual links and list only lessons the article has not linked."""
    elsewhere = {a['href'] for a in body.select('a[href]')
                 if not a.find_parent(class_='toctree-wrapper')}
    repeated = [item for item in toc.select('li.toctree-l1')
                if item.a['href'] in elsewhere and not item.find('ul')]
    if not repeated:
        return
    for item in repeated:
        item.decompose()
    if toc.find('a'):
        toc.select_one('p.caption').string = '本章其他内容' if zh else 'More in this chapter'
    elif toc.has_attr('id'):
        toc.clear()  # Preserve the original named target.
    else:
        toc.decompose()


def section_links(nav):
    """Open the active branch, including the current chapter's own children."""
    for item in nav.select('li.current > .toctree-checkbox'):
        item['checked'] = 'checked'
    captions = nav.select('p.caption')
    if len(captions) == 1:
        captions[0].decompose()
    for label in nav.select('label.toctree-toggle'):
        label['aria-label'] = label.parent.a.get_text(' ', strip=True)
        label['role'] = 'button'
        label['tabindex'] = '0'
        label['aria-expanded'] = str(label.parent.input.has_attr('checked')).lower()
    return nav


def guide_headings(body):
    """Include overview rubrics and article headings, excluding links to other pages."""
    return [(title.get('id') or title.parent['id'], title.get_text().removesuffix('#').strip())
            for title in body.select('p.rubric[id], section[id] > h2')]


def prepare_reader(context, page, zh):
    context['section_links'] = section_links
    if zh and page == 'migration':
        context['sidebars'] = []  # The sole translated entry would point to itself.

    chapter_indexes = {'user_guide/models/index', 'user_guide/metrics/index', 'user_guide/policies/index'}
    if page in chapter_indexes or page in {'user_guide/index', 'user_guide/introduction/index'}:
        body = BeautifulSoup(context['body'], 'html.parser')
        toc = body.select_one('.toctree-wrapper')
        if page == 'user_guide/index':
            chapter_list(body, toc, zh)
            context['guide_headings'] = guide_headings(body)
        else:
            other_lessons(body, toc, zh)
        if page in chapter_indexes:
            # docs/conf.py keeps only child pages in the navigation tree on these indexes.
            context['guide_headings'] = guide_headings(body)
            context['theme_secondary_sidebar_items'] = ['guide-toc.html']
        context['body'] = str(body)

    if page == 'hall_of_fame' or page.startswith('tutorials/retailhero-uplift-models'):
        # Keep the document's original anchor IDs (including translated notebooks).
        headings = context['generate_toc_html']()
        body = BeautifulSoup(context['body'], 'html.parser')
        if page == 'hall_of_fame':
            years = {a['href'] for a in body.select('.contents.local a[href]')}
            for link in headings.select('a[href]'):
                if link['href'] in years:
                    link.parent.decompose()
        else:
            contents = body.find('h2').parent
            targets = {a['href'] for a in contents.select('ul a[href]')}
            links = headings.select('a[href]')
            if (links and targets == {a['href'] for a in links[1:]}
                    and links[0]['href'] == '#' + contents['id']):
                links[0].parent.decompose()
                tag = f'<section id="{contents["id"]}">'
                context['body'] = context['body'].replace(
                    tag, tag.replace('<section ', '<section class="inline-contents" '), 1)
        for empty in headings.select('ul'):
            if not empty.find('li'):
                empty.decompose()
        context['reader_headings'] = headings


def example_catalog(html, zh):
    """Keep a direct link to every notebook, pairing English and Russian editions."""
    body = BeautifulSoup(html, 'html.parser')
    body.h1.parent['class'] = ['example-index']
    box = body.new_tag('input',attrs={'type':'search','hidden':'','class':'example-filter',
        'placeholder':'筛选笔记本' if zh else 'Filter notebooks',
        'aria-label':'筛选笔记本' if zh else 'Filter notebooks'})
    body.h1.insert_after(box)
    for link in body.select('.toctree-l1 > a'):
        if link['href'].endswith('/hillstrom-campaign.html'):
            link.parent['class'].append('first-example')
            tag = body.new_tag('strong')
            tag.string = '从这里开始' if zh else 'Start here'
            link.insert_before(tag)
        if not link['href'].endswith('-ru.html'):
            continue
        first = body.find('a',href=link['href'].replace('-ru.html','.html'))
        if first and first.parent.name == 'li':
            old = link.parent
            first.string = first.get_text().removesuffix(' (English)')
            link['aria-label'] = link.get_text()
            link.string = 'Русский'
            link['lang'] = 'ru'
            first.insert_after(link.extract())
            old.decompose()
    return str(body)
