import subprocess as sp,sys,tempfile,nbformat as nb,pathlib,os
from nbclient import NotebookClient
P=pathlib.Path
wheel,=P(os.environ['RUNNER_TEMP'],'wheel').glob('*.whl')
cmd=[sys.executable,'notebooks/zh_CN/generate.py','EDA_Hillstrom_dataset']
with tempfile.TemporaryDirectory() as tmp:
 draft=P(tmp,'draft.ipynb')
 sp.run(cmd+['--prepare',draft],check=True)
 for p in [P('notebooks/EDA_Hillstrom_dataset.ipynb'),draft]:
  book=nb.read(p,4)
  code=[c for c in book.cells if c.cell_type=='code']
  orig=code[0].source
  code[0].source=orig.replace('scikit-uplift',str(wheel))+'\nimport sklift,sys\nassert sklift.__file__.startswith(sys.prefix)'
  NotebookClient(book,kernel_name='python3',timeout=480,resources={'metadata':{'path':tmp}}).execute()
  code[0].source=orig
  code[0].outputs=[]
  for i in (51,62):
   print('FIT',i,str(code[i-1].outputs[-1].get('data',{}).get('text/plain'))[:300])
  if p==draft:
   nb.write(book,p)
   sp.run(cmd+['--record',p],check=True)
   sp.run(cmd+['--check'],check=True)
