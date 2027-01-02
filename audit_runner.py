"""One temporary runner per tutorial family. Only aggregate measurements leave the runner."""
import hashlib
import json
import os
import platform
import re
import shlex
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import nbformat
import psutil
from nbclient import NotebookClient

root = Path.cwd()
out = root / 'results'
out.mkdir(exist_ok=True)
wheel, = (root / 'wheel').glob('*.whl')
digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
family = os.environ['FAMILY']
notebooks = Path(os.environ['GITHUB_WORKSPACE']) / 'notebooks'
paths = [p for p in notebooks.glob('*.ipynb') if re.sub('_(EN|ZH|RU)$', '', p.stem) == family]
paths.sort(key=lambda p: (p.stem.endswith('_ZH'), p.stem.endswith('_RU') or p.stem == 'RetailHero'))
assert len(paths) in (2, 3)
cache = root / 'home' / 'scikit-uplift-data'
cache.mkdir(parents=True, exist_ok=True)
os.environ['HOME'] = str(cache.parent)
os.environ['JUPYTER_PATH'] = str(root / 'jupyter')
spec = root / 'jupyter/kernels/audit'
spec.mkdir(parents=True, exist_ok=True)
(spec / 'kernel.json').write_text(json.dumps(dict(
    argv=[sys.executable, '-m', 'ipykernel_launcher', '-f', '{connection_file}'],
    display_name='audit', language='python')))
guard = """
from urllib.parse import urlsplit
import requests
_original = requests.Session.send
def _restricted(self, request, **kwargs):
    u = urlsplit(request.url)
    if u.scheme != 'https' or u.hostname not in {'github.com', 'release-assets.githubusercontent.com'}:
        raise RuntimeError('Unapproved dataset origin')
    return _original(self, request, **kwargs)
requests.Session.send = _restricted
"""

def assets():
    return {p.name: p.stat().st_size for p in cache.rglob('*') if p.is_file()}

def text(c):
    return ''.join(o.get('text','') if o.get('name') == 'stdout' else o.get('data',{}).get('text/plain','')
                   for o in c.outputs if not any(k.startswith('image/') for k in o.get('data',{}))).strip()

def images(code):
    return sum(any(k.startswith('image/') for k in o.get('data',{})) for c in code for o in c.outputs)

def measure(path):
    nb = nbformat.read(path,4)
    code = [c for c in nb.cells if c.cell_type == 'code']
    # Diagnostic only. The saved files and wheel remain on the original dev SHA.
    changed = []
    for i,c in enumerate(code, 1):
        source = re.sub(r'cat_features=\[([^\]]+)\]', r'cat_features=(\1)', c.source)
        if source != c.source:
            changed.append(i)
            c.source = source
    assert changed == [50, 61], changed
    previous = [text(c) for c in code]
    stats = dict(name=path.stem, family=family, status='setup', rss=0, cells=[], before=assets(),
                 saved_images=images(code), wheel=digest, python=platform.python_version(),
                 cpus=os.cpu_count(), memory=psutil.virtual_memory().total)
    done = threading.Event()
    def sample():
        while not done.is_set():
            rss = 0
            for pr in psutil.Process().children(recursive=True):
                try:
                    rss += pr.memory_info().rss
                except psutil.Error:
                    pass
            stats['rss'] = max(stats['rss'],rss)
            done.wait(.1)
    started = time.monotonic()
    start = None
    try:
        setup = []
        for i,c in enumerate(code):
            for line in c.source.splitlines():
                if line.startswith('%pip '):
                    setup.append(i)
                    cmd = [str(wheel) if x == 'scikit-uplift' else x for x in shlex.split(line)[1:]]
                    subprocess.run([sys.executable,'-m','pip',*cmd],check=True,timeout=480,stdout=subprocess.DEVNULL)
            c.source = '\n'.join(l for l in c.source.splitlines() if not l.startswith('%pip'))
            c.outputs = []
        import importlib.metadata as md
        dist = md.distribution('scikit-uplift')
        assert json.loads(dist.read_text('direct_url.json'))['archive_info']['hashes']['sha256'] == digest
        stats['versions'] = {d.name:d.version for d in md.distributions()}
        stats['pip_check'] = subprocess.run([sys.executable,'-m','pip','check'],capture_output=True,text=True).stdout[:500]
        stats['setup'] = round(time.monotonic()-started,3)
        nb.cells = [nbformat.v4.new_code_cell(guard),*code]
        with tempfile.TemporaryDirectory() as folder:
            Path(folder,'data').symlink_to(cache)
            client = NotebookClient(nb,kernel_name='audit',timeout=1200,resources={'metadata':{'path':folder}})
            start = time.monotonic()
            threading.Thread(target=sample,daemon=True).start()
            stats['status'] = 'kernel'
            with client.setup_kernel():
                client.execute_cell(nb.cells[0],0)
                stats['kernel'] = round(time.monotonic()-start,3)
                for i,c in enumerate(code,1):
                    if not any(l.strip() and not l.strip().startswith('#') for l in c.source.splitlines()):
                        continue
                    stats['status'] = f'cell {i}'
                    print(path.stem, i, flush=True)
                    t = time.monotonic()
                    client.execute_cell(c,i)
                    stats['cells'].append([i,round(time.monotonic()-t,3)])
            stats['analysis'] = round(sum(row[1] for row in stats['cells']),3)
            stats['diff'] = [i+1 for i,c in enumerate(code) if i not in setup and previous[i]!=text(c)]
            stats['images'] = images(code)
            stderr = [o.get('text','') for c in code for o in c.outputs if o.get('name')=='stderr']
            stats['glyph'] = any('Glyph' in e and 'missing' in e for e in stderr)
            stats['warnings'] = sorted(set(re.findall(r'(\w+Warning):','\n'.join(stderr))))
            stats['status'] = 'ok'
    except Exception as exc:
        stats['error'] = type(exc).__name__
        for c in code:
            for o in c.outputs:
                if o['output_type']=='error':
                    stats['error'] = o['ename']
                    stats['reason'] = re.sub(r'https?://\S+', '[url]',o['evalue'])[:240]
    finally:
        done.set()
        if start:
            stats['wall'] = round(time.monotonic()-start,3)
        stats['after'] = assets()
        (out / (path.stem+'.json')).write_text(json.dumps(stats))
        print(path.stem,stats['status'],stats.get('error',''),stats.get('wall'),stats['rss'])
    return stats['status']=='ok'

results = [measure(p) for p in paths]
sys.exit(int(not all(results)))
