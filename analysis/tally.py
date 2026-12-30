import numpy as np
def shots(name,i,threshold=None):
 d=np.loadtxt(name+str(i)+'.txt')
 if name=='v':
  d=d[(d[:,4]>=(threshold or (.50 if i<8 else .8))) & (d[:,5]>.6)]
  if i==3 or i==6:d=d[(d[:,2]>=630)|(d[:,5]>1.05)]
  if i==5:d=d[d[:,4]>.8]
  if i>=8:d=np.loadtxt('t%d.txt'%i)
  if i==7:d=d[d[:,4]>.6]
 elif name=='p':
  d=d[d[:,4]>=(threshold or .60)]
  d=d[(d[:,5]>.73)]
  keep=[]
  for t,y,x,v,s,r in sorted(d,key=lambda a:-a[4]):
   if not any(abs(t-tt)<.05 and abs(y-yy)<10 and abs(x-xx)<12 for tt,yy,xx,*_ in keep):keep.append([t,y,x,v,s,r])
  d=np.array(sorted(keep))
 t,y,x,v,s,r=d.T
 if name=='v': g=430 if i<9 else 465; fade=1.03
 else: g=[453,475,454,448,454,493,438][i];fade=.956 if i in (1,5) else .979
 cross=np.sqrt((546-y)/g)
 xx=x+v*cross*fade
 return t,xx
if __name__=='__main__':
 for name,n in [('v',11),('p',7)]:
  for i in range(n):
   t,xx=shots(name,i)
   print(name,i,len(t),sum((xx>=597)&(xx<=695)),' '.join(str(int(x)) for x in xx))
