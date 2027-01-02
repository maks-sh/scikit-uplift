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

import struct

# Layout of TRestorableFastRng64::Save, with the known training seed 42.
x=42
words=[]
for _ in range(6):
    x=(6364136223846793005*x+1) % 2**64
    y32=(((x>>18)^x)>>27) % 2**32
    r=x>>59
    words.append(((y32>>r)|(y32<<(32-r))) % 2**32)
prefix=struct.pack('<6I',*(words[i] for i in [0,1,3,4,2,5]))

class Stop:
    def after_iteration(self,info):
        return info.iteration < stop

for mode in ['AnyImprovement','No']:
    for stop in [1,2,3,4,5]:
        with tempfile.TemporaryDirectory() as tmp:
            snap=Path(tmp)/'s.cbsnapshot'
            model=CatBoostClassifier(iterations=200,depth=6,learning_rate=.1,random_seed=42,thread_count=1,task_type='CPU',verbose=False,train_dir=tmp,save_snapshot=True,snapshot_interval=0,snapshot_file=str(snap),leaf_estimation_backtracking=mode)
            model.fit(X[:n],y[:n],callbacks=[Stop()])
            data=snap.read_bytes()
            model.save_model(str(Path(tmp)/'m.json'),format='json')
            trees=json.loads((Path(tmp)/'m.json').read_text())['oblivious_trees']
            split=[(v['float_feature_index'],v['border']) for v in trees[-1]['splits']]
            print('TRACE',platform.machine(),mode,len(trees),data.count(prefix),struct.unpack_from('<Q',data,data.rfind(prefix)+24)[0] if prefix in data else data[-80:].hex(),split[0])
