import json
import platform
from hashlib import sha256
from pathlib import Path
import numpy as np
import catboost
from catboost import CatBoostClassifier

def digest(a):
    return sha256(np.ascontiguousarray(a).tobytes()).hexdigest()

def run(n, rounds=200, seed=42):
    rng = np.random.default_rng(123)
    X = rng.integers(0, 256, size=(n + 512, 8), dtype=np.int32)
    y = (X[:, 0] + X[:, 1] + 80 * (X[:, 2] > 128) +
         rng.integers(-180, 181, size=len(X), dtype=np.int32) > 300).astype(np.int32)
    m = CatBoostClassifier(iterations=rounds, depth=6, learning_rate=0.1,
                           random_seed=seed, thread_count=1, task_type='CPU',
                           allow_writing_files=False, verbose=False)
    m.fit(X[:n], y[:n])
    p = m.predict_proba(X[n:], thread_count=1)[:, 1]
    rank = np.argsort(-p, kind='stable')
    m.save_model('trees.json', format='json')
    trees = json.loads(Path('trees.json').read_text())['oblivious_trees']
    splits = [sha256(json.dumps(t['splits'],sort_keys=True).encode()).hexdigest() for t in trees]
    leaves = [digest(np.array(t['leaf_values'],dtype='<f8')) for t in trees]
    print('TRACE',n, digest(X)[:12],digest(y)[:12],digest(m.get_leaf_values())[:12],digest(p)[:12],digest(rank)[:12])
    return dict(X=digest(X),y=digest(y),splits=splits,leaves=leaves,p=p.tolist(),rank=rank.tolist())

if __name__=='__main__':
    arch=platform.machine()
    print(arch,platform.python_version(),np.__version__,catboost.__version__)
    results={n:run(n) for n in [64,128,256,512,1024,2048,4096,8192,16384]}
    Path(arch+'.json').write_text(json.dumps(results))
