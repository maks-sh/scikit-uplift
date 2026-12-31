from pathlib import Path
import re
blue,gold,purple,green,orange='#386dd4','#bd7700','#8344b7','#498828','#cc600c'
for lang in ['en','zh-cn']:
 def L(en,zh):return en if lang=='en' else zh
 for kind,name in [('x','xlearn56'),('r','rlearn57'),('dr','drlearn58')]:
  g=[]
  def t(x,y,v,c='#111',n=27,head=False):
   v=re.sub(r'_(\w+)',lambda m:f'<tspan dy="7" font-size="{n*.69:g}">{m[1]}</tspan><tspan dy="-7">&#8203;</tspan>',v)
   g.append(f'<text x="{x}" y="{y}" font-size="{n}" fill="{c}" font-style="{"normal" if head else "italic"}" text-anchor="{"start" if head else "middle"}">{v}</text>')
  def title(y,a,b):t(16,y,L(a,b),n=30,head=True)
  def dots(x,y,c,diag=0):
   for i in [-1,0,1]:g.append(f'<circle cx="{x+i*diag}" cy="{y+i*7}" r="2.3" fill="{c}"/>')
  def par(x,y,k):
   g.append(f'<path d="M{x} {y-52}q{18*k} 52 0 104" stroke="#111" stroke-width="3" fill="none"/>')
  def X(x,y,r,label):
   for dx,j in [(-65,'1'),(65,'d')]:
    t(x+dx,y-28,'x_1'+j,blue);t(x+dx,y+43,'x_'+r+j,blue);dots(x+dx,y,blue)
   for dy in [-34,37]:t(x,y+dy,'⋯',blue)
   dots(x,y,blue,7);t(x,y+84,label,blue,24)
  def vec(x,y,r,v,c,label):
   t(x,y-28,v+'_1',c);dots(x,y,c);t(x,y+43,v+'_'+r,c);t(x,y+84,label,c,24)
  def fit(x,y,model,r,suffix,target='y',weights=False):
   t(x+67,y+9,model+' = fit',n=29);par(x+147,y,-1)
   X(x+254,y,r,'X_'+suffix);t(x+367,y+8,',',n=34)
   vec(x+417,y,r,target,gold if target=='y' else purple,target.upper()+'_'+suffix)
   if weights:
    t(x+464,y+8,',',n=34);vec(x+521,y,r,'s',orange,'s_train')
   par(x+(580 if weights else 474),y,1)
  def pred(x,y,v):
   t(x-186,y+9,v,n=29);par(x-110,y,-1);X(x,y,'m','X_test');par(x+110,y,1)
  if kind=='r':
   title(36,'Fitting the visit model on the training folds','在训练折上拟合访问模型')
   fit(0,115,'m','p','fold')
   t(733,87,'Ỹ = Y − m(X)',n=30);t(733,135,'W̃ = W − e(X)',n=30)
   t(733,182,L('Residuals on held-out rows','留出折上的残差'),n=23)
   title(258,'Training on all folds','汇总各折，训练效应模型')
   fit(25,345,'F','n','train','d',True)
   t(797,332,'D = Ỹ / W̃',purple,31);t(797,393,'s = W̃²',orange,31)
  else:
   title(36,* (('Training the visit models','训练访问模型') if kind=='x' else ('Fitting the visit models on the training folds','在训练折上拟合访问模型')))
   for x,i,r in [(0,'1','p'),(500,'0','q')]:
    fit(x,115,('P' if kind=='x' else 'm')+'_'+i,r,i)
   if kind=='x':
    title(253,'Training the effect models','训练效应模型')
    t(250,300,'D_1 = Y_1 − P_0(X_1)',purple,30);t(750,300,'D_0 = P_1(X_0) − Y_0',purple,30)
    fit(0,375,'F_1','p','1','d');fit(500,375,'F_0','q','0','d')
   else:
    title(249,'Correcting held-out predictions','修正留出折预测')
    for x,i,w,e in [(250,'1','W','e'),(750,'0','(1 − W)','1 − e')]:
     t(x-80,310,f'S_{i} = m_{i} + {w} ×')
     t(x+105,288,'Y − m_'+i);t(x+105,329,e)
     g.append(f'<path d="M{x+44} 300h122" stroke="black" stroke-width="2"/>')
    title(382,'Training on all folds','汇总各折，训练效应模型')
    fit(20,460,'F','n','train','d');t(755,469,'D = S_1 − S_0',purple,33)
  y={'x':605,'r':570,'dr':684}[kind]
  title(y-82,'Predicting uplift'+(' with equal weights' if kind=='x' else ''),'等权预测增量' if kind=='x' else '预测增量')
  if kind=='x':
   pred(287,y,'0.5 × F_1');t(442,y+9,'+',n=36);pred(718,y,'0.5 × F_0');x=862
  else:pred(500,y,'F.predict');x=676
  t(x,y+9,'=',n=35);par(x+56,y,-1);vec(x+88,y,'m','u',green,'uplift');par(x+120,y,1)
  svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1010 {y+107}" font-family="Times New Roman, Times, PingFang SC, serif"><rect width="100%" height="100%" fill="white"/>\n'+'\n'.join(g)+'\n</svg>\n'
  (Path('images')/L('','zh-cn')/(name+'_overview.svg')).write_text(svg)
