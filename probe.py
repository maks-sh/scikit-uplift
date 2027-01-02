import json,os,hashlib,platform
import numpy as np
from sklift.metrics import uplift_at_k,qini_auc_score,uplift_auc_score
def h(x):return hashlib.sha256(np.asarray(x).tobytes()).hexdigest()[:16]
a=[c for c in json.load(open('notebooks/uplift_metrics_tutorial.ipynb'))['cells'] if c['cell_type']=='code']
def cell(i):exec(''.join(a[i-1]['source']),globals())
for i in (2,6,7,8,9):cell(i)
import time,gc,catboost,sklearn
from pathlib import Path
out=Path('bench')
out.mkdir()
def digest(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
inputs=[digest(pd.util.hash_pandas_object(v)) for v in (X_train,X_val,y_train,y_val,trmnt_train,trmnt_val)]
assert digest(X_val.index).startswith('b9e9e77b009a')
def trial(name,trees=1000,threads=4,**options):
 global ct_model,uplift_ct
 params=dict(random_state=42,verbose=False,thread_count=threads,iterations=trees,**options)
 if trees!=1000:params['learning_rate']=.1
 elif 'leaf_estimation_iterations' in params:params['learning_rate']=.143939
 ct_model=ClassTransformation(CatBoostClassifier(**params))
 start=time.perf_counter()
 cell(10)
 elapsed=time.perf_counter()-start
 cell(11)
 p=uplift_ct
 r=np.argsort(p,kind='stable')[::-1]
 t=(y_val,p,trmnt_val)
 assert np.isfinite(p).all()
 result=dict(name=name,arch=platform.machine(),params=params,effective=ct_model.estimator_.get_all_params(),
   seconds=round(elapsed,3),n=len(p),train=len(X_train),inputs=inputs,pred=digest(p),rank=digest(r),
   top=digest(np.sort(r[:len(r)//10])),rounded8=digest(np.round(p,8)),
   overall=100*uplift_at_k(*t,strategy='overall',k=.1),group=100*uplift_at_k(*t,strategy='by_group',k=.1),
   qini=qini_auc_score(*t),auuc=uplift_auc_score(*t),versions=[platform.python_version(),np.__version__,pd.__version__,sklearn.__version__,catboost.__version__])
 (out/(name+'.json')).write_text(json.dumps(result))
 print('TRACE',result['arch'],name,round(elapsed,1),result['rank'][:10],result['top'][:10],result['overall'],result['qini'])
 del ct_model,uplift_ct
 gc.collect()
Z=dict(random_strength=0)
B=dict(bootstrap_type='No')
N=dict(leaf_estimation_backtracking='No')
L=dict(leaf_estimation_iterations=1)
D={**Z,**B}
F={**D,**N,**L}
cases={
 'baseline':[('default',1000,4,{}),('no_back',1000,4,N)],
 'noise':[('zero',1000,4,Z),('zero_no_back',1000,4,{**Z,**N})],
 'sampling':[('fixed',1000,4,D),('fixed_no_back',1000,4,{**D,**N})],
 'short':[('short',100,4,{}),('short_fixed',100,4,D),('short_no_back',100,4,{**D,**N}),('short_one',100,4,F),('medium',300,4,D),('medium_one',300,4,F)],
 'single':[('short_single',100,1,D),('short_single_one',100,1,F),('single_one',1000,1,F)],
 'leaf':[('leaf_one',1000,4,L),('all_one',1000,4,F),('no_boot',1000,4,B)]}
for name,trees,threads,opts in cases[os.environ['FAMILY']]:trial(name,trees,threads,**opts)
