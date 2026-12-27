"""Serve local Sphinx HTML with controlled RTD data for version-menu UI review."""

import argparse
import io
import json
import mimetypes
import re
import zipfile
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlencode, urlsplit


VERSIONS = ['latest', 'stable', 'v0.8.0', 'v0.7.1', 'v0.7.0', 'v0.6.0', 'v0.5.1', 'v0.5.0',
            'v0.4.1', 'v0.4.0', 'v0.3.2', 'v0.3.1', 'v0.3.0', 'v0.2.0', 'v0.1.2', 'v0.1.1', 'v0.1.0']
PROJECT_VERSIONS = {'en': VERSIONS, 'zh-cn': ['latest', 'stable', 'v0.8.0']}


def addons(origin, language, current):
    other_language = 'zh-cn' if language == 'en' else 'en'
    names = {'en': 'English', 'zh-cn': 'Simplified Chinese'}
    slugs = {'en': 'scikit-uplift', 'zh-cn': 'scikit-uplift-zh-cn'}
    formats = ('htmlzip', 'pdf', 'epub') if current == 'v0.1.2' else ('htmlzip',)
    return {
        'api_version': '1',
        'projects': {
            'current': {'slug': slugs[language], 'default_version': 'latest',
                        'language': {'code': language, 'name': names[language]},
                        'urls': {'documentation': f'{origin}/{language}/{current}/'}},
            # Addons repeats the current slug even when the translation is not built.
            'translations': [{'slug': slugs[other_language], 'default_version': 'latest',
                              'language': {'code': other_language, 'name': names[other_language]},
                              'urls': {'documentation': f'{origin}/{other_language}/{current}/'}}],
        },
        'versions': {
            'current': {'slug': current, 'hidden': current == 'dev', 'downloads': {
                kind: f'{origin}/_/downloads/{language}/{current}/{kind}/' for kind in formats}},
            'active': [{'slug': slug, 'active': True, 'built': True, 'hidden': False,
                        'urls': {'documentation': f'{origin}/{language}/{slug}/'}}
                       for slug in PROJECT_VERSIONS[language]],
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--html-root', type=Path, required=True)
    parser.add_argument('--zh-html-root', type=Path)
    parser.add_argument('--archive-html-root', action='append', default=[], metavar='VERSION=PATH')
    parser.add_argument('--request-log', type=Path)
    parser.add_argument('--port', type=int, default=0)
    args = parser.parse_args()
    html_root = args.html_root.resolve()
    if not (html_root / 'index.html').is_file():
        parser.error('--html-root must contain a built index.html')
    archives = {}
    for value in args.archive_html_root:
        version, separator, path = value.partition('=')
        if not separator or version not in VERSIONS or not Path(path, 'index.html').is_file():
            parser.error('--archive-html-root expects a known VERSION=PATH containing index.html')
        archives[version] = Path(path).resolve()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def send(self, status, body, content_type, filename=None):
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
            if filename:
                self.send_header('Content-Disposition', f'attachment; filename="{filename}"')
            self.end_headers()
            self.wfile.write(body)
            if args.request_log:
                with args.request_log.open('a', encoding='utf-8') as log:
                    log.write(json.dumps({'at': datetime.now(timezone.utc).isoformat(),
                                          'method': 'GET', 'path': self.path, 'status': status}) + '\n')

        def do_GET(self):
            request = urlsplit(self.path)
            path = unquote(request.path)
            if path == '/__fixture/mobile':
                options = {key: values[0] for key, values in parse_qs(request.query).items()}
                target = options.pop('page', '')
                language = 'zh-cn' if target == 'zh-cn' else 'en'
                page = f'/{language}/latest/tutorials/retailhero-uplift-models.html'
                if target == 'archive' and 'v0.1.2' in archives:
                    page = '/en/v0.1.2/api/metrics.html'
                source = page + ('?' + urlencode(options) if options else '')
                body = ('<!DOCTYPE html><html><head><title>375px menu review</title></head><body>'
                        '<p>Documentation iframe with a 375px viewport.</p>'
                        f'<iframe title="375px documentation menu fixture" src="{source}" '
                        'style="width:375px;height:812px;border:1px solid #888"></iframe></body></html>')
                return self.send(200, body.encode(), 'text/html; charset=utf-8')
            if re.fullmatch(r'/_/downloads/(en|zh-cn)/[A-Za-z0-9._-]+/(htmlzip|pdf|epub)/', path):
                kind = path.strip('/').split('/')[-1]
                if kind == 'pdf':
                    body, content_type = b'%PDF-1.4\n% Local download fixture\n%%EOF\n', 'application/pdf'
                else:
                    data = io.BytesIO()
                    with zipfile.ZipFile(data, 'w') as archive:
                        archive.writestr('README.txt', 'Local version-menu download fixture.\n')
                    body, content_type = data.getvalue(), 'application/zip'
                return self.send(200, body, content_type, 'menu-fixture.' + ('zip' if kind == 'htmlzip' else kind))
            match = re.fullmatch(r'/(en|zh-cn)/([^/]+)/(.*)', path)
            if not match or (match[2] != 'dev' and match[2] not in PROJECT_VERSIONS[match[1]]):
                return self.send(404, b'Unknown fixture route', 'text/plain')
            language, version, filename = match.groups()
            root = archives.get(version, html_root) if language == 'en' else (args.zh_html_root or html_root).resolve()
            if filename and version not in ('dev', 'latest', 'stable', 'v0.8.0', 'v0.7.1') and version not in archives and not filename.startswith('_static/'):
                return self.send(404, b'No such page in this old-version fixture', 'text/plain')
            if filename.endswith('/'):
                filename += 'index.html'
            target = (root / (filename or 'index.html')).resolve()
            if not target.is_relative_to(root) or not target.is_file():
                return self.send(404, b'No such fixture page', 'text/plain')
            if target.suffix != '.html':
                return self.send(200, target.read_bytes(), mimetypes.guess_type(target.name)[0] or 'application/octet-stream')
            text = target.read_text(encoding='utf-8')
            if version not in archives:
                text = re.sub(r'<script\b[^>]*src=[\'\"][^\'\"]*version-menu\.js[^\'\"]*[\'\"][^>]*>\s*</script>', '', text, flags=re.I)
            origin = f'http://127.0.0.1:{self.server.server_port}'
            fixture = json.dumps(addons(origin, language, version), ensure_ascii=True)
            mode = parse_qs(request.query).get('data', ['cached'])[0]
            if parse_qs(request.query).get('api', ['present'])[0] == 'missing':
                text = re.sub(r'<meta\b(?=[^>]*\bname=[\'\"]readthedocs-addons-api-version[\'\"])[^>]*>',
                              '', text, flags=re.I)
            # The published RTD client also requires this public meta declaration
            # before returning cached data, even though its default API is 1.
            provider = ('{data() {if (!document.querySelector(\'meta[name="readthedocs-addons-api-version"]\')) '
                        'throw new Error("Declare the Addons API version first"); return (' + fixture + ');}}')
            if mode == 'event':
                data_script = f'document.addEventListener("DOMContentLoaded", () => document.dispatchEvent(new CustomEvent("readthedocs-addons-data-ready", {{detail: {provider}}})));'
            elif mode == 'missing':
                data_script = '// Addons unavailable in this fixture.'
            else:
                data_script = f'window.ReadTheDocsEventData = {provider};'
            # A supplied archive can already contain the older v0.8.0 script.
            injection = (f'<script>{data_script}</script>'
                         f'<script defer src="/{language}/latest/_static/js/version-menu.js"></script>')
            text = text.replace('</head>', injection + '</head>', 1)
            return self.send(200, text.encode('utf-8'), 'text/html; charset=utf-8')

    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    print(f'http://127.0.0.1:{server.server_port}/en/latest/tutorials/retailhero-uplift-models.html', flush=True)
    print(f'http://127.0.0.1:{server.server_port}/__fixture/mobile?data=event', flush=True)
    if 'v0.1.2' in archives:
        print(f'http://127.0.0.1:{server.server_port}/en/v0.1.2/api/metrics.html?api=missing', flush=True)
    print('Local navigation fixtures only; no RTD connection or public mutations.', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
