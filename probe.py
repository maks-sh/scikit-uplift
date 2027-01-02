import os,json,hashlib,pathlib,importlib.metadata as md
import numpy as np
def h(x):return hashlib.sha256(np.asarray(x).tobytes()).hexdigest()[:12]
def run(n,limit):
 a=[c for c in json.load(open('notebooks/'+n+'.ipynb'))['cells'] if c['cell_type']=='code']
 g={}
 for i,c in enumerate(a[1:limit],2):
  if limit==13 and i in [3,4,5]:continue
  if os.environ['FAMILY']=='historical' and limit==13:
   c['source']=[l.replace('verbose=False,','verbose=False, cat_features=["gender"],') for l in c['source'] if 'estimator_fit_params' not in l]
  if i==9:print('SPLIT',h(g['X_val'].index),flush=True)
  exec(''.join(l for l in c['source'] if not l.startswith('%')),g)
 for i in (19,22):exec(''.join(a[i-1]['source']),g)
 import platform,pandas as pd
 m=g['ct_model'].estimator_
 print('TRACE',platform.machine(),h(pd.util.hash_pandas_object(g['X_train'])),h(g['y_train']),h(g['trmnt_train']),h(m.get_leaf_values()),h(m.get_tree_leaf_counts()))
 p=g['uplift_ct' if limit==13 else 'uplift_predictions']
 print('RESULT',n,h(g['X_val'].index),h(p),len(np.unique(p)),flush=True)
print('RESULT',os.environ['FAMILY'],*[md.version(x) for x in ['numpy','pandas','scikit-learn','catboost']])

run('uplift_metrics_tutorial',13)
