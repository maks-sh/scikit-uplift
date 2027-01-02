import json,os,hashlib,platform
import numpy as np
from sklift.metrics import uplift_at_k,qini_auc_score,uplift_auc_score
def h(x):return hashlib.sha256(np.asarray(x).tobytes()).hexdigest()[:16]
if os.environ['FAMILY']=='pipeline':
 for c in [c for c in json.load(open('notebooks/pipeline_usage_EN.ipynb'))['cells'] if c['cell_type']=='code'][1:]:
  exec(''.join(l for l in c['source'] if not l.startswith('%')))
 print('TRACE',platform.machine(),'pipeline',h(uplift_predictions),h(np.argsort(uplift_predictions,kind='stable')),uplift_30)
 raise SystemExit
a=[c for c in json.load(open('notebooks/uplift_metrics_tutorial.ipynb'))['cells'] if c['cell_type']=='code']
def cell(i):exec(''.join(a[i-1]['source']),globals())
for i in (2,6,7,8,9):cell(i)
def report(name,p):
 r=np.argsort(p,kind='stable')[::-1]
 t=(y_val,p,trmnt_val)
 print('TRACE',platform.machine(),name,h(p),h(r),h(np.sort(r[:len(r)//10])),*[round(uplift_at_k(*t,strategy=s,k=.1)*100,4) for s in ('overall','by_group')],round(qini_auc_score(*t),6),round(uplift_auc_score(*t),6),flush=True)
for depth in (4,6):
 ct_model=ClassTransformation(CatBoostClassifier(random_state=42,verbose=False,thread_count=1,iterations=100,depth=depth,learning_rate=.1,bootstrap_type='No',random_strength=0))
 cell(10)
 cell(11)
 report('cat'+str(depth),uplift_ct)
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
for name,model in [('forest',RandomForestClassifier(n_estimators=50,max_depth=6,random_state=42,n_jobs=1)),('xgb',XGBClassifier(n_estimators=100,max_depth=4,random_state=42,n_jobs=1))]:
 train=pd.get_dummies(X_train,columns=['gender'],dtype=int)
 val=pd.get_dummies(X_val,columns=['gender'],dtype=int).reindex(columns=train.columns,fill_value=0)
 ct=ClassTransformation(model).fit(train,y_train,trmnt_train)
 report(name,ct.predict(val))
