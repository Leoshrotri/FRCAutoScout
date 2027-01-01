"""Separate overlapping streams in high-resolution split-screen broadcasts.
Normalize the field to a common hub position and sample both halves of flights.
No match timestamps, team-specific calibration or reviewed counts are used.
"""
from scipy.optimize import linear_sum_assignment
import numpy as np
import cv2 as cv

def legs(video,rim,cache):
 if cache.exists():
  with np.load(cache) as f:return f['up'],f['down']
 f=frame_points(video,rim,cache.with_suffix('.points.npz'))
 back={-i:a for i,a in f.items()}
 result=[]
 for direction,levels in [(-1,[365,340,320,305,290,280,265,255,240,230,215,205,190]),(1,[263,250,245,235,225,215,205,195,185,175,165])]:
  raw=[row for h in levels for row in collect(f,back,h,direction)]
  result.append(merge(raw,direction).reshape(-1,6))
 np.savez_compressed(cache,up=result[0],down=result[1])
 return result

def track(f,t,x,y,sign=-1):
 pts=[[t,x,y]];vx=5 if t<0 else -6;vy=sign*13
 for k in range(t+1,t+19):
  p=f.get(k)
  if p is None:continue
  dt=k-pts[-1][0]
  if dt>3:break
  pred=pts[-1][1:]+np.array([vx,vy])*dt
  d=np.linalg.norm(p-pred,axis=1)
  if d.min()>(10 if len(pts)<2 else 7):continue
  nxt=p[d.argmin()]
  if len(pts)==1 and (nxt[1]-y)*sign<5:break
  pts.append([k,*nxt])
  a=pts[max(0,len(pts)-5)]
  vx,vy=(nxt-a[1:])/(k-a[0]);vy+=.75
 return np.array(pts)

def collect(f,back,level,sign):
 out=[]
 for t,p in f.items():
  for x,y in p[p[:,1]>=level]:
   if abs(y-level)>40 or x<(1480 if sign==-1 else 1310):continue
   # trace upwards from either side of peak
   rev=sign==1
   a=track(back,-t,x,y) if rev else track(f,t,x,y)
   if len(a)<6 or a[1,2]>=level or a[1,0]-a[0,0]>2:continue
   z=(a[:,0]-a[0,0])/60
   vx=np.polyfit(z,a[:,1],1)[0];g,vy,_=np.polyfit(z,a[:,2],2)
   if vy>-310 or abs(vx)>1100:continue
   if len(a)<9 and (g<100 or g>2100 or np.std(a[:,1]-vx*z)>3):continue
   out.append([t,x,y,vx,vy,g,len(a),set(map(tuple,a))])
 return np.array(out)

def merge(a,sign):
 out=[];level=275 if sign<0 else 226
 occupied=set()
 for i,x,y,v,b,g,n,trace in sorted(a,key=lambda z:-z[6]):
  if len(trace & occupied)>max(2,n*.35):continue
  if b>=-340 or abs(v)>850:continue
  g=np.clip(g,420,1200)
  dt=(level-y)/b
  disc=b*b+4*g*(level-y)
  if disc<=0:continue
  dt=(-b-np.sqrt(disc))/(2*g)
  t=i/60-dt*sign;x=x+dt*v
  if any(abs(t-q[0])<.026 and abs(x-q[1])<17 for q in out):continue
  occupied.update(trace)
  out.append([t,x,v,b+2*g*dt,g,n])
 return np.array(sorted(out))


def clusters(rows):
 # Split concurrent streams by direction and position as well as time.
 groups=[]
 for q in rows:
  candidates=[]
  for group in reversed(groups):
   if q[0]-group[-1][0]>.46:continue
   center=np.median(group[-10:],axis=0)
   distance=np.hypot((q[1]-center[1])/99,(q[2]-center[2])/155)
   if distance<1.25:candidates.append((distance,len(candidates),group))
  if candidates:min(candidates)[2].append(q)
  else:groups.append([q])
 return [np.array(a) for a in groups if len(a)>=4 and a[-1][0]-a[0][0]>.09]

def associate(up,down):
 # Each descent can support only one rise, including across simultaneous volleys.
 groups=clusters(up)
 if not groups:return [],clusters(down)
 raw=np.vstack(groups)
 t,x,v,b,g,n=raw.T
 cross=t+(-b+np.sqrt(np.maximum(0,b*b-196*g)))/(2*g)
 predicted=x+v*(cross-t)
 cost=np.hypot((cross[:,None]-down[:,0])/.19,(predicted[:,None]-down[:,1])/92)
 cost+=abs(v[:,None]+down[:,2])/265
 cost[abs(v[:,None]+down[:,2])>235]=100
 ii,jj=linear_sum_assignment(np.minimum(cost,3))
 pairs={i:j for i,j in zip(ii,jj) if cost[i,j]<2.35}
 streams=[];offset=0
 for group in groups:
  batch=[]
  for k,(time,x0,speed,vy,G,length) in enumerate(group):
   j=pairs.get(offset+k)
   if j is not None:
    end,x1,vel,fall,_,_=down[j]
    end+=37/-fall;x1-=vel*37/-fall
   else:
    end=cross[offset+k]+.06;x1=x0+speed*(end-time)
   if end-time<.28:continue
   peak=(time+end)/2;dt=end-peak
   vx=(x1-x0)/(2*dt);y=263-G*dt**2*(1+.028*dt)
   release=peak-np.sqrt(max(.025,(420-y)/G))
   batch.append([peak,(x1+x0)/2+vx*.06*dt**2,y,vx,G,release,end,int(abs(x1-1457)<70),1,length,1,int(j is not None)])
  streams.append((group,batch))
  offset+=len(group)
 remaining=np.delete(down,list(pairs.values()),axis=0)
 return streams,clusters(remaining)

def descent_only(group):
 batch=[]
 for t,x,v,vy,g,n in group:
  g=np.clip(g,550,1000);end=t+37/-vy
  touchdown=x-v*(end-t);peak=t+vy/(2*g);dt=end-peak
  y=263-g*dt**2*(1+.028*dt)
  release=peak-np.sqrt(max(.025,(345-y)/g))
  batch.append([peak,touchdown+v*dt*(1-.06*dt),y,-v,g,release,end,
                int(abs(touchdown-1457)<70),1,n,1,0])
 return batch

def analyze_streams(d,team,color,rim,path,inset,up,down):
 from identity import decode,number_scores
 from collections import Counter
 side=1 if rim[0]>960 else -1
 def canonical(x):return 1460+(x-rim[0])*side
 r=d['rows'];words=np.array([decode(a) for a in d['nums'].argmax(2)])
 rank=Counter(words[r[:,6]==color])
 names={s for s,n in rank.items() if len(s)>=3 and n>=12}
 names.add(team)
 ir=inset['rows'];it=np.array([decode(a) for a in inset['nums'].argmax(2)])
 scores=number_scores(inset['nums'],[int(team)])[:,0]
 aux=(ir[:,1]-960)*side>0
 center=np.median(ir[aux,2])
 stream,left=associate(up,down)
 results=[];secondary={};hints=[];audit=[];unassigned=[]
 for group,batch,returning in [(g,b,False) for g,b in stream]+[(g,descent_only(g),True) for g in left]:
  if not batch:continue
  start,stop=group[[0,-1],0]-(1.0 if returning else .16)
  t,x,v,vy,g,n=np.median(group,0)
  # Back-project the stream. Far shots are smaller and appear to accelerate less.
  launch=x+v*.85 if returning else x-v*.16
  depth=1 if (v>355 if returning else g>780) else -1
  if returning and abs(v)<160:depth=-1
  y=250+(.60 if depth<0 else 1.28)*rim[2]
  active=(r[:,0]>=start-.4)&(r[:,0]<=stop+.4)
  nearby=active&(abs(canonical(r[:,1])-launch)<115)&(abs(r[:,2]-y)<92)
  votes=Counter(w for w in words[nearby] if w in names)
  # Look for repeated inset reads or one strong read on a stable track with
  # an independent partial read. Require the correct depth for the stream.
  window=aux&(ir[:,0]>=start-.55)&(ir[:,0]<=stop+.95)
  compatible=window&((ir[:,2]-center)*depth>=-10)
  strong=compatible&(it==team)&(scores>-2)
  support=False
  for a in ir[strong]:
   close=compatible&(abs(ir[:,1]-a[1])<92)&(abs(ir[:,2]-a[2])<40)
   if abs(a[0]-(start+stop)/2)<1 and len(np.unique(ir[close&(scores>-3.5),0]))>=2 and close.sum()>=3:
    support=True
    for q in ir[close]:
     secondary[q[0]]=q[:5].tolist()
  track=path[(path[:,0]>=start-.35)&(path[:,0]<=stop+.35)]
  neartrack=len(track) and np.mean((abs(canonical(track[:,1])-launch)<105)&(abs(track[:,2]-y)<85))>.4
  rivals=max([v0 for k,v0 in votes.items() if k!=team]+[0])
  direct=votes[team]>=2 and votes[team]>rivals
  # A single generic yellow arc never establishes a hidden shooter.
  other=rivals>=2 and not direct
  off=not direct and not neartrack
  origin='inset' if support and not direct else 'bumper' if direct else 'track' if neartrack else 'unresolved'
  if not support and not direct and not neartrack:
   # Require both other alliance robots to be repeatedly identified elsewhere.
   excluded=Counter(w for w in words[active&~nearby] if w in names and w!=team)
   # OCR variants at the same physical position cannot count as two partners.
   partners=[i for i in np.where(active&~nearby)[0] if excluded[words[i]]>=2]
   apart=any(words[i]!=words[j] and abs(r[i,0]-r[j,0])<.22 and
             np.linalg.norm(r[i,1:3]-r[j,1:3])>rim[2]*.45
             for i in partners for j in partners)
   prior=ir[aux&(it==team)&(ir[:,0]<start)&(ir[:,0]>start-5)]
   if apart and (len(prior)>=2 or (len(group)>=8 and not returning and g>950)) and not other:
    origin='exclusion'
  if other and not direct:origin='other'
  # A high arc with its peak outside the picture has poor launch geometry.
  # Location alone is insufficient in this case.
  if not returning and 275-vy**2/(4*g)<rim[2]*.2 and origin=='track':origin='unresolved'
  if returning and not support and origin!='bumper' and not other:origin='unresolved'
  if returning and abs(v)>355 and not support:origin='unresolved'
  # Reject passes going away from this hub.
  if launch<1360 or (not returning and v>60 and not (support and abs(launch-1460)<90 and sum(e[11] for e in batch)>=len(batch)*.7)):
   origin='unresolved'
  if returning and support:
   # The inset proves presence, not ownership of a second concurrent stream.
   at_origin=active&(abs(canonical(r[:,1])-launch)<100)
   rivals=Counter(w for w in words[at_origin] if w in names and w!=team)
   if max(rivals.values(),default=0)>=2 and not direct:origin='unresolved'
  audit.append([round(float(start),2),round(float(stop),2),len(batch),origin,int(launch),int(y),dict((str(k),int(n)) for k,n in votes.items())])
  accepted=origin not in ('unresolved','other')
  reason=('inset' if support else 'inferred') if off or returning else ''
  if accepted and reason:
   for mark in np.arange(start,stop+.4,.2):
    hints.append([float(mark),float(np.clip(rim[0]+side*(launch-1460),0,1920)),float(y),reason])
  for e in batch:
   e[1]=rim[0]+(e[1]-1460)*side;e[2]+=rim[1]-250;e[3]*=side
   row=np.round(e,4).tolist()+[reason,'descent' if returning else 'paired' if e[11] else 'rise']
   row.append(origin)
   (results if accepted else unassigned).append(row)
 return dict(events=sorted(results),secondary=list(secondary[k] for k in sorted(secondary)),positionHints=hints,
             streamAudit=audit,otherFlights=sorted(unassigned),streamMode=True)

def frame_points(video,rim,cache):
 if cache.exists():
  with np.load(cache) as data:
   return {int(t):xy for t,xy in zip(data['times'],np.split(data['xy'],data['cuts']))}
 v=cv.VideoCapture(str(video))
 fps=v.get(5);scale=1920/v.get(3)
 # Use the same solver on either side of the field.
 sign=1 if rim[0]>960 else -1
 mat=np.array([[scale*sign,0,1460-sign*rim[0]-1300],[0,scale,250-rim[1]]])
 f={}
 for i in range(int(v.get(7))):
  if not v.grab():break
  k=round(i*60/fps)
  if k in f:continue
  a=cv.warpAffine(v.retrieve()[1],mat,(640,440))
  b,g,r=cv.split(a)
  mask=cv.inRange(cv.subtract(cv.min(g,r),b),76,255)&cv.inRange(g,118,255)
  dist=cv.distanceTransform(mask,cv.DIST_L2,3)
  y,x=np.where((dist==cv.dilate(dist,np.ones((11,11),np.uint8)))&(dist>5.2))
  if len(x):
   pts=[]
   for j in np.argsort(-dist[y,x])[:150]:
    if all((px-x[j])**2+(py-y[j])**2>=10**2 for px,py in pts):
     pts.append((int(x[j]),int(y[j])))
   f[k]=np.array(pts)+[1300,0]
 v.release()

 if f:
  np.savez_compressed(cache,times=list(f),xy=np.vstack(list(f.values())).astype(np.int16),cuts=np.cumsum([len(x) for x in f.values()])[:-1])
 return f

def align_frames(report,points,rim):
 """Attach one-to-one pixel observations and check short descending runs at the rim."""
 events=report['events']+report['otherFlights']
 side=1 if rim[0]>960 else -1
 traces=[{} for _ in events]
 active={}
 for i,e in enumerate(events):
  for k in range(round(60*(e[0] if e[13]=='descent' else e[5])),round(60*e[6])+4):
   active.setdefault(k,[]).append(i)
 for k,ids in sorted(active.items()):
  if k not in points:continue
  p=points[k].astype(float)
  p[:,0]=rim[0]+side*(p[:,0]-1460);p[:,1]+=rim[1]-250
  expected=[];pred=[]
  for i in ids:
   t,x,y,v,G=events[i][:5];dt=k/60-t
   pos=np.array([x+v*dt*(1-.06*dt),y+G*dt**2*(1+.028*dt)])
   expected.append(pos)
   prev=traces[i].get(k-1)
   pred.append(pos if prev is None else prev+[v*(1-.12*dt)/60,2*G*dt/60])
  dist=np.linalg.norm(np.array(expected)[:,None]-p,axis=2)
  cost=.25*dist+.75*np.linalg.norm(np.array(pred)[:,None]-p,axis=2)
  cost[dist>43]=100
  rows,cols=linear_sum_assignment(np.minimum(cost,21))
  for j,h in zip(rows,cols):
   if cost[j,h]<21:traces[ids[j]][k]=p[h]
 for e,trace in zip(events,traces):
  contact=round(e[6]*60)
  last=[(k,xy) for k,xy in trace.items() if abs(k-contact)<=6 and k/60>e[0]]
  verdict='projected'
  edge=rim[1]+13
  for (k,a),(l,b) in zip(last,last[1:]):
   if l-k>2 or not a[1]<=edge<=b[1] or b[1]-a[1]<3:continue
   support=[xy for j,xy in last if k-5<=j<k]
   if len(support)<2 or a[1]-support[0][1]<10:continue
   x=a[0]+(b[0]-a[0])*(edge-a[1])/(b[1]-a[1])
   dx=abs(x-(rim[0]-3*side))
   if dx<70:
    verdict='inside';e[7]=1
   elif dx>82:
    verdict='outside';e[7]=0
   else:verdict='borderline'
   break
  # If the glass hides the last few frames, estimate only from a short
  # observed descent towards the opening, never a launch extrapolated alone.
  if verdict=='projected':
   near=[(k,x,y) for k,(x,y) in last if edge-66<=y<=edge+8]
   if len(near)>=3:
    ticks,xs,ys=np.array(near).T
    if np.ptp(ticks)>=2 and ys[-1]-ys[0]>=15 and ys[-1]>=edge-37 and np.all(np.diff(ys)>0):
     slope,intercept=np.polyfit(ys,xs,1)
     if abs(slope)<1.6 and np.max(abs(xs-ys*slope-intercept))<6:
      dx=abs(intercept+edge*slope-rim[0]+3*side)
      if dx<60:verdict='approach in';e[7]=1
      elif dx>90:verdict='approach out';e[7]=0
      else:verdict='borderline'
  if verdict=='borderline' or (verdict=='projected' and e[13]=='rise'):
   verdict='unknown'
  if verdict=='unknown':e[7]=None
  e.extend([verdict,[[k,round(x),round(y)] for k,(x,y) in trace.items() if k<=contact]])
 return report
