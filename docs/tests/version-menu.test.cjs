const {test} = require('node:test');
const assert = require('node:assert/strict');
const {menuData, install} = require('../_templates/version-menu.js');

const origin = 'https://www.uplift-modeling.com';
function version(slug, changes = {}) {
    return {slug, built: true, active: true, hidden: false,
        urls: {documentation: `${origin}/en/${slug}/`}, ...changes};
}
function config() {
    return {
        projects: {current: {slug: 'scikit-uplift', language: {code: 'en', name: 'English'},
            urls: {documentation: `${origin}/en/latest/`}}, translations: []},
        versions: {
            active: [version('latest'), version('stable'), version('v0.6.0'), version('v0.1.2')],
            current: {slug: 'latest', downloads: {htmlzip: `${origin}/_/downloads/en/latest/htmlzip/`}},
        },
        readthedocs: {resolver: {filename: '/tutorials/retailhero-uplift-models.html'}},
    };
}

test('new tutorials and old flat API pages never get appended to another version', () => {
    const data = config();
    for (const filename of ['/tutorials/retailhero-uplift-models.html', '/api/metrics.html',
        '/user_guide/metrics/index.html', '/api/api/api/index.html']) {
        data.readthedocs.resolver.filename = filename;
        const menu = menuData(data, origin);
        assert.deepEqual(menu.versions.map(version => version.href),
            ['latest', 'stable', 'v0.6.0', 'v0.1.2'].map(slug => `${origin}/en/${slug}/`));
        assert(menu.versions.every(version => !version.href.includes(filename)));
    }
});

test('new built versions work without guessed filenames or a hardcoded release list', () => {
    const data = config();
    data.versions.active.push(version('v1.4.0'));
    assert.equal(menuData(data, origin).versions.at(-1).href, `${origin}/en/v1.4.0/`);
});

function chineseProject() {
    const data = linkedProject();
    const [translation] = data.projects.translations;
    data.projects.translations = [data.projects.current];
    data.projects.current = {...translation, slug: 'scikit-uplift-zh-cn'};
    data.versions.active = ['latest', 'stable', 'v0.8.0'].map(slug =>
        version(slug, {urls: {documentation: `${origin}/zh-cn/${slug}/`}}));
    data.versions.current.downloads.htmlzip = origin + '/_/downloads/zh-cn/latest/htmlzip/';
    return data;
}

test('Chinese pages link back to English using the same reviewed inventory', () => {
    const pages = new Set(['user_guide/index.html', 'tutorials/demo.html']);
    const data = chineseProject();
    for (const [page, target] of [
        ['user_guide/', 'user_guide/index.html'], ['tutorials/demo.html', 'tutorials/demo.html'],
        ['search.html', ''], ['404.html', ''], ['unknown.html', ''],
    ]) {
        const menu = menuData(data, origin, '/zh-cn/latest/' + page, pages);
        assert.equal(menu.currentLanguage, 'zh-cn');
        assert.deepEqual(menu.languages, [
            {code: 'zh-cn', label: '简体中文', href: origin + '/zh-cn/latest/' + page},
            {code: 'en', label: 'English', href: origin + '/en/latest/' + target},
        ]);
        assert.equal(menu.downloads[0].href, origin + '/_/downloads/zh-cn/latest/htmlzip/');
    }
    data.projects.translations[0].urls.documentation = origin + '/en/stable/';
    const links = () => menuData(data, origin, '/zh-cn/latest/tutorials/demo.html', pages).languages;
    assert.equal(links()[1].href, origin + '/en/latest/tutorials/demo.html');
    data.projects.translations[0].urls.documentation = 'https://example.org/en/latest/';
    assert.equal(links().length, 1);
});

test('Chinese version links stay in Chinese and mark the current release', () => {
    const data = chineseProject();
    for (const current of data.versions.active) {
        data.versions.current = current;
        const menu = menuData(data, origin, `/zh-cn/${current.slug}/guide.html`, new Set(['guide.html']));
        assert.equal(menu.currentSlug, current.slug);
        assert.deepEqual(menu.versions.map(v => v.href),
            ['latest', 'stable', 'v0.8.0'].map(slug => `${origin}/zh-cn/${slug}/`));
        assert.equal(menu.languages[1].href, origin + '/en/latest/guide.html');
    }
});

test('unbuilt, inactive, hidden, duplicate and malformed versions do not become links', () => {
    const data = config();
    data.versions.active.push(version('unbuilt', {built: false}), version('inactive', {active: false}),
        version('hidden', {hidden: true}), version('latest'), null, {}, version('../elsewhere'));
    assert.equal(menuData(data, origin).versions.length, 4);
});

for (const href of ['https://example.com/en/v0.6.0/', 'javascript:alert(1)',
    `${origin}/en/latest/`, `${origin}/en/v0.6.0/api/metrics.html`,
    `${origin}/en/v0.6.0/?next=anything`, `${origin}/en/v0.6.0/#fragment`,
    'https://name:secret@www.uplift-modeling.com/en/v0.6.0/']) {
    test(`rejects a version URL outside its safe same-origin homepage: ${href}`, () => {
        const data = config();
        data.versions.active = [version('v0.6.0', {urls: {documentation: href}})];
        const menu = menuData(data, origin);
        assert.deepEqual(menu.versions, []);
        assert.deepEqual(menu.downloads,
            [{label: 'HTML archive', href: `${origin}/_/downloads/en/latest/htmlzip/`}]);
    });
}

test('preserves safe downloads for the current version without accepting unrelated targets', () => {
    const data = config();
    data.versions.current.downloads.pdf = 'https://example.com/archive.pdf';
    data.versions.current.downloads.epub = `${origin}/_/downloads/en/v0.6.0/epub/`;
    data.projects.current.urls = {home: 'https://app.readthedocs.org/projects/scikit-uplift/'};
    assert.deepEqual(menuData(data, origin).downloads,
        [{label: 'HTML archive', href: `${origin}/_/downloads/en/latest/htmlzip/`}]);
});

test('preserves available language homepages without appending a tutorial filename', () => {
    const data = config();
    data.projects.translations = [{slug: 'translated-project', language: {code: 'zh-cn', name: '简体中文'},
        urls: {documentation: `${origin}/zh-cn/latest/`}}];
    assert.deepEqual(menuData(data, origin).languages, [
        {code: 'en', label: 'English', href: `${origin}/en/latest/`},
        {code: 'zh-cn', label: '简体中文', href: `${origin}/zh-cn/latest/`},
    ]);
    data.projects.translations.push(...data.projects.translations,
        {language: {code: 'fr'}, urls: {documentation: 'https://example.org/fr/latest/'}},
        {language: {code: 'de'}, urls: {documentation: `${origin}/de/latest/tutorials/new.html`}}, null);
    assert.equal(menuData(data, origin).languages.length, 2);
});

test('invalid or unrelated Addons data is ignored', () => {
    for (const data of [null, {}, {versions: {active: []}},
        {...config(), projects: {current: {slug: 'other', language: {code: 'en'}}}},
        {...config(), projects: {current: {slug: 'scikit-uplift', language: {code: '../'}}}}]) {
        assert.equal(menuData(data, origin), null);
    }
});

// A small DOM fixture exercises the actual rendering and event lifecycle without
// installing a browser or a DOM package for these native details/anchor elements.
class Element {
    constructor(tag) { this.tagName = tag; this.children = []; this.attributes = {}; this.open = false; }
    append(...children) { for (const child of children) { child.parent = this; this.children.push(child); } }
    prepend(child) { child.parent = this; this.children.unshift(child); }
    setAttribute(name, value) { this.attributes[name] = value; }
    replaceWith(replacement) {
        const index = this.parent.children.indexOf(this);
        replacement.parent = this.parent;
        this.parent.children[index] = replacement;
    }
    remove() { this.parent.children.splice(this.parent.children.indexOf(this), 1); }
    querySelector(selector) {
        const [tag, kind] = selector.split('.');
        return this.find(node => node.tagName === tag && (!kind || node.className === kind));
    }
    find(predicate) {
        for (const child of this.children) {
            if (predicate(child)) return child;
            const found = child.find(predicate);
            if (found) return found;
        }
        return null;
    }
    all(tag) {
        return this.children.flatMap(child => [...(child.tagName === tag ? [child] : []), ...child.all(tag)]);
    }
}
function browserFixture(provider) {
    const root = new Element('html');
    const head = new Element('head'), body = new Element('body'), sidebar = new Element('div');
    body.append(sidebar); root.append(head, body);
    const listeners = {};
    const document = {
        head, body, readyState: 'complete', createElement: tag => new Element(tag),
        createElementNS: (ns, tag) => new Element(tag),
        getElementById: id => root.find(node => node.id === id),
        querySelector: selector => {
            if (selector === '.wy-side-nav-search') return sidebar;
            if (selector === '.editions #sklift-version-menu') return root.find(node => node.pydata);
            const meta = selector.match(/^meta\[name="([^"]+)"\]$/);
            if (meta) return head.find(node => node.tagName === 'meta' && node.attributes.name === meta[1]);
            return null;
        },
        addEventListener: (event, handler) => { (listeners[event] ||= []).push(handler); },
    };
    const window = {document, location: {origin}, ReadTheDocsEventData: provider,
        fetch: () => { throw new Error('The menu must not probe guessed URLs'); }};
    return {window, root, sidebar, listeners,
        emit: data => { for (const handler of listeners['readthedocs-addons-data-ready'] || []) handler({detail: data}); }};
}

test('late-loaded Custom Script renders native homepage anchors and safe download links', () => {
    const fixture = browserFixture({data: config});
    install(fixture.window);
    const menu = fixture.window.document.getElementById('sklift-version-menu');
    assert(menu);
    assert.equal(menu.attributes['aria-label'], 'Documentation versions, languages and downloads');
    assert.equal(menu.querySelector('summary').textContent, 'latest');
    assert.equal(menu.querySelector('p').textContent, 'Version homepage');
    const anchors = menu.all('a');
    assert.equal(anchors.length, 5);
    assert.equal(anchors[0].attributes['aria-current'], 'true');
    assert.equal(anchors[2].href, `${origin}/en/v0.6.0/`);
    assert.equal(anchors[2].attributes['aria-label'], 'v0.6.0: open version homepage');
    assert(!menu.all('select').length);
});

test('standalone archive installer declares the public API before reading cached data', () => {
    const fixture = browserFixture();
    fixture.window.ReadTheDocsEventData = {data() {
        const meta = fixture.window.document.querySelector('meta[name="readthedocs-addons-api-version"]');
        assert.equal(meta?.attributes.content, '1', 'RTD data() requires the public API meta tag');
        return config();
    }};
    install(fixture.window);
    assert.equal(fixture.root.all('nav').length, 1);
    assert.equal(fixture.root.all('meta').length, 1);
    fixture.emit(fixture.window.ReadTheDocsEventData);
    assert.equal(fixture.root.all('meta').length, 1);
});

test('renders language links and every available safe download as native anchors', () => {
    const data = config();
    data.projects.translations = [{language: {code: 'zh-cn', name: '简体中文'},
        urls: {documentation: `${origin}/zh-cn/latest/`}}];
    data.versions.current.downloads.pdf = `${origin}/_/downloads/en/latest/pdf/`;
    data.versions.current.downloads.epub = `${origin}/_/downloads/en/latest/epub/`;
    const fixture = browserFixture({data: () => data});
    install(fixture.window);
    const links = fixture.root.all('a');
    assert.equal(links.length, 9);
    assert.deepEqual(fixture.root.all('summary').map(x => x.textContent), ['English', 'latest', undefined]);
    assert.equal(links[1].href, `${origin}/zh-cn/latest/`);
    assert.equal(links[1].hreflang, 'zh-cn');
    assert.equal(links[1].textContent, '简体中文');
    assert.equal(links[7].textContent, 'PDF');
    assert.equal(links[8].textContent, 'EPUB');
});

test('keeps downloads for the hidden current version without exposing its version link', () => {
    for (const listed of [false, true]) {
        const data = config();
        const current = version('preview-42', {hidden: true, downloads: {
            htmlzip: `${origin}/_/downloads/en/preview-42/htmlzip/`,
            pdf: `${origin}/_/downloads/en/preview-42/pdf/`,
        }});
        data.versions.current = current;
        if (listed) data.versions.active.push(current);
        const menu = menuData(data, origin);
        assert(!menu.versions.some(version => version.slug === current.slug));
        assert.deepEqual(menu.downloads.map(download => download.href), Object.values(current.downloads));
        const fixture = browserFixture({data: () => data});
        install(fixture.window);
        const links = fixture.root.all('a');
        assert(!links.some(link => link.href === current.urls.documentation));
        for (const href of Object.values(current.downloads)) {
            assert(links.some(link => link.href === href), href);
        }
    }
});

test('renders current downloads when no versions are eligible for the switcher', () => {
    for (const active of [undefined, [], [version('preview-42', {hidden: true})], [
        version('unbuilt', {built: false}), version('inactive', {active: false}),
        version('invalid-url', {urls: {documentation: 'https://example.org/en/invalid-url/'}}),
    ]]) {
        const data = config();
        data.versions.active = active;
        data.versions.current = {slug: 'preview-42', hidden: true, downloads: {
            htmlzip: `${origin}/_/downloads/en/preview-42/htmlzip/`,
            pdf: `${origin}/_/downloads/en/preview-42/pdf/`,
        }};
        const menu = menuData(data, origin);
        assert.deepEqual(menu.versions, []);
        const fixture = browserFixture({data: () => data});
        install(fixture.window);
        const navigation = fixture.window.document.getElementById('sklift-version-menu');
        assert.equal(navigation.querySelector('summary').title, 'Downloads for preview-42');
        assert.deepEqual(navigation.all('a').map(link => link.href), Object.values(data.versions.current.downloads));
        assert.deepEqual(navigation.all('p').map(paragraph => paragraph.textContent), ['Downloads for preview-42']);
        assert.equal(navigation.all('ul').length, 1);
        assert(navigation.all('ul').every(list => list.children.length > 0));
    }
});

test('renders language homepages without requiring eligible versions or downloads', () => {
    const data = config();
    data.versions = {active: [], current: {slug: 'preview-42'}};
    data.projects.translations = [{language: {code: 'zh-cn', name: '简体中文'},
        urls: {documentation: `${origin}/zh-cn/latest/`}}];
    const fixture = browserFixture({data: () => data});
    install(fixture.window);
    const navigation = fixture.window.document.getElementById('sklift-version-menu');
    assert.equal(navigation.querySelector('summary').textContent, 'English');
    assert.deepEqual(navigation.all('a').map(link => link.href),
        [`${origin}/en/latest/`, `${origin}/zh-cn/latest/`]);
    assert.deepEqual(navigation.all('p').map(paragraph => paragraph.textContent), ['Language']);
    assert.equal(navigation.all('ul').length, 1);
});

test('does not render an empty menu without versions, downloads or another language', () => {
    const data = config();
    data.versions = {current: {slug: 'preview-42'}};
    assert.equal(menuData(data, origin), null);
    const fixture = browserFixture({data: () => data});
    install(fixture.window);
    assert.equal(fixture.root.all('nav').length, 0);
});

test('duplicate script loading and repeated data events keep one menu and its open state', () => {
    const fixture = browserFixture({data: config});
    install(fixture.window); install(fixture.window);
    const document = fixture.window.document;
    const original = document.getElementById('sklift-version-menu');
    original.querySelector('details').open = true;
    fixture.emit({data: config});
    assert.equal(document.getElementById('sklift-version-menu'), original,
        'Repeated unchanged data preserves focused native elements');
    const updated = config();
    updated.versions.current = version('v0.6.0');
    fixture.emit({data: () => updated});
    assert.equal(fixture.root.all('nav').length, 1);
    assert.equal(fixture.root.all('style').length, 1);
    assert.equal(fixture.listeners['readthedocs-addons-data-ready'].length, 1);
    assert.equal(document.getElementById('sklift-version-menu').querySelector('summary').textContent, 'v0.6.0');
    assert(document.getElementById('sklift-version-menu').querySelector('details').open);
    assert.equal(document.getElementById('sklift-version-menu').all('a').length, 4);
});

test('missing or failed Addons data does not break the page or replace a working menu', () => {
    const fixture = browserFixture();
    assert.doesNotThrow(() => install(fixture.window));
    assert.equal(fixture.root.all('nav').length, 0);
    assert.doesNotThrow(() => fixture.emit({data() { throw new Error('Unavailable'); }}));
    fixture.emit({data: config});
    const previous = fixture.root.all('nav')[0];
    fixture.emit({data: () => null});
    assert.equal(fixture.root.all('nav')[0], previous);
});

test('data arriving before the body is parsed waits for DOMContentLoaded', () => {
    const fixture = browserFixture({data: config});
    const body = fixture.window.document.body;
    fixture.window.document.body = null;
    fixture.window.document.readyState = 'loading';
    install(fixture.window);
    assert.equal(fixture.root.all('nav').length, 0);
    fixture.window.document.body = body;
    fixture.listeners.DOMContentLoaded[0]();
    assert.equal(fixture.root.all('nav').length, 1);
});

function linkedProject() {
    const data = config();
    data.projects.translations = [{language: {code: 'zh-cn', name: 'Simplified Chinese'},
        urls: {documentation: `${origin}/zh-cn/latest/`}}];
    return data;
}

test('language links follow reviewed pages, including directory and Russian tutorial URLs', () => {
    const pages = new Set(['user_guide/index.html', 'tutorials/demo.html']);
    for (const [page, expected] of [
        ['user_guide/', 'user_guide/index.html'],
        ['user_guide/index.html', 'user_guide/index.html'],
        ['tutorials/demo.html', 'tutorials/demo.html'],
        ['tutorials/demo-ru.html', 'tutorials/demo.html'],
        ['api/models/', ''], ['api/metrics.html', ''], ['404.html', ''], ['search.html', ''],
    ]) {
        const data = linkedProject();
        const menu = menuData(data, origin, '/en/latest/' + page, pages);
        assert.equal(menu.languages[1].href, origin + '/zh-cn/latest/' + expected, page);
        assert.equal(menu.versions[2].href, origin + '/en/v0.6.0/');
    }
});

test('language links use the reviewed latest pages when RTD repeats the source version', () => {
    const pages = new Set(['guide.html', 'tutorials/demo.html']);
    for (const slug of ['stable', 'v0.8.0', 'v0.1.2', 'docs-navigation-preview']) {
        const data = linkedProject();
        data.versions.current = version(slug);
        data.projects.translations[0].urls.documentation = origin + '/zh-cn/' + slug + '/';
        for (const [page, target] of [
            ['guide.html', 'guide.html'], ['tutorials/demo-ru.html', 'tutorials/demo.html'],
            ['api/metrics.html', ''], ['missing/section.html', ''],
        ]) {
            const path = '/en/' + slug + '/' + page;
            const menu = menuData(data, origin, path, pages);
            assert.equal(menu.languages[0].href, origin + path);
            assert.equal(menu.languages[1].href, origin + '/zh-cn/latest/' + target);
        }
    }
});

test('dev switches between dev homepages without exposing the hidden branch in release menus', () => {
    for (const data of [linkedProject(), chineseProject()]) {
        const language = data.projects.current.language.code;
        const [other] = data.projects.translations;
        const home = origin + '/' + other.language.code + '/dev/';
        other.urls.documentation = home;
        const pages = new Set(['guide.html']);
        const links = slug => menuData(data, origin, '/' + language + '/' + slug + '/guide.html', pages);
        assert.equal(links('latest').languages[1].href, origin + '/' + other.language.code + '/latest/guide.html');
        data.versions.current = {slug: 'dev', hidden: true};
        data.versions.active.push(version('dev', {hidden: true, urls: {documentation: origin + '/' + language + '/dev/'}}));
        const dev = links('dev');
        assert.equal(dev.languages[1].href, home);
        assert(!dev.versions.some(entry => entry.slug === 'dev'));
    }
});

test('translation routing still checks the language, project and origin', () => {
    const data = linkedProject();
    const pages = new Set(['guide.html']);
    const languages = () => menuData(data, origin, '/en/latest/guide.html', pages).languages;
    data.projects.translations[0].urls.documentation = origin + '/fr/latest/';
    assert.equal(languages().length, 1);
    data.projects.translations.push({language: {code: 'fr'}, urls: {documentation: origin + '/fr/stable/'}});
    assert.equal(languages()[1].href, origin + '/fr/stable/');
    data.projects.translations.pop();
    data.projects.translations[0].urls.documentation = 'https://example.org/zh-cn/latest/';
    assert.equal(languages().length, 1);
    data.projects.current.slug = 'scikit-uplift-zh-cn';
    assert.equal(menuData(data, origin), null);
});

test('the sidebar and mobile bar offer English on Chinese pages with inline icons', () => {
    const fixture = browserFixture();
    const {window, sidebar} = fixture;
    const mobile = new Element('nav');
    window.document.body.append(mobile);
    const query = window.document.querySelector;
    window.document.querySelector = s => s === '.wy-nav-top' ? mobile : query(s);
    window.location.pathname = '/zh-cn/latest/guide.html';
    install(window, new Set(['guide.html']));
    fixture.emit({data: chineseProject});
    for (const node of [sidebar, mobile]) {
        const languages = node.querySelector('details.languages');
        assert.equal(languages.querySelector('summary').textContent, '简体中文');
        assert.equal(languages.querySelector('p').textContent, '语言');
        assert.equal(languages.all('a')[0].attributes['aria-current'], 'true');
        assert.equal(languages.all('a')[1].href, origin + '/en/latest/guide.html');
        assert.equal(languages.all('a')[1].hreflang, 'en');
        assert.equal(languages.querySelector('svg').attributes['aria-hidden'], 'true');
    }
    assert.equal(sidebar.all('svg').length, 3);
    assert.equal(sidebar.all('a').at(-1).title, '下载 HTML 压缩包');
});

test('upgrades the v0.8.0 menu once and exposes the translation in the mobile header', () => {
    const fixture = browserFixture({data: linkedProject});
    const {window, sidebar, root} = fixture;
    const mobile = new Element('nav');
    const previous = new Element('nav');
    previous.id = 'sklift-version-menu';
    sidebar.append(previous);
    window.skliftVersionMenuInstalled = true;
    window.location.pathname = '/en/latest/guide.html';
    window.document.body.append(mobile);
    const query = window.document.querySelector;
    window.document.querySelector = s => s === '.wy-nav-top' ? mobile : query(s);
    const pages = new Set(['guide.html']);
    install(window, pages);
    install(window, pages);
    assert.equal(sidebar.all('nav').length, 1);
    assert.notEqual(sidebar.all('nav')[0], previous);
    assert.deepEqual(mobile.all('summary').map(s => s.textContent), ['English']);
    for (const node of [mobile, sidebar]) {
        assert.equal(node.all('a')[0].href, origin + '/en/latest/guide.html');
        assert.equal(node.all('a')[1].href, origin + '/zh-cn/latest/guide.html');
    }
    assert.equal(root.all('style').length, 1);
});

test('the new menu survives a v0.8.0 sidebar replacement with unchanged Addons data', () => {
    const fixture = browserFixture();
    const {window, sidebar} = fixture;
    const {document} = window;
    const data = linkedProject();
    data.versions.current = version('v0.8.0');
    window.location.pathname = '/en/v0.8.0/guide.html';
    // The embedded script registered first, before the Addons cache was populated.
    window.skliftVersionMenuInstalled = true;
    document.addEventListener('readthedocs-addons-data-ready', () => {
        const legacy = new Element('nav');
        legacy.id = 'sklift-version-menu';
        const summary = new Element('summary');
        summary.textContent = 'Versions: v0.8.0';
        legacy.append(summary);
        document.getElementById(legacy.id).replaceWith(legacy);
    });
    const provider = {data: () => data};
    window.ReadTheDocsEventData = provider;
    install(window, new Set(['guide.html']));
    fixture.emit(provider);
    assert.equal(sidebar.all('nav').length, 1);
    assert.deepEqual(sidebar.all('summary').map(node => node.textContent), ['English', 'v0.8.0']);
    assert.equal(sidebar.all('a')[1].href, origin + '/zh-cn/latest/guide.html');
});

test('the pinned menu follows the logo height as the sidebar loads', () => {
    const {window, sidebar} = browserFixture({data: linkedProject});
    let resized;
    window.ResizeObserver = class {
        constructor(callback) { resized = callback; }
        observe(target) { assert.equal(target, sidebar); }
    };
    const styles = new Map();
    sidebar.style = {setProperty: (key, value) => styles.set(key, value)};
    install(window);
    const menu = sidebar.all('nav')[0];
    for (const top of [40, 254]) {
        menu.offsetTop = top;
        resized();
        assert.equal(styles.get('--menu-offset'), (4 - top) + 'px');
    }
});

test('only paired tutorials offer Russian, and each language goes to the matching notebook', () => {
    const data = linkedProject();
    const pages = new Set(['tutorials/demo.html']);
    const english = '/en/latest/tutorials/demo.html';
    const russian = '/en/latest/tutorials/demo-ru.html';
    for (const page of [english, russian]) {
        const menu = menuData(data, origin, page, pages, true);
        assert.equal(menu.currentLanguage, page === english ? 'en' : 'ru');
        assert.deepEqual(menu.languages.map(item => item.href), [
            origin + english, origin + '/zh-cn/latest/tutorials/demo.html', origin + russian,
        ]);
    }
    assert.equal(menuData(data, origin, english, pages).languages.length, 2);
});

test('dev switches between paired English and Russian tutorials without alternate links', () => {
    const data = linkedProject();
    data.versions.current = {slug: 'dev', hidden: true};
    const base = '/en/dev/tutorials/demo';
    for (const [suffix, current] of [['.html', 'en'], ['-ru.html', 'ru']]) {
        const {window, sidebar} = browserFixture({data: () => data});
        window.location.pathname = base + suffix;
        const marker = window.document.createElement('meta');
        marker.setAttribute('name', 'sklift-russian-tutorial');
        window.document.head.append(marker);
        install(window);
        const links = sidebar.querySelector('details.languages').all('a');
        assert.equal(links.find(link => link.attributes['aria-current']).lang, current);
        assert.deepEqual(links.map(link => link.href),
            [origin + base + '.html', origin + '/zh-cn/dev/', origin + base + '-ru.html']);
    }
});

test('a newer script can refresh the translations embedded in a frozen release', () => {
    const fixture = browserFixture({data: linkedProject});
    fixture.window.location.pathname = '/en/latest/guide.html';
    install(fixture.window, new Set());
    assert.equal(fixture.sidebar.all('a')[1].href, origin + '/zh-cn/latest/');
    install(fixture.window, new Set(['guide.html']));
    assert.equal(fixture.sidebar.all('a')[1].href, origin + '/zh-cn/latest/guide.html');
    assert.equal(fixture.listeners['readthedocs-addons-data-ready'].length, 1);
});

test('translation refresh uses the last valid Addons event when the global is missing or stale', () => {
    for (const provider of [undefined, {data: config}]) {
        const fixture = browserFixture(provider);
        fixture.window.location.pathname = '/en/latest/guide.html';
        install(fixture.window, new Set());
        fixture.emit({data: linkedProject});
        assert.equal(fixture.sidebar.all('a')[1].href, origin + '/zh-cn/latest/');

        fixture.emit({data: () => null});
        install(fixture.window, new Set(['guide.html']));
        assert.equal(fixture.sidebar.all('a')[1].href, origin + '/zh-cn/latest/guide.html');
        assert.equal(fixture.sidebar.all('nav').length, 1);
        assert.equal(fixture.listeners['readthedocs-addons-data-ready'].length, 1);
    }
});

test('PyData fills the existing header with published versions and downloads', () => {
    const fixture = browserFixture({data: config});
    const panel = new Element('div');
    panel.id = 'sklift-version-menu';
    panel.pydata = true;
    panel.replaceChildren = () => { panel.children = []; };
    fixture.window.document.body.append(panel);
    const data = config();
    data.versions.active[1].hidden = true;
    install(fixture.window);
    fixture.emit({data: () => data});
    assert.deepEqual(panel.all('a').map(link => link.href), [
        origin + '/en/latest/', origin + '/en/v0.6.0/', origin + '/en/v0.1.2/',
        origin + '/_/downloads/en/latest/htmlzip/',
    ]);
    assert.equal(panel.all('a')[0].attributes['aria-current'], 'true');
    assert.equal(fixture.sidebar.children.length, 0);
});
