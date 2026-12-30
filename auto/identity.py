import numpy as np
from collections import Counter
from reader import number_scores

def decode(a):
 s=''
 for i in a:
  if i==10:break
  s+=str(i)
 return s

def identify(d,team):
 r=d['rows'];l=d['nums'];h=d['hubs']
 txt=np.array([decode(a) for a in l.argmax(2)])
 scores=number_scores(l,[int(team)])[:,0]
 read=(txt==team)&(scores>-4.0)
 sparse=read.sum()<12
 hints=(scores>-3.7)
 if read.sum()<3 or (sparse and max(scores)<-1.0) or hints.sum()<6 or np.ptp(r[hints,0])<.45:raise ValueError('Too few clear reads of that team number. Check the number and use a sharper wide view.')
 color=np.sign(r[read,6].sum())
 if color==0:raise ValueError('Could not establish alliance color.')
 roster=[team]
 rank=Counter(txt[(r[:,6]==color)&(l.max(2).sum(1)<0)&(l.max(2).sum(1)>-1.6)])
 for name,k in rank.most_common():
  if len(name)<2 or name[0]=='0' or name in roster:continue
  if len(roster)>=3 or k<6:break
  roster.append(name)
 z=number_scores(l,list(map(int,roster)))
 if len(roster)>1 and not sparse:
  others=z[:,1:].max(1)
  margin=scores-others
  votes=np.clip(margin/7,-1,1)*np.clip(1+(np.maximum(scores,others)+2)/9,0,1)
  votes[others>-1]=-1
 else:
  votes=np.clip((scores+7)/5,0,1)
  votes[(scores<-13)&(l.max(2).sum(1)>-4)]=-.8
  if sparse and len(roster)>1:
   rivals=z[:,1:].max(1)
   votes-=np.clip((rivals+7)/6,0,1)
   roster=[team]
 votes[read]=1
 # Score appearance with nearest confident bumper examples of both classes.
 sim=d['features'].astype('float32')
 ix=np.where((abs(votes)>.64)&(r[:,6]==color))[0]
 def nearest(mask):
  if not np.any(mask):return np.zeros(len(r))
  return np.max(sim@sim[ix[mask]].T,axis=1)
 appearance=np.clip((nearest(votes[ix]>0)-nearest(votes[ix]<0))*5,-1,1)
 if sparse:
  pos=sim[hints & (r[:,6]==color)]
  if not len(pos):raise ValueError('Ambiguous team colors.')
  appearance=np.clip(((sim@pos.T).max(1)-1.50)*3,-1,1)
  if z.shape[1]>1:
   neg=sim[(rivals>-1.6)&(r[:,6]==color)]
   if len(neg):
    appearance-=np.clip(((sim@neg.T).max(1)-(sim@pos.T).max(1)) * 4,0,1)

 evidence=2.9*votes+appearance*.86+.27*(r[:,6]==color)-2.5*(r[:,6]==-color)+.45*(r[:,5]-.6)
 # Max-sum tracking with cost for abrupt movement, missing detections and handoffs.
 value=evidence.copy();prev=np.full(len(r),-1)
 best=-1
 for j,row in enumerate(r):
  tm,x,y,w,height=row[:5]
  lo=np.searchsorted(r[:,0],tm-1.8)
  hi=np.searchsorted(r[:,0],tm-.025)
  if hi==0:continue
  if best<0 or value[hi-1]>value[best]:best=hi-1
  k=np.arange(lo,hi);a=r[k];dt=tm-a[:,0]
  dist=np.hypot((a[:,1]-x),(a[:,2]-y)*1.75)
  cost=.55*(dist/(15+dt*240))**2+.32*abs(a[:,3]-w)/85+.63*np.maximum(dt*6-1,0)
  cand=np.r_[value[k]-cost,value[best]-5,0]
  q=cand.argmax();prev[j]=np.r_[k,best,-1][q];value[j]+=cand[q]
 j=int(np.argmax(value));path=[]
 while j>=0:
  path.append(j);j=prev[j]
 idx=np.array(path[::-1])
 path=r[idx,:5].copy()
 # Use team locations to choose the correct scoring end even on mirrored fields.
 centers=[]
 for mask in [h[:,1]<960,h[:,1]>=960]:
  a=h[mask&(h[:,5]>.24)&(h[:,3]>=36)]
  if len(a)>5:
   from scipy.spatial import cKDTree
   xy=a[:,1:3]/[48,38]
   support=cKDTree(xy).query_ball_point(xy,1,return_length=True)
   a=a[np.linalg.norm(xy-xy[support.argmax()],axis=1)<1.5]
  if len(a)>5:centers.append(np.median(a[:,1:4],axis=0))
 if not centers:raise ValueError('Could not locate a stable hub opening.')
 rim=min(centers,key=lambda a:abs(a[0]-np.median(path[:,1])))
 if abs(np.median(path[:,1])-rim[0])>650:raise ValueError('Could not associate a hub with this team.')
 return path,rim,roster,int(read.sum()),color

def attribute(d,path,rim,arcs,color):
 hx,hy,hw=rim;scale=hw/112
 r=d['rows'];a=d['hubs'];events=[]
 ht=a[(abs(a[:,1]-hx)<hw*.65)&(abs(a[:,2]-hy)<hw*.45),0]
 if not len(ht):return events
 for t,x,y,v,g,quality in arcs:
  if np.min(abs(ht-t))>.7:continue
  if y>=hy or not np.isfinite(quality):continue
  near=path[abs(path[:,0]-t+.59)<.43]
  if not len(near):continue
  def costs(b):
   tm,bx,by,w,h=b[:,:5].T
   dt=np.sqrt(np.maximum(.025,(by-h*.62-y)/g))
   launch=x-v*(dt+.06*dt**2)
   return np.hypot((launch-bx)/np.maximum(hw*.48,w*.52),(tm-t+dt)/.20)
  err=costs(near)
  u=near[err.argmin()]
  if err.min()>1.42:continue
  rivals=r[(abs(r[:,0]-u[0])<.19)&(r[:,6]!=-color)&(np.hypot(r[:,1]-u[1],r[:,2]-u[2])>hw*.57)]
  alt=min(costs(rivals),default=10)
  if alt+.10<err.min():continue
  dt=np.sqrt((hy-y)/(g*1.03))
  end=x+v*(dt-.06*dt**2)
  if abs(end-hx)>hw*.94:continue
  launch=t-np.sqrt(max(.025,(u[2]-u[4]*.62-y)/g))
  events.append([t,x,y,v,g,launch,t+dt,int(abs(end-hx)<hw*.405),int(quality<.69 or alt-err.min()<.38 or err.min()>1),quality])
 return events

def recover(d,path,teams,color,rim):
 """Revisit gaps with partial bumper detections after identifying both partners."""
 if len(teams)<3:return path
 paths=[]
 for team in teams[1:]:
  try:paths.append(identify(d,str(team))[0])
  except ValueError:return path
 r=d['rows'];w=rim[2]
 # Favor detections left unclaimed by the two clear partner tracks.
 candidates=r[(r[:,6]!=-color)&(r[:,1]>rim[0]-5.4*w)&(r[:,1]<rim[0]+5.4*w)]
 gaps=[]
 for a,b in zip(path,path[1:]):
  if b[0]-a[0]<.56 or b[0]-a[0]>35:continue
  group=[]
  for q in candidates[(candidates[:,0]>a[0])&(candidates[:,0]<b[0])]:
   t,x,y,width,h,conf,c=q
   if x<0 or y<rim[1]+w*.46:continue
   if any(np.any((abs(p[:,0]-t)<.21)&(np.hypot(p[:,1]-x,p[:,2]-y)<.57*w)&(p[:,3]>.56*w)) for p in paths):continue
   if c!=color and conf<.17:continue
   if min(t-a[0],b[0]-t)>.8 and width>.66*w and c==0:continue
   if np.hypot(x-a[1],y-a[2])>w*(.7+4.4*(t-a[0])) or np.hypot(x-b[1],y-b[2])>w*(.7+4.4*(b[0]-t)):continue
   group.append(q)
  if not group:continue
  z=np.array(group)
  for t in np.unique(z[:,0]):
   at=z[z[:,0]==t]
   if len(at)!=1:continue
   x,y=at[0,1:3]
   if np.sum((abs(z[:,0]-t)<.8)&(np.hypot(z[:,1]-x,z[:,2]-y)<.64*w))>=3:gaps.append(at[0,:5])
 if not gaps:return path
 p=np.vstack([path,gaps])
 return p[np.argsort(p[:,0])]
