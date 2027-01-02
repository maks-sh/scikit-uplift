"""Run from the repository root with FAMILY=pipeline or FAMILY=lenta."""
import hashlib
import json
import os
import platform
from pathlib import Path

import numpy as np
import pandas as pd
from xgboost import XGBClassifier

from sklift.metrics import qini_auc_score, uplift_at_k, uplift_auc_score
from sklift.models import ClassTransformation


def digest(values):
    return hashlib.sha256(np.asarray(values).tobytes()).hexdigest()[:16]


def notebook(name, selected):
    # Only run the reviewed notebook cells from this checkout.
    data = json.loads(Path('notebooks', name + '.ipynb').read_text())
    cells = [c for c in data['cells'] if c['cell_type'] == 'code']
    scope = {}
    for i in selected:
        source = ''.join(line for line in cells[i - 1]['source'] if not line.startswith('%'))
        exec(source, scope)
    return scope


def verify(scores, expected):
    hashes = digest(scores), digest(np.argsort(scores, kind='stable'))
    print('TRACE', platform.machine(), *hashes, flush=True)
    if hashes != expected:
        raise AssertionError((hashes, expected))


if os.environ['FAMILY'] == 'pipeline':
    data = notebook('pipeline_usage_EN', range(2, 8))
    verify(data['uplift_predictions'], ('45f5c79864864a89', '9fa7dec371889a2a'))
elif os.environ['FAMILY'] == 'lenta':
    data = notebook('uplift_metrics_tutorial', [2, 6, 7, 8])
    train = pd.get_dummies(data['X_train'], columns=['gender'], dtype=int)
    val = pd.get_dummies(data['X_val'], columns=['gender'], dtype=int)
    val = val.reindex(columns=train.columns, fill_value=0)
    estimator = XGBClassifier(n_estimators=100, max_depth=4, random_state=42, n_jobs=1)
    model = ClassTransformation(estimator).fit(train, data['y_train'], data['trmnt_train'])
    scores = model.predict(val)
    args = data['y_val'], scores, data['trmnt_val']
    print('TRACE', platform.machine(), digest(np.argsort(scores, kind='stable')[::-1]),
          uplift_at_k(*args, strategy='overall', k=.1),
          uplift_at_k(*args, strategy='by_group', k=.1),
          qini_auc_score(*args), uplift_auc_score(*args), flush=True)
    if (digest(scores), digest(np.argsort(scores, kind='stable')[::-1])) != (
            '609b7162b5ec8e93', '781fd5be92c62dfb'):
        raise AssertionError('Lenta predictions or descending rank changed')
else:
    raise ValueError('Expected FAMILY=pipeline or FAMILY=lenta')
