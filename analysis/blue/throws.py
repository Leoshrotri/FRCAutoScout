from vis import *
from scipy.ndimage import maximum_filter
for a,b in [(15,36),(38,52),(70,100),(120,153),(153,180)]:
 q=A[a*30:b*30,:215,:]
 base=np.percentile(q[::6],25,axis=0).astype('float32')
 D=[]
 for j,k in enumerate(q):
  g=c.GaussianBlur(k-base,(13,13),2.7)
  y,x=np.where((g==c.dilate(g,np.ones((13,13),np.uint8)))&(g>23))
  D.extend(zip([j/30+a]*len(y),x+1116,y+300,g[y,x]))
 d=np.array(D)
 while True:
  best=0
  l=d[(d[:,1]>1540)&(d[:,2]<425)][::2]
  for t,x,y,_ in l:
   r=d[(d[:,0]>t+.17)&(d[:,0]<t+.75)&(d[:,1]<x-90)&(d[:,2]<445)][::2]
   for tt,xx,yy,_ in r:
    vx=(xx-x)/(tt-t)
    if not -825<vx<-310:continue
    for g in [460,570]:
     vy=(yy-y)/(tt-t)-g*(tt-t)
     dt=d[:,0]-t
     mask=(abs(d[:,1]-x-vx*dt)<14)&(abs(d[:,2]-y-vy*dt-g*dt**2)<14)
     score=mask.sum()
     if score>best:best=score;data=(t,x,y,vx,vy,g,mask)
  if best<8:break
  t,x,y,vx,vy,g,mask=data
  sel=d[mask];d=d[~mask]
  dt=sel[:,0]-t
  vx,x=np.polyfit(dt,sel[:,1],1)
  g,vy,y=np.polyfit(dt,sel[:,2],2)
  if g<300 or g>800:g=520;vy,y=np.polyfit(dt,sel[:,2]-g*dt**2,1)
  tm=(-vy+np.sqrt(vy**2+4*g*(548-y)))/(2*g)
  print('%.2f x%.0f (%d,%.0f-%.0f) vx%d'%(t+tm,x+tm*vx,best,sel[:,1].min(),sel[:,1].max(),vx),flush=True)
