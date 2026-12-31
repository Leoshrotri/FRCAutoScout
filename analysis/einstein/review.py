"""Reproduce the reviewed 2910 Einstein Match 7 report using a 1920x1080 60fps original.
Run from the repository root with PYTHONPATH=auto and the video in .cache.
The camera geometry and manually inspected release windows are specific to this broadcast.
"""
from pathlib import Path
import json
from scipy.optimize import linear_sum_assignment
import numpy as np
import cv2 as cv

def centers(video):
 v=cv.VideoCapture(str(video))
 # Find centers of moving yellow balls with distance transform.
 res=[]
 for i in range(60*176):
  if not v.grab():break
  if i<60*8:continue
  a=v.retrieve()[1][:480,1300:]
  b,g,r=cv.split(a)
  mask=cv.inRange(cv.subtract(cv.min(g,r),b),76,255)&cv.inRange(g,118,255)
  dist=cv.distanceTransform(mask,cv.DIST_L2,3)
  y,x=np.where((dist==cv.dilate(dist,np.ones((13,13),np.uint8)))&(dist>6.4))
  for j in np.argsort(-dist[y,x]):
   if i and any(xx**2+yy**2<13**2 for xx,yy in zip(x[j]-x[dist[y,x]>dist[y[j],x[j]]],y[j]-y[dist[y,x]>dist[y[j],x[j]]])):continue
   res.append([i,x[j]+1300,y[j],dist[y[j],x[j]]])
 v.release()
 return np.array(res)

def frames(data):
 by={}
 for i,x,y,r in data:
  if y<440:by.setdefault(int(i),[]).append((x,y))
 return {i:np.array(a) for i,a in by.items()}

def track(f,t,x,y,sign=-1):
 pts=[[t,x,y]];vx=5 if t<0 else -6;vy=sign*13
 for k in range(t+1,t+19):
  p=f.get(k)
  if p is None:break
  dt=k-pts[-1][0]
  if dt>2:break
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
   if abs(y-level)>24 or x<(1480 if sign==-1 else 1310):continue
   # trace upwards from either side of peak
   rev=sign==1
   a=track(back,-t,x,y) if rev else track(f,t,x,y)
   if len(a)<8 or a[1,2]>=level or a[1,0]-a[0,0]>1:continue
   z=(a[:,0]-a[0,0])/60
   vx=np.polyfit(z,a[:,1],1)[0];g,vy,_=np.polyfit(z,a[:,2],2)
   if vy>-310 or abs(vx)>1100:continue
   out.append([t,x,y,vx,vy,g,len(a)])
 return np.array(out)

def merge(a,sign):
 out=[];level=275 if sign<0 else 226
 for i,x,y,v,b,g,n in sorted(a,key=lambda z:-z[6]):
  if b>=-340 or abs(v)>850:continue
  g=np.clip(g,420,1200)
  dt=(level-y)/b
  disc=b*b+4*g*(level-y)
  if disc<=0:continue
  dt=(-b-np.sqrt(disc))/(2*g)
  t=i/60-dt*sign;x=x+dt*v
  if any(abs(t-q[0])<.022 and abs(x-q[1])<16 for q in out):continue
  out.append([t,x,v,b+2*g*dt,g,n])
 return np.array(sorted(out))

# Manually checked launch intervals and origin bounds at y=275
waves=[(11.6,14.4,1690,1860),(20.3,23,1680,1860),(34,36.8,1610,1800),(49.8,52.4,1590,1820),(59.8,62,1620,1830),(90.3,93,1670,1840),(112.9,115.5,1520,1670),(141,144,1650,1840),(156.3,158.4,1820,1930),(166.8,169.6,1670,1860)]
def review(up,down):
 events=[];stats=[]
 for a,b,l,r in waves:
  z=up[(up[:,0]>=a)&(up[:,0]<b)&(up[:,1]>l)&(up[:,1]<r)&(up[:,2]<40)]
  # Fit each stream's typical vertical acceleration and reject mismatched tracks.
  m=np.median(z,axis=0)
  z=z[(abs(z[:,2]-m[2])<145)&(abs(z[:,3]-m[3])<235)]
  t,x,v,vy,g,n=z.T
  g=.8*m[4]+.2*g
  peak=t-vy/(2*g);y=275-vy**2/(4*g)
  cross=peak+np.sqrt(np.maximum(0,(226-y)/g))
  pred=x+v*(cross-t)
  q=down[(down[:,0]>a)&(down[:,0]<b+1.6)]
  cost=np.hypot((cross[:,None]-q[:,0])/.18,(pred[:,None]-q[:,1])/82)
  cost+=abs(v[:,None]+q[:,2])/340
  ii,jj=linear_sum_assignment(cost)
  matches={i:j for i,j in zip(ii,jj) if cost[i,j]<2.25}
  ok=0
  for i in range(len(t)):
   if i in matches:
    obs=q[matches[i]]
    end=obs[1]-obs[2]*37/max(300,-obs[3])
    finish=obs[0]+37/max(300,-obs[3])
   else:
    finish=peak[i]+np.sqrt(max(.01,(263-y[i])/g[i]))
    end=x[i]+v[i]*(finish-t[i])
   if finish<=t[i]+.3:continue
   p=(finish+t[i])*.5
   speed=(end-x[i])/(finish-t[i])
   duration=finish-p
   height=263-g[i]*(duration**2+.028*duration**3)
   made=int(abs(end-1457)< 70)
   ok+=made
   release=p-np.sqrt(max(.025,((335 if a==112.9 else 445)-height)/g[i]))
   events.append([p,(x[i]+end)/2+speed*.06*duration**2,height,speed,g[i],release,finish,made,1,float(n[i]),1,int(i in matches)])
  stats.append([a,len(z),len(matches),ok])
 return sorted(events),stats

def hidden_volleys(up,down):
 # The far-side dump is visible in the inset but its rise is behind the hub.
 # At 101s the near-side release is beyond the edge. 2046's simultaneous
 # far stream has much less lateral speed and must not enter this assignment.
 events=[];stats=[]
 for start,end,lo,hi,kind in [(44,45.75,-110,110,'behind hub'),(101.55,102.9,435,700,'right edge')]:
  returns=down[(down[:,0]>=start)&(down[:,0]<end)&(down[:,2]>lo)&(down[:,2]<hi)]
  rises=up[(up[:,0]>100.75)&(up[:,0]<102.1)&(up[:,1]>1890)&(up[:,2]<-390)] if kind=='right edge' else []
  paired={};used=set()
  if len(rises) and len(returns):
   # Compare predicted and observed arrival time and lateral velocity.
   dt=returns[None,:,0]-rises[:,None,0]
   cost=np.hypot((dt-.8)/.14,(returns[None,:,2]+rises[:,None,2])/105)
   ii,jj=linear_sum_assignment(cost)
   for i,j in zip(ii,jj):
    if cost[i,j]<2:
     paired[j]=i;used.add(i)
  batch=[]
  for j,(t,x,v,vy,g,n) in enumerate(returns):
   # Reverse the descent track to estimate the hidden peak.
   g=np.clip(g,560,950)
   finish=t+37/(-vy)
   touchdown=x-v*(finish-t)
   if j in paired:
    t0,x0=rises[paired[j],:2]
    peak=(t0+finish)/2
    speed=(touchdown-x0)/(finish-t0)
    g=np.clip((g+rises[paired[j],4])/2,600,1100)
   else:
    peak=t+vy/(2*g)
    speed=-v
   d=finish-peak
   y=263-g*d*d*(1+.028*d)
   x0=touchdown-speed*d*(1-.06*d)
   release=peak-np.sqrt(max(.025,((335 if kind=='behind hub' else 445)-y)/g))
   batch.append([peak,x0,y,speed,g,release,finish,int(abs(touchdown-1457)<70),1,n,1,int(j in paired),kind,'paired' if j in paired else 'descent'])
  for i,(t,x,v,vy,g,n) in enumerate(rises):
   if i in used:continue
   peak=t-vy/(2*g);y=275-vy**2/(4*g)
   finish=peak+np.sqrt(max(.025,(263-y)/g))
   x0=x+v*(peak-t)*(1+.06*(peak-t))
   d=finish-peak
   release=peak-np.sqrt(max(.025,(445-y)/g))
   batch.append([peak,x0,y,v,g,release,finish,int(abs(x0+v*d*(1-.06*d)-1457)<70),1,n,1,0,kind,'rise'])
  if batch:stats.append([min(q[5] for q in batch),len(batch),len(paired),sum(q[7] for q in batch)])
  events.extend(batch)
 return events,stats

def annotate(report,up,down):
 events,stats=review(up,down)
 hidden,runs=hidden_volleys(up,down)
 for row in events:
  row.extend(['right edge' if 156<row[0]<159 else '', 'paired' if row[11] else 'rise'])
 rows=[np.round(q[:12],4).tolist()+q[12:] for q in sorted(events+hidden)]
 report.update(events=rows,reviewed=True,dumpReview=True,waves=sorted(stats+runs))
 # Manually sampled positions in the synchronized close-up, not the wide shot.
 report['secondary']=[]
 for t0,t1,x0,x1,y,w,h in [(43,45,1510,1470,893,120,72),(100,102,1650,1595,948,215,132)]:
  for t in np.arange(t0,t1+.01,.125):
   report['secondary'].append([float(t),round(x0+(x1-x0)*(t-t0)/(t1-t0)),y,w,h])
 # Fill only inspected gaps. The release around 157s is outside the wide frame.
 p={row[0]:row for row in report['path']}
 for start,end,x,y in [(50,51.6,1790,596),(60,61.5,1795,610),(142,143.5,1835,550),(169,169.5,1850,590)]:
  for t in np.arange(start,end,.125):
   if min(abs(t-k) for k in p)>.09:p[t]=[t,x,y,145,116,1,1]
 # A lower-camera sighting contradicts the wide tracker on the other end.
 # Mark inferred locations separately and exclude them from coverage.
 p={t:row for t,row in p.items() if not 94.7<t<104.7}
 report['path']=[p[t] for t in sorted(p)]
 report['positionHints']=[
  [8,1088,541,'start'],[38,1590,613,'near rail'],[39,1460,614,'near rail'],
  [43,1470,330,'behind hub'],[45,1470,330,'behind hub'],
  [95,1919,480,'right edge'],[98,1919,490,'right edge'],
  [100,1919,505,'right edge'],[102.5,1919,510,'right edge'],[104.5,1790,580,'near rail'],
  [148,1919,520,'right edge'],[150,1919,550,'right edge'],
  [154,1919,535,'right edge'],[158,1919,570,'right edge'],[158.6,1830,600,'near rail'],
  [170,1919,605,'near rail'],[172,1919,605,'near rail']]
 report['coverage']=round(100*sum(min(abs(t-k) for k in p)<.5 for t in range(215))/215)
 return report

if __name__=='__main__':
 from analyze import run
 video=Path('.cache/dql3oEuKRno.mp4')
 base=run(video.stem,'2910',review={})
 f=frames(centers(video))
 back={-i:a for i,a in f.items()}
 legs=[merge(np.vstack([collect(f,back,l,sign) for l in levels]),sign)
       for sign,levels in [(-1,[305,265,230,340]),(1,[240,212,185])]]
 Path('auto/einstein2910.json').write_text(json.dumps(annotate(base,*legs)))
