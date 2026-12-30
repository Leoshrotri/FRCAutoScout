from plot import *
from scipy.optimize import least_squares
f=D[(D[:,2]<525)&(D[:,1]<700)&(D[:,5]>20)]
f[:,0]/=60
for a,b in [(13,34),(37,42),(84,89),(130,135),(158,167)]:
 d=f[(f[:,0]>a)&(f[:,0]<b)]
 while True:
  best=0
  l=d[(d[:,1]<410)&(d[:,2]<460)][::3]
  for t,x,y,*_ in l:
   r=d[(d[:,0]>t+.17)&(d[:,0]<t+.69)&(d[:,1]>x+90)&(d[:,2]<510)][::3]
   for tt,xx,yy,*_ in r:
    vx=(xx-x)/(tt-t)
    if not 340<vx<830:continue
    for g in [460,590]:
     vy=(yy-y)/(tt-t)-g*(tt-t)
     dt=d[:,0]-t
     mask=(abs(d[:,1]-x-vx*dt)<16)&(abs(d[:,2]-y-vy*dt-g*dt**2)<14)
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
  print(" ".join("%.2f:%d,%d"%(s[0],s[1],s[2]) for s in sel[::6]),end=" -> ")
  print('%.2f x%.0f (%d,%.0f-%.0f) vx%d'%(t+tm,x+tm*vx,best,sel[:,1].min(),sel[:,1].max(),vx),flush=True)
