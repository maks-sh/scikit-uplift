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
for rounds in (1, 2, 200):
    model = CatBoostClassifier(iterations=rounds, depth=6, learning_rate=0.1,
                               random_seed=42, thread_count=1, task_type="CPU",
                               allow_writing_files=False, verbose=False)
    model.fit(X[:n], y[:n])
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "model.json"
        model.save_model(str(path), format="json")
        tree = json.loads(path.read_text())["oblivious_trees"][0]
    print("TRACE", rounds, model.get_all_params()["random_strength"], model.get_all_params()["boost_from_average"])
    print("First tree (feature, border):",
          [(s["float_feature_index"], s["border"]) for s in tree["splits"]])
    p = model.predict_proba(X[n:], thread_count=1)[:, 1]
    print("Rounds:", rounds, "first five probabilities:", p[:5])
    print("Positive predictions:", int((p >= 0.5).sum()))
