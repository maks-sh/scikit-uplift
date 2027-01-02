import os,json,hashlib,pathlib,importlib.metadata as md
import numpy as np
def h(x):return hashlib.sha256(np.asarray(x).tobytes()).hexdigest()[:12]
def run(n,limit):
 a=[c for c in json.load(open('notebooks/'+n+'.ipynb'))['cells'] if c['cell_type']=='code']
 g={}
 for i,c in enumerate(a[1:limit],2):
  if limit==13 and i in [3,4,5,12]:continue
  if os.environ['FAMILY']=='historical' and limit==13:
   c['source']=[l.replace('verbose=False,','verbose=False, cat_features=["gender"],') for l in c['source'] if 'estimator_fit_params' not in l]
  exec(''.join(l for l in c['source'] if not l.startswith('%')),g)
 p=g['uplift_ct' if limit==13 else 'uplift_predictions']
 print('RESULT',n,h(g['X_val'].index),h(p),len(np.unique(p)),flush=True)
print('RESULT',os.environ['FAMILY'],*[md.version(x) for x in ['numpy','pandas','scikit-learn','catboost','xgboost','category_encoders']])
run('pipeline_usage_EN',7)
run('uplift_metrics_tutorial',13)
