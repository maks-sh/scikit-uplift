"""Build a Simplified Chinese tutorial from its English notebook and translation JSON.

--prepare writes an unexecuted notebook. Execute it separately, then --record
saves the reviewed results. With no flag, refresh the prose and image captions
without running any code. --check needs only nbformat and the source files.
"""

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re

import nbformat as nb

HERE = Path(__file__).resolve().parent


def digest(value):
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(text.encode()).hexdigest()


def source_rows(path):
    # Read the original IDs before nbformat can repair missing ones at random.
    cells = json.loads(path.read_text(encoding='utf-8'))['cells']
    return [(c['cell_type'], c.get('id'), c['metadata'].get('id'), ''.join(c['source']))
            for c in cells]


def prepare(rows, translation):
    fingerprint = digest(rows)
    if fingerprint != translation['sha256']:
        raise ValueError(f'English notebook changed ({fingerprint}). Review the translation first.')
    markdown = translation['markdown']
    expected = {str(i) for i, row in enumerate(rows) if row[0] == 'markdown'}
    if set(markdown) != expected or not all(s.strip() for s in markdown.values()):
        raise ValueError('Expected exactly one nonempty translation per Markdown cell.')
    replacements = translation.get('replace', {})
    if '' in replacements:
        raise ValueError('An empty replacement key would match every position.')
    unused = set(replacements)
    pattern = re.compile('|'.join(map(re.escape, sorted(replacements, key=len, reverse=True))))

    def replace(match):
        unused.discard(match[0])
        return replacements[match[0]]

    draft = nb.v4.new_notebook(metadata={
        'kernelspec': {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'},
        'language_info': {'name': 'python', 'pygments_lexer': 'ipython3'},
        'localization': {'source_sha256': fingerprint},
    })
    for i, (kind, cell_id, old_id, source) in enumerate(rows):
        key = cell_id or old_id or f'zh-{i}-{digest(source)[:12]}'
        if kind == 'markdown':
            cell = nb.v4.new_markdown_cell(markdown[str(i)], id=key)
        elif kind == 'code':
            code = pattern.sub(replace, source) if replacements else source
            cell = nb.v4.new_code_cell(code, id=key)
        else:
            raise ValueError(f'Unsupported cell type {kind} at {i}.')
        draft.cells.append(cell)
    if unused:
        raise ValueError(f'Unmatched code replacements: {sorted(unused)}')
    if translation.get('plots'):
        from plots import localize_plots
        localize_plots(draft.cells, translation['plots'])
    nb.validate(draft)
    return draft


def clean_outputs(index, cell):
    installing = re.search(r'(?m)^\s*[%!]pip install\b', cell.source)
    for output in cell.outputs:
        if output.output_type == 'error':
            raise ValueError(f'Cell {index}: {output.ename}: {output.evalue}')
        if output.output_type == 'stream':
            text = output.text.replace('\r\n', '\n')
            if installing:
                if re.search(r'(?i)\berror:', text):
                    raise ValueError(f'Check pip errors in cell {index} before recording.')
                text = ''.join(line for line in text.splitlines(True) if 'warning' in line.lower())
            # Keep warnings and metrics, dropping progress bars and local Python paths.
            text = re.sub(r'(?m)^\r?ExactExplainer explainer: +\d+it \[[^\n]*\]\s*$', '', text)
            if '%' in text and '|' in text:
                text = ''.join(line for line in text.splitlines(True)
                               if not re.search(r'\d+%\|[^|]*\|.*\[.*\]\s*$', line))
            text = re.sub(r'(?m)^[^\n]*[/\\]([^/\\\n]+\.py:\d+: )', r'\1', text)
            if not text.strip():
                continue
            output.text = text
        elif 'application/vnd.jupyter.widget-view+json' in output.data:
            continue  # Only download progress uses widgets in these tutorials.
        elif (set(output.data) == {'text/plain'}
              and re.fullmatch(r'<sklift\.viz\.base\.UpliftCurveDisplay at 0x[\da-f]+>',
                               output.data['text/plain'])):
            continue  # The actual curve follows this Python object address.
        else:
            output.metadata = {}
        yield output


def execution_digest(notebook):
    return digest([(c.id, c.source, c.execution_count, c.outputs)
                   for c in notebook.cells if c.cell_type == 'code'])


def snapshot(draft, saved, stem, alt, record):
    provenance = saved.metadata.get('localization', {})
    if provenance.get('source_sha256') != draft.metadata.localization.source_sha256:
        raise ValueError('Expected a notebook built from this source with --prepare.')
    if not record and provenance.get('execution_sha256') != execution_digest(saved):
        raise ValueError('Saved code or results changed. Execute a fresh draft and record it.')
    count = 0
    figures = []
    for i, (cell, run) in enumerate(zip(draft.cells, saved.cells, strict=True)):
        if (cell.id, cell.cell_type) != (run.id, run.cell_type):
            raise ValueError(f'Unexpected cell at position {i}.')
        if cell.cell_type != 'code':
            continue
        # nbclient skips empty cells in e.g. Hillstrom, but executes comment-only cells.
        if cell.source.strip():
            count += 1
            cell.execution_count = count
        if run.source != cell.source or run.execution_count != cell.execution_count:
            raise ValueError(f'Code or execution order changed at cell {i}. Execute a fresh draft.')
        cell.outputs = list(clean_outputs(i, run)) if record else deepcopy(run.outputs)
        for output in cell.outputs:
            data = output.get('data', {})
            if 'image/png' in data or 'image/svg+xml' in data:
                # nbsphinx prefers SVG when a display supplies both formats.
                figures.append((output, 'svg' if 'image/svg+xml' in data else 'png'))
    if len(alt) != len(figures) or not all(s.strip() for s in alt):
        raise ValueError(f'Expected {len(figures)} image descriptions, got {len(alt)}.')
    for number, ((output, ext), description) in enumerate(zip(figures, alt), 1):
        filename = f'{stem.lower().replace("_", "-")}-zh-{number:02}.{ext}'
        output.metadata.update(filename=filename, alt=description)
    draft.metadata.localization.execution_sha256 = execution_digest(draft)
    nb.validate(draft)
    return draft


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stem', help='English notebook filename without .ipynb')
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--fingerprint', action='store_true')
    action.add_argument('--prepare', type=Path, metavar='DRAFT')
    action.add_argument('--record', type=Path, metavar='EXECUTED')
    action.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_-]+', args.stem):
        parser.error('Use the notebook stem, without a path or extension.')
    source = HERE.parent / f'{args.stem}.ipynb'
    stem = args.stem.removesuffix('_EN')
    target = HERE.parent / f'{stem}_ZH.ipynb'
    rows = source_rows(source)
    if args.fingerprint:
        print(digest(rows))
        return
    translation = json.loads((HERE / f'{args.stem}.json').read_text(encoding='utf-8'))
    draft = prepare(rows, translation)
    if args.prepare:
        if args.prepare.suffix != '.ipynb' or args.prepare.resolve() in (source, target):
            parser.error('Choose a separate temporary .ipynb file.')
        nb.write(draft, args.prepare)
        return
    saved = nb.read(args.record or target, as_version=4)
    result = snapshot(draft, saved, stem, translation['alt'], bool(args.record))
    if args.check:
        if result != saved:
            raise ValueError('Chinese notebook is out of date. Rebuild and review it.')
    else:
        nb.write(result, target)


if __name__ == '__main__':
    main()
