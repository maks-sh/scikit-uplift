const {test} = require('node:test');
const assert = require('node:assert/strict');
const {menuData, install} = require('../_static/js/version-menu.js');

const origin = 'https://www.uplift-modeling.com';
function version(slug, changes = {}) {
    return {slug, built: true, active: true, hidden: false,
        urls: {documentation: `${origin}/en/${slug}/`}, ...changes};
}
function config() {
    return {
        projects: {current: {slug: 'scikit-uplift', language: {code: 'en'}}},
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

test('same-origin version roots remain valid in another documentation language', () => {
    const data = config();
    data.projects.current.language.code = 'zh-cn';
    data.versions.active = [version('latest', {urls: {documentation: `${origin}/zh-cn/latest/`}})];
    assert.equal(menuData(data, origin).versions[0].href, `${origin}/zh-cn/latest/`);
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
        assert.equal(menuData(data, origin), null);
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
    setAttribute(name, value) { this.attributes[name] = value; }
    replaceWith(replacement) {
        const index = this.parent.children.indexOf(this);
        replacement.parent = this.parent;
        this.parent.children[index] = replacement;
    }
    querySelector(tag) { return this.find(node => node.tagName === tag); }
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
        getElementById: id => root.find(node => node.id === id),
        querySelector: selector => selector === '.wy-side-nav-search' ? sidebar : null,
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
    assert.equal(menu.attributes['aria-label'], 'Documentation versions and downloads');
    assert.equal(menu.querySelector('summary').textContent, 'Versions: latest');
    assert.equal(menu.querySelector('p').textContent, 'Open version homepage');
    const anchors = menu.all('a');
    assert.equal(anchors.length, 5);
    assert.equal(anchors[0].attributes['aria-current'], 'true');
    assert.equal(anchors[2].href, `${origin}/en/v0.6.0/`);
    assert.equal(anchors[2].attributes['aria-label'], 'v0.6.0: open version homepage');
    assert(!menu.all('select').length);
});

test('duplicate script loading and repeated data events keep one menu and its open state', () => {
    const fixture = browserFixture({data: config});
    install(fixture.window); install(fixture.window);
    const document = fixture.window.document;
    document.getElementById('sklift-version-menu').querySelector('details').open = true;
    const updated = config();
    updated.versions.current = version('v0.6.0');
    fixture.emit({data: () => updated});
    assert.equal(fixture.root.all('nav').length, 1);
    assert.equal(fixture.root.all('style').length, 1);
    assert.equal(fixture.listeners['readthedocs-addons-data-ready'].length, 1);
    assert.equal(document.getElementById('sklift-version-menu').querySelector('summary').textContent, 'Versions: v0.6.0');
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
