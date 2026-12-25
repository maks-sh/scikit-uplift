"""Build RetailHero_ZH.ipynb from the English example and translated Markdown.

Use --prepare before execution, --record after it. Without arguments, reuse
verified code and outputs so reviewing or editing prose needs no data download.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re

import nbformat as nb

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'RetailHero_EN.ipynb'
TARGET = HERE.parent / 'RetailHero_ZH.ipynb'
SOURCE_SHA256 = '1bae691a75cc1f264dbee48de51fe09b70928d373941824ddeeeba80e390b1a8'
# Keep published image filenames independent of the estimator labels.
PLOTS = {
    11: ('solomodel', 'SLearner'),
    17: ('twomodels', 'TLearner'),
    19: ('twomodels_ddr_control', 'TLearner_ddr_control'),
    21: ('twomodels_ddr_treatment', 'TLearner_ddr_treatment'),
}
ALT = ('{model} 在验证集上的三幅直方图。从左到右依次是发短信时的预测购买概率、不发短信时的预测购买概率，'
       '以及每位顾客这两个概率之差。纵轴表示各区间内的顾客人数。')

# Each entry replaces one consecutive block of comments, never executable lines.
COMMENTS = {
    2: ['在当前内核中升级 scikit-uplift，并安装 CatBoost 和 pandas。'],
    7: [
        '按顾客编号对齐顾客信息、干预标记和购买标签。',
        '把 first_issue_date 和 first_redeem_date 转换为时间戳，并计算两者的时间差。',
    ],
    11: [
        '安装说明：https://github.com/maks-sh/scikit-uplift\n# 使用文档：https://www.uplift-modeling.com/en/latest/',
        '把 cat_features 传给 fit，便于 scikit-learn 克隆 CatBoost 分类器。',
    ],
}
PRINT_LABELS = ['数据集类型', '顾客表（clients）的形状', '训练表（train）的形状',
                '购买标签（target）的形状', '干预标记（treatment）的形状']


def digest(value):
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(text.encode()).hexdigest()


def localize_code(i, source):
    if i in COMMENTS:
        blocks = iter(COMMENTS[i])
        source = re.sub(r'(?m)(?:^#.*\n)+', lambda _: '# ' + next(blocks) + '\n', source)
    if i == 3:
        source += '\n\n' + (HERE / 'retailhero_plot.py').read_text(encoding='utf-8').rstrip()
    if i == 5:
        labels = iter(PRINT_LABELS)
        source = re.sub(r'Dataset [^:]+: ', lambda _: next(labels) + '：', source)
    if i in PLOTS:
        source = source.replace('plot_uplift_preds(', 'axes = plot_uplift_preds(')
        source = source.removesuffix(';') + '\nlabel_predictions(axes)'
    return source


def prepare():
    original = nb.read(SOURCE, as_version=4)
    rows = [(c.cell_type, c.metadata.get('id'), c.source) for c in original.cells]
    actual = digest(rows)
    if actual != SOURCE_SHA256:
        raise ValueError(f'English cells changed ({actual}). Review the translation and rerun the example.')
    text = (HERE / 'retailhero.md').read_text(encoding='utf-8')
    parts = re.split(r'(?m)^<!-- cell: ([\w-]+) -->$', text)
    ids = [key for kind, key, _ in rows if kind == 'markdown']
    if parts[0].strip() or parts[1::2] != ids or any(not s.strip() for s in parts[2::2]):
        raise ValueError('Expected one nonempty Markdown section per original cell, in source order.')
    translations = dict(zip(ids, parts[2::2]))
    draft = nb.v4.new_notebook(metadata={
        'kernelspec': original.metadata.kernelspec,
        'language_info': {'name': 'python', 'pygments_lexer': 'ipython3'},
        'retailhero': {'source_sha256': actual},
    })
    for i, (kind, key, source) in enumerate(rows):
        if kind == 'markdown':
            cell = nb.v4.new_markdown_cell(translations[key].strip(), id=key)
        else:
            cell = nb.v4.new_code_cell(localize_code(i, source), id=key or f'retailhero-{i}')
        draft.cells.append(cell)
    return draft


def clean_outputs(i, outputs):
    for out in outputs:
        if out.output_type == 'error':
            raise ValueError(f'Cell {i} failed: {out.ename}: {out.evalue}')
        if i == 2:
            if re.search(r'(?i)\b(error|warning):', out.get('text', '')):
                raise ValueError('Review installation errors or warnings before recording.')
            continue
        if out.output_type == 'stream':
            # Keep actual warnings, removing only local Python paths and line endings.
            out.text = re.sub(r'(?m)^.*[/\\]([^/\\\n]+\.py:\d+: )', r'\1', out.text.replace('\r\n', '\n'))
        else:
            if i == 4 and 'application/vnd.jupyter.widget-view+json' in out.data:
                continue
            out.metadata = {}
            if 'image/png' in out.data:
                slug, model = PLOTS[i]
                out.metadata = {'filename': f'retailhero-{slug}-zh.png', 'alt': ALT.format(model=model)}
        yield out


def snapshot(draft, executed, record):
    if executed.metadata.get('retailhero', {}).get('source_sha256') != SOURCE_SHA256:
        raise ValueError('Expected an execution of the current --prepare notebook.')
    count = 0
    for i, (cell, run) in enumerate(zip(draft.cells, executed.cells, strict=True)):
        if (cell.id, cell.cell_type) != (run.id, run.cell_type):
            raise ValueError(f'Unexpected cell at position {i}.')
        if cell.cell_type == 'markdown':
            continue
        count += 1
        if run.source != cell.source or run.execution_count != count:
            raise ValueError(f'Code or execution order changed at cell {i}. Run --prepare and execute again.')
        cell.execution_count = count
        cell.outputs = list(clean_outputs(i, run.outputs)) if record else run.outputs
        if i in PLOTS and sum('image/png' in o.get('data', {}) for o in cell.outputs) != 1:
            raise ValueError(f'Expected one plot in cell {i}.')
        if i in (4, 5, 13, 23, 25, 26) and not cell.outputs:
            raise ValueError(f'No results in cell {i}.')
    checksum = digest([c for c in draft.cells if c.cell_type == 'code'])
    if not record and executed.metadata.retailhero.get('execution_sha256') != checksum:
        raise ValueError('Saved code or results changed. Execute and record a fresh notebook.')
    draft.metadata.retailhero.execution_sha256 = checksum
    return draft


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--prepare', type=Path, metavar='DRAFT')
    action.add_argument('--record', type=Path, metavar='EXECUTED')
    action.add_argument('--check', action='store_true')
    args = parser.parse_args()
    draft = prepare()
    if args.prepare:
        if args.prepare.suffix != '.ipynb' or args.prepare.resolve() in (SOURCE, TARGET):
            parser.error('Choose a separate temporary .ipynb file for execution.')
        nb.write(draft, args.prepare)
        return
    saved = nb.read(args.record or TARGET, as_version=4)
    result = snapshot(draft, saved, record=bool(args.record))
    nb.validate(result)
    if args.check:
        if result != saved:
            raise ValueError('Generated notebook is out of date. Rebuild and review it.')
    else:
        nb.write(result, TARGET)


if __name__ == '__main__':
    main()
