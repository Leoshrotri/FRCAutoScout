from vis import *
from scipy.ndimage import maximum_filter
windows=[(15,37),(38,43),(43,52),(70,82),(82,89),(89,101),(120,136),(136,153),(155,167),(167,181)]
def make(ind):
 a,b=windows[ind]
 q=A[a*30:b*30,:,:]
 f=np.clip((q.astype(np.float32)-np.percentile(q[::5],25,axis=0)-10)/75,0,1).astype('float32')
 f=np.stack([c.GaussianBlur(i,(13,13),2.7)[::3,::3] for i in f])
 cand=[]
 T=np.arange(-19,18);t=T/30
 for vx in np.arange(80,-581,-20):
  sx=max(15,round((1210-vx*.46-1116)/3));sy=29
  end=min(171,round((1370-vx*.42-1116)/3))
  x=np.round((vx*t-vx*.06*t**2)/3).astype(int)
  y=np.round((409*t*t+30*t**3)/3).astype(int)
  score=np.zeros((len(f),42,end-sx+1),np.float32)
  for dt,dx,dy in zip(T,x,y):
   l=max(0,-sx-dx);r=min(score.shape[2],f.shape[2]-sx-dx)
   n=min(score.shape[1],(236 if dt>=0 else 284)//3-sy-dy)
   if r<=l or n<=0:continue
   score[max(-dt,0):len(f)-max(dt,0),:n,l:r]+=f[max(dt,0):len(f)+min(dt,0),sy+dy:sy+dy+n,sx+dx+l:sx+dx+r]
  mask=(score==maximum_filter(score,size=(3,3,3)))&(score>1.8)
  k,j,i=np.where(mask)
  cand.extend(zip(k,j+sy,i+sx,[vx]*len(k),score[k,j,i]))
 ca=np.array(cand)
 xs=ca[:,2,None]+np.round(ca[:,3,None]*(t-.06*t*t)/3)
 ys=ca[:,1,None]+np.round((409*t*t+30*t**3)/3)
 ts=ca[:,0,None]+T
 m=(xs>=0)&(xs<f.shape[2])&(ys<95)&((ys<79)|(T<0))&(ts>=0)&(ts<len(f))
 ts,xs,ys=[np.where(m,k,0).astype(int) for k in (ts,xs,ys)]
 def getvals():
  vals=f[ts,ys,xs]*m
  return vals.sum(1)*2/(np.maximum(m.sum(1)*2,41))**.67
 init=getvals(); tracks=[]
 while True:
  vals=getvals()
  n=np.argmax(vals)
  if vals[n]<.208:break
  k,j,i,vx,_=ca[n]
  tracks.append([k/30+a,300+j*3,1116+i*3,vx,round(vals[n],2),round(init[n],2)])
  for u,y,x in zip(ts[n,m[n]],ys[n,m[n]],xs[n,m[n]]):
   f[u,y-3:y+4,max(0,x-3):x+4]=0
 tracks=np.array(sorted(tracks))
 np.savetxt('w%d.txt'%ind,tracks,fmt='%.3f %d %d %d %.2f %.2f')
 print(ind,len(tracks),[int(sum(tracks[:,4]>=r)) for r in [.38,.5,.65,.8,1,1.3,1.6]],flush=True)
if __name__=='__main__':
 for i in [4,6,9,3,7,2,1,5,0,8]:make(i)
