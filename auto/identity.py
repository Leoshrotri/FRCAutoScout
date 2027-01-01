import numpy as np
from collections import Counter
from reader import number_scores

def decode(a):
 s=''
 for i in a:
  if i==10:break
  s+=str(i)
 return s

def separate_views(d):
 # Require simultaneous detections in two dense bands separated by empty space.
 r=d['rows']
 for cut in range(650,851,25):
  top=r[:,2]<cut
  if min(top.sum(),(~top).sum())<.12*len(r):continue
  if np.mean(abs(r[:,2]-cut)<55)>.012:continue
  if len(np.intersect1d(r[top,0],r[~top,0]))<20:continue
  if np.median(d['hubs'][:,2])>=cut:continue
  d['aux']={k:d[k][~top] for k in ('rows','nums','features')}
  for k in ('rows','nums','features','patch'):d[k]=d[k][top]
  d['hubs']=d['hubs'][d['hubs'][:,2]<cut]
  break

def corroborated(r,mask):
 from scipy.spatial import cKDTree
 keep=np.zeros(len(r),bool)
 a=r[mask,:3]/[.72,115,74]
 if len(a):
  groups=cKDTree(a).query_ball_point(a,1)
  keep[mask]=[np.ptp(a[g,0])>.1 for g in groups]
 return keep

def identify(d,team):
 r=d['rows'];l=d['nums'];h=d['hubs']
 txt=np.array([decode(a) for a in l.argmax(2)])
 scores=number_scores(l,[int(team)])[:,0]
 read=(txt==team)&(scores>-4.0)
 sparse=read.sum()<12
 hints=(scores>-3.7)
 from memory import seeds
 pooled=seeds(d,team) if sparse else None
 if pooled is None and (read.sum()<3 or (sparse and max(scores)<-1.0) or hints.sum()<6 or np.ptp(r[hints,0])<.45):raise ValueError('Too few clear reads of that team number. Check the number and use a sharper wide view.')
 anchors=corroborated(r,read&(scores>-2))
 if pooled is not None:anchors|=pooled
 if anchors.sum()<3:raise ValueError('Could not confirm repeated bumper reads along the same track.')
 color=np.sign(r[anchors,6].sum())
 aux=d.get('aux')
 if aux:
  ar=aux['rows']
  ac=ar[corroborated(ar,number_scores(aux['nums'],[int(team)])[:,0]>-1.5),6]
  # Independent close-up votes break ambiguous wide-view color calls.
  if len(ac)>=8 and abs(ac.sum())>.4*np.count_nonzero(ac) and abs(r[anchors,6].mean())<.5:
   color=np.sign(ac.sum())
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
 votes[read]=.25
 votes[anchors]=1
 # Score appearance with nearest confident bumper examples of both classes.
 sim=d['features'].astype('float32')
 # Low-resolution edge layout supplements color when numbers turn away.
 import cv2
 gray=d['patch'].astype('float32').mean(3)
 edges=np.array([cv2.resize(abs(cv2.Sobel(a,cv2.CV_32F,1,0))+abs(cv2.Sobel(a,cv2.CV_32F,0,1)),(7,5),interpolation=cv2.INTER_AREA).ravel() for a in gray])
 edges-=edges.mean(1,keepdims=True)
 edges/=np.maximum(1,np.linalg.norm(edges,axis=1,keepdims=True))
 sim=np.hstack([sim,.65*edges])
 ix=np.where(anchors|corroborated(r,(votes<-.64)&(r[:,6]==color)))[0]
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

 # Compare against confirmed examples of every readable robot, including opponents.
 good=corroborated(r,(txt!=team)&(np.char.str_len(txt)>=3)&(l.max(2).sum(1)>-1.6))
 def affinity(mask):
  if not mask.any():return np.zeros(len(r))
  a=sim@sim[mask].T
  k=min(4,a.shape[1])
  return np.partition(a,-k,axis=1)[:,-k:].mean(1)
 likeness=affinity(anchors)-affinity(good)
 evidence=2.9*votes+appearance*1.35+.24*(r[:,6]==color)-1.9*((r[:,6]==-color)&~anchors)+.45*(r[:,5]-.6)
 # A partial read can extend an existing track but cannot establish it.
 partial=np.array([len(t)==len(team)+1 and any(t[:i]+t[i+1:]==team for i in range(len(t))) for t in txt])
 partial|=np.array([len(t)==len(team) and sum(x!=y for x,y in zip(t,team))==1 and t not in roster for t in txt])
 evidence+=np.clip(likeness*4,-.55,.65)
 evidence[~anchors]=np.minimum(evidence[~anchors],1.3)
 evidence[(txt!=team)&(l.max(2).sum(1)>-1.2)&(np.char.str_len(txt)>=3)]=-6
 evidence[partial]=np.maximum(evidence[partial],.95)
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
  cand=np.r_[value[k]-cost,value[best]-(5 if anchors[j] else 10),0]
  q=cand.argmax();prev[j]=np.r_[k,best,-1][q];value[j]+=cand[q]
 j=int(np.argmax(value));path=[]
 while j>=0:
  path.append(j);j=prev[j]
 idx=np.array(path[::-1])
 # A disconnected track needs its own confirmed identity.
 chunks=np.split(idx,np.where((np.diff(r[idx,0])>1.8)|(np.linalg.norm(np.diff(r[idx,1:3],axis=0),axis=1)>50+310*np.diff(r[idx,0])))[0]+1)
 valid=[]
 for q in chunks:
  support=(scores[q]>-6)&(votes[q]>0)
  if anchors[q].any() or (len(q)>=4 and (support.sum()>=2 or (likeness[q]>.065).sum()>=3)):valid.append(q)
 if not valid:raise ValueError('No confirmed robot track.')
 idx=np.concatenate(valid)
 path=r[idx,:5].copy()
 d['confirmed']=set(r[idx[anchors[idx]],0])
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
 return path,rim,roster,int(anchors.sum()),color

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
  inferred=u[0] not in d.get('confirmed',set())
  if err.min()>(1.23 if inferred else 1.42):continue
  if (u[1]-hx)*np.sign(hx-960)<-.65*hw:continue
  # Compare the same launch against separately tracked alliance partners.
  competition=10.
  for partner,confirmed in d.get('partners',[]):
   subset=partner[abs(partner[:,0]-t+.59)<.43]
   if len(subset):
    e=costs(subset)
    competition=min(competition,e.min()+(.22 if subset[e.argmin(),0] not in confirmed else 0))
  if competition<=err.min()+(.22 if inferred else 0)+.08:continue
  rivals=r[(abs(r[:,0]-u[0])<.19)&(r[:,6]!=-color)&(np.hypot(r[:,1]-u[1],r[:,2]-u[2])>hw*.57)]
  alt=min(costs(rivals),default=10)
  if alt<err.min()+(.22 if inferred else .0):continue
  dt=np.sqrt((hy-y)/(g*1.03))
  end=x+v*(dt-.06*dt**2)
  if abs(end-hx)>hw*.94:continue
  launch=t-np.sqrt(max(.025,(u[2]-u[4]*.62-y)/g))
  events.append([t,x,y,v,g,launch,t+dt,int(abs(end-hx)<hw*.405),int(inferred or quality<.69 or alt-err.min()<.38 or err.min()>1),quality,int(inferred)])
 return events

def recover(d,path,teams,color,rim):
 """Bridge only bounded gaps with compatible endpoints and no rival conflict."""
 # Follow short, stationary track ends in either direction. A single
 # ambiguous detection must not displace a robot across the field.
 gaps=[]
 r=d['rows'];w=rim[2]
 labels=np.array([decode(a) for a in d['nums'].argmax(2)],dtype=str)
 other=(labels!=teams[0])&(np.char.str_len(labels)>=3)&(d['nums'].max(2).sum(1)>-1.6)
 for seq,sign in ((path,1),(path[::-1],-1)):
  for j,a in enumerate(seq):
   if j+1<len(seq) and abs(seq[j+1,0]-a[0])<3.5:continue
   recent=seq[:j+1]
   recent=recent[abs(recent[:,0]-a[0])<.85]
   if len(recent)<3 or np.ptp(recent[:,1])>.55*w or np.ptp(recent[:,2])>.37*w:continue
   for t in np.unique(r[(sign*(r[:,0]-a[0])>0)&(sign*(r[:,0]-a[0])<1.55),0])[::sign]:
    k=np.where((r[:,0]==t)&(np.hypot(r[:,1]-a[1],1.6*(r[:,2]-a[2]))<.48*w))[0]
    if len(k)>1 or other[k].any():break
    if len(k):gaps.append(r[k[0],:5])
    elif abs(t-a[0])<1.1:
     # Briefly hold a stationary position only if multiple flights
     # independently trace back to this location.
     arcs=d.get('flights')
     if arcs is None or not len(arcs):continue
     peak,x,y,v,g,quality=arcs.T
     dt=np.sqrt(np.maximum(.025,(a[2]-.62*a[4]-y)/g))
     dx=abs(x-v*(dt+.06*dt**2)-a[1])
     hits=peak[(dx<.45*w)&(abs(peak-dt-t)<.34)&(quality>.8)]
     if len(hits)>=3 and np.ptp(hits)>.12:gaps.append(np.r_[t,a[1:]])
 for a,b in zip(path,path[1:]):
  dt=b[0]-a[0]
  dist=np.linalg.norm(a[1:3]-b[1:3])
  if dt<.32 or dt>3.5 or dist>w*(.72 if dt>1.25 else 1.65):continue
  if max(a[3],b[3])>1.8*min(a[3],b[3]):continue
  candidates=r[other&(r[:,0]>a[0])&(r[:,0]<b[0])]
  bridge=np.linspace(a,b,int(np.ceil(dt*6))+1)[1:-1]
  if any(np.any((abs(candidates[:,0]-q[0])<.17)&(np.linalg.norm(candidates[:,1:3]-q[1:3],axis=1)<.55*w)) for q in bridge):continue
  gaps=[q for q in gaps if not a[0]<q[0]<b[0]]
  gaps.extend(bridge)
 p=np.vstack([path,gaps]) if gaps else path
 return p[np.unique(p[:,0],return_index=True)[1]]

def burst_context(d,path,rim,arcs,color,events):
 """Recover a missing flight only between similar, already attributed flights."""
 if len(events)<3 or len(d.get('partners',[]))!=2:return events
 tracks=[(path,d['confirmed']),*d['partners']]
 groups=[events]
 for j,(p,confirmed) in enumerate(tracks[1:],1):
  other=dict(d,confirmed=confirmed,partners=tracks[:j]+tracks[j+1:])
  groups.append(attribute(other,p,rim,arcs,color))
 claimed={tuple(e[:5]) for group in groups for e in group}
 samples=[np.array(group) for group in groups]
 hx,hy,hw=rim
 extra=[]
 for t,x,y,v,g,q in arcs:
  if (t,x,y,v,g) in claimed or q<.75 or y>=hy or not np.isfinite(q):continue
  if np.min(abs(d['hubs'][:,0]-t))>.7:continue
  dt=np.sqrt((hy-y)/(g*1.03))
  end=x+v*(dt-.06*dt**2)
  if abs(end-hx)>.94*hw:continue
  def neighbors(a):
   if not len(a):return []
   diff=(a[:,:4]-[t,x,y,v])/[1.15,.42*hw,.37*hw,.85*hw]
   return a[np.linalg.norm(diff,axis=1)<1,0]
  hits=neighbors(samples[0])
  if len(hits)<3 or min(hits)>=t or max(hits)<=t:continue
  if any(len(neighbors(a)) for a in samples[1:]):continue
  near=path[abs(path[:,0]-t+.59)<.43]
  if not len(near):continue
  tm,bx,by,w,h=near.T
  rise=np.sqrt(np.maximum(.025,(by-h*.62-y)/g))
  err=np.hypot((x-v*(rise+.06*rise**2)-bx)/np.maximum(hw*.48,w*.52),(tm-t+rise)/.2)
  k=err.argmin()
  if err[k]>1.65 or (bx[k]-hx)*np.sign(hx-960)<-.65*hw:continue
  extra.append([t,x,y,v,g,t-rise[k],t+dt,int(abs(end-hx)<hw*.405),1,q,1])
 return sorted(events+extra,key=lambda e:e[0])
