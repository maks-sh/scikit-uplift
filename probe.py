import os,json,hashlib,pathlib,importlib.metadata as md
import numpy as np
def h(x):return hashlib.sha256(np.asarray(x).tobytes()).hexdigest()[:12]
def run(n,limit):
 a=[c for c in json.load(open('notebooks/'+n+'.ipynb'))['cells'] if c['cell_type']=='code']
 g={}
 for i,c in enumerate(a[1:limit],2):
  if limit==13 and i in [3,4,5,12]:continue
  exec(''.join(l for l in c['source'] if not l.startswith('%')),g)
 t=g['treat_val'].to_numpy()
 y=g['y_val'].to_numpy()
 top=np.argsort(g['uplift_predictions'],kind='stable')[::-1][:int(len(y)*.3)]
 print('COUNTS',[(sum(t[top]==j),sum(y[top][t[top]==j])) for j in (1,0)])
 p=g['uplift_ct' if limit==13 else 'uplift_predictions']
 print('RESULT',n,h(g['X_val'].index),h(p),len(np.unique(p)),flush=True)
print('RESULT',os.environ['FAMILY'],*[md.version(x) for x in ['numpy','pandas','scikit-learn','scikit-uplift','xgboost','category_encoders']])
run('pipeline_usage_EN',7)
