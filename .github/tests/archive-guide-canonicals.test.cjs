const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const script = new vm.Script(fs.readFileSync(
    path.join(__dirname, '../../docs/_static/js/archive-guide-canonicals.js'), 'utf8'
));
const origin = 'https://www.uplift-modeling.com';
const comparison = '/en/v0.3.1/user_guide/introduction/comparison.html';

function load(url, {status = 200, loading = false, links = []} = {}) {
    const document = {
        readyState: loading ? 'loading' : 'complete',
        head: {appendChild: link => links.push(link)},
        createElement(tag) {
            assert.equal(tag, 'link');
            return {};
        },
        querySelector(selector) {
            if (selector === 'meta[name="readthedocs-http-status"][content="200"]') return status === 200;
            assert.equal(selector, 'link[rel~="canonical" i]');
            return links.find(link => link.rel === 'canonical');
        },
        addEventListener(event, callback) {
            assert.equal(event, 'DOMContentLoaded');
            this.onReady = callback;
        },
    };
    script.runInNewContext({location: new URL(url, origin), document});
    return {document, links};
}

test('each archived guide page gets exactly one clean latest URL, even on repeated loads', () => {
    const pages = [
        'index', 'introduction/index', 'introduction/cate', 'introduction/clients',
        'introduction/comparison', 'introduction/data_collection', 'models/index',
        'models/classification', 'models/revert_label', 'models/solo_model', 'models/two_models',
    ];
    for (const version of ['v0.3.0', 'v0.3.1', 'v0.3.2', 'v0.4.0', 'v0.4.1']) {
        for (const page of pages) {
            const url = `/en/${version}/user_guide/${page}.html?ref=email#example`;
            const {links} = load(url);
            load(url, {links});
            assert.deepEqual(links, [{rel: 'canonical', href: `${origin}/en/latest/user_guide/${page}.html`}], url);
        }
    }
});

test('preserves a canonical parsed after the script starts', () => {
    const {document, links} = load(comparison, {loading: true});
    assert.equal(links.length, 0);
    const original = {rel: 'canonical', href: origin + comparison};
    links.push({...original});
    document.onReady();
    assert.deepEqual(links, [original]);
});

test('ignores other hosts, versions, languages, paths and error pages', () => {
    for (const url of [
        'https://preview.readthedocs.build' + comparison,
        comparison.replace('/en/', '/zh-cn/'),
        ...['latest', 'stable', 'v0.2.0', 'v0.3.3', 'v0.4.2', 'v0.5.0', 'v0.7.1'].map(
            version => comparison.replace('v0.3.1', version)
        ),
        '/en/v0.3.1/api/index.html',
        '/en/v0.4.1/user_guide/metrics/index.html',
        comparison + '/extra',
    ]) {
        assert.deepEqual(load(url).links, [], url);
    }
    assert.deepEqual(load(comparison, {status: 404}).links, []);
});
