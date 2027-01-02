"""Run with Python 3.11.14, numpy==2.4.6 and catboost==1.2.10."""
import json
import platform
import tempfile
from hashlib import sha256
from pathlib import Path

import numpy as np
import catboost
from catboost import CatBoostClassifier

n = 10001
rng = np.random.default_rng(123)
X = rng.integers(0, 256, size=(n + 512, 8), dtype=np.int32)
y = (X[:, 0] + X[:, 1] + 80 * (X[:, 2] > 128)
     + rng.integers(-180, 181, size=len(X), dtype=np.int32) > 300).astype(np.int32)

print(platform.machine(), platform.python_version(), np.__version__, catboost.__version__)
print("X, y:", sha256(X.tobytes()).hexdigest(), sha256(y.tobytes()).hexdigest())

from catboost import Pool
pool = Pool(X[:n], y[:n])
pool.quantize(border_count=254,random_seed=42)
pool.save_quantization_borders('borders.txt')
print('BORDERS',sha256(Path('borders.txt').read_bytes()).hexdigest())
for name,kw in [('base',{}),('no_back',dict(leaf_estimation_backtracking='No')),('one',dict(leaf_estimation_iterations=1)),('explicit',dict(leaf_estimation_iterations=10,leaf_estimation_backtracking='AnyImprovement')),('ten_no',dict(leaf_estimation_iterations=10,leaf_estimation_backtracking='No'))]:
    model=CatBoostClassifier(iterations=200,depth=6,learning_rate=.1,random_seed=42,thread_count=1,task_type="CPU",allow_writing_files=False,verbose=False,**kw)
    model.fit(X[:n],y[:n])
    prob=model.predict_proba(X[n:],thread_count=1)[:,1]
    params=model.get_all_params()
    print("CHECK",platform.machine(),name,params['leaf_estimation_iterations'],params['leaf_estimation_backtracking'],sha256(np.argsort(-prob).tobytes()).hexdigest()[:16],prob.tolist())
    model.save_model('model.json',format='json')
    trees=json.loads(Path('model.json').read_text())['oblivious_trees']
    for i,t in enumerate(trees):
        split=[(v['float_feature_index'],v['border']) for v in t['splits']]
        def h(v):return sha256(str(v).encode()).hexdigest()[:12]
        print('STAT',name,i+1,h(split),h(t['leaf_weights']),h(t['leaf_values']),split if i<3 else '')
