from fit import *
from scipy.ndimage import maximum_filter
def make(ind):
 a,b,x1,x2=windows[ind]
 x1,x2=[(605,690),(607,690),(580,680),(592,690),(592,690),(602,680),(592,710),(590,723),(473,700),(306,710),(303,710)][ind]
 q=A[a*60:b*60,:,x1-300:x2-300]
 f=np.clip((q.astype(np.float32)-np.percentile(q[::5],25,axis=0)-10)/75,0,1).astype('float32')
 f=np.stack([c.GaussianBlur(i,(13,13),2.7)[::3,::3] for i in f])
 # apex slope px/sec
 v=[(0,20),(25,65),(42,71),(15,65),(22,74),(0,40),(0,78),(-30,60),(110,175),(226,340),(230,370)][ind]
 x0,xh=[(635,661),(631,662),(617,645),(617,655),(617,655),(627,665),(616,679),(620,698),(555,622),(454,560),(443,558)][ind]
 y0,yh=[(420,485),(420,478),(426,465),(412,472),(420,470),(418,477),(410,465),(405,484),(396,460),(397,460),(400,460)][ind]
 base=410 if ind<9 else 445
 cand=[]
 for vx in np.arange(v[0],v[1]+6,12 if ind<8 else 22):
  t=np.arange(-32,31,2)/60
  x=np.round((vx*t+vx*.065*t**2)/3).astype(int)
  y=np.round((base*t*t+48*t**3)/3).astype(int)
  score=np.zeros((len(f),int((yh-y0)/3)+1,int((xh-x0)/3)+1),np.float32)
  sx=round((x0-x1)/3);sy=round((y0-350)/3)
  for dt,dx,dy in zip(np.arange(-32,31,2),x,y):
   l=max(0,-sx-dx);r=min(score.shape[2],f.shape[2]-sx-dx)
   n=min(score.shape[1],(180 if ind<8 else 225)//3-sy-dy)
   if dt>0:n=min(n,180//3-sy-dy)
   if r<=l or n<=0:continue
   score[max(-dt,0):len(f)-max(dt,0),:n,l:r]+=f[max(dt,0):len(f)+min(dt,0),sy+dy:sy+dy+n,sx+dx+l:sx+dx+r]
  mask=(score==maximum_filter(score,size=(3,3,3)))&(score>2.7)
  for k,j,i in np.argwhere(mask):
   cand.append([k,j+sy,i+sx,vx,score[k,j,i]])
 ca=np.array(cand)
 T=np.arange(-33,33);t=T/60
 xs=ca[:,2,None]+np.round(ca[:,3,None]*(t+.065*t*t)/3)
 ys=ca[:,1,None]+np.round((base*t*t+48*t**3)/3)
 ts=ca[:,0,None]+T
 m=(xs>=0)&(xs<f.shape[2])&(ys<((180 if ind<8 else 225)/3))&((ys<60)|(T<0))&(ts>=0)&(ts<len(f))
 ts,xs,ys=[np.where(m,k,0).astype(int) for k in (ts,xs,ys)]
 def getvals():
  vals=f[ts,ys,xs]*m
  return vals.sum(1)/(np.maximum(m.sum(1),41))**.67
 init=getvals(); tracks=[]
 while True:
  vals=getvals()
  n=np.argmax(vals)
  if vals[n]<.20:break
  k,j,i,vx,_=ca[n]
  tracks.append([k/60+a,350+j*3,x1+i*3,vx,round(vals[n],2),round(init[n],2)])
  for u,y,x in zip(ts[n,m[n]],ys[n,m[n]],xs[n,m[n]]):
   f[u,y-3:y+4,max(0,x-2):x+3]=0
 tracks=np.array(sorted(tracks))
 np.savetxt('v%d.txt'%ind,tracks,fmt='%.3f %d %d %d %.2f %.2f')
 print(ind,len(tracks),[int(sum(tracks[:,4]>=r)) for r in [.38,.5,.65,.8]],flush=True)
if __name__=='__main__':
 for i in range(11):make(i)
