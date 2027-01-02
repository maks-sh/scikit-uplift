import json,os,hashlib,platform
import numpy as np
from sklift.metrics import uplift_at_k,qini_auc_score,uplift_auc_score
def h(x):return hashlib.sha256(np.asarray(x).tobytes()).hexdigest()[:16]
a=[c for c in json.load(open('notebooks/uplift_metrics_tutorial.ipynb'))['cells'] if c['cell_type']=='code']
def cell(i):exec(''.join(a[i-1]['source']),globals())
for i in (2,6,7,8,9):cell(i)
def trial(name,**kw):
 global ct_model
 ct_model=ClassTransformation(CatBoostClassifier(random_state=42,verbose=False,**kw))
 cell(10)
 cell(11)
 p=uplift_ct
 m=ct_model.estimator_
 r=np.argsort(p,kind='stable')[::-1]
 t=(y_val,p,trmnt_val)
 leaves=m.get_leaf_values()
 print('TRACE',platform.machine(),name,m.learning_rate_,h(leaves[:64]),h(leaves),h(p),h(r),h(np.sort(r[:len(r)//10])),*[round(uplift_at_k(*t,strategy=s,k=.1)*100,4) for s in ('overall','by_group')],round(qini_auc_score(*t),6),round(uplift_auc_score(*t),6),flush=True)
fam=os.environ['FAMILY']
if fam=='short':
 for n in (1,4):trial('short'+str(n),thread_count=n,iterations=100,learning_rate=.1)
 for n in (1,4):trial('plain'+str(n),thread_count=n,iterations=100,learning_rate=.1,bootstrap_type='No',random_strength=0)
elif fam=='single':trial('single',thread_count=1)
else:trial('full',thread_count=4)
