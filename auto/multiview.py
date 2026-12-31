"""Track texture between detector frames and associate synchronized camera views."""
import cv2 as cv
import numpy as np
from identity import decode, corroborated

def motion(video,d,cache):
 # Store forward/backward consistent feature correspondences in broadcast pixels.
 if cache.exists():
  with np.load(cache) as f:return f['times'],f['links']
 cap=cv.VideoCapture(str(video))
 fps=cap.get(5)
 times=np.unique(np.r_[d['rows'][:,0],d.get('aux',d)['rows'][:,0]])
 frames=np.rint(times*fps).astype(int)
 # Track faster than the detector so turning robots stay inside the search window.
 frames=np.unique(np.r_[frames,((frames[1:]+frames[:-1])//2)])
 times=frames/fps
 links=np.full((len(times)-1,1500,4),np.nan,np.float32)
 i=0
 try:
  for n in range(frames[-1]+1):
   if not cap.grab():break
   if n!=frames[i]:continue
   img=cap.retrieve()[1]
   gray=cv.resize(cv.cvtColor(img,cv.COLOR_BGR2GRAY),(960,round(960*img.shape[0]/img.shape[1])),interpolation=cv.INTER_AREA)
   if i:
    mask=np.zeros_like(gray)
    if 'aux' in d:
     y=int(np.median(d['rows'][:,2])/2)
     mask[max(0,y-54):y+69]=255
     mask[int(np.median(d['aux']['rows'][:,2])/2)-52:]=255
    for view in (d,d.get('aux',{})):
     if not view:continue
     r=view['rows']
     for _,x,y,w,h,*_ in r[(abs(r[:,0]-times[i])<.13)]:
      cv.rectangle(mask,(int((x-w)/2),int((y-h)/2)),(int((x+w)/2),int((y+h)/2)),255,-1)
    p=cv.goodFeaturesToTrack(prev,1500,.012,6,mask=mask)
    if p is not None:
     opts=dict(winSize=(17,17),maxLevel=3)
     q,ok,e=cv.calcOpticalFlowPyrLK(prev,gray,p,None,**opts)
     back,ok2,_=cv.calcOpticalFlowPyrLK(gray,prev,q,None,**opts)
     good=((ok*ok2>0)&(e<23)&(np.linalg.norm(back-p,axis=2)<1.6)).ravel()
     links[i-1,:good.sum()]=np.hstack([p[good,0],q[good,0]])*2
   prev=gray;i+=1
 finally:cap.release()
 np.savez_compressed(cache,times=times,links=links)
 return times,links

def labels(view):
 text=np.array([decode(a) for a in view['nums'].argmax(2)],dtype=str)
 text[view['nums'].max(2).sum(1)<-1.6]=''
 return text

def calibrate(d):
 # Learn each lower camera separately, only where paired reads constrain it.
 if 'aux' not in d:return []
 aux=d['aux'];r=d['rows'];a=aux['rows']
 primary={}
 for row,name in zip(r,labels(d)):
  if len(name)>=3:primary[row[0],name]=row[1:3]
 models=[]
 for side in (-1,1):
  pairs=[(row[1:3],primary[row[0],name]) for row,name in zip(a,labels(aux))
         if (row[1]-960)*side>0 and (row[0],name) in primary]
  if len(pairs)<18:continue
  x,y=map(np.array,zip(*pairs))
  matrix,mask=cv.estimateAffine2D(x,y,ransacReprojThreshold=33)
  if matrix is None or mask.sum()<max(14,.5*len(x)):continue
  src=x[mask.ravel()>0]
  if np.ptp(src[:,0])<100 or np.ptp(src[:,1])<20:continue
  models.append((side,matrix,src))
 return models

def advance(box,points,forward):
 p,q=points[:,:2],points[:,2:]
 if not forward:p,q=q,p
 keep=(abs(p-box[:2])<box[2:]*.44).all(1)
 if keep.sum()<4:return None
 delta=q[keep]-p[keep]
 # Select coherent texture motion. Avoid averaging two crossing robots.
 med=np.median(delta,axis=0)
 agree=np.linalg.norm(delta-med,axis=1)<9
 if agree.sum()<max(4,.48*len(delta)):return None
 move=np.median(delta[agree],axis=0)
 if np.linalg.norm(move)>1.25*box[2]:return None
 return box+np.r_[move,0.,0.]

def follow(view,team,flow,seeds,seconds,aux=False):
 times,links=flow
 r=view['rows'];text=labels(view)
 bytime={}
 for i,row in enumerate(r):bytime.setdefault(row[0],[]).append(i)
 sources={};best={}
 for row in seeds:
  i=np.argmin(abs(times-row[0]))
  if abs(times[i]-row[0])<.28:sources[i]=np.array(row[1:5],float)
 if not sources:return {}
 for sign in [1,-1]:
  box=None
  for i in range(len(times))[::sign]:
   t=times[i]
   if i in sources:
    box=sources[i];start=t;best[t]=(0.,box);continue
   if box is None or abs(t-start)>seconds:continue
   pts=links[min(i,i-sign)]
   guess=advance(box,pts[np.isfinite(pts[:,0])],sign>0)
   if guess is None:
    box=None;continue
   ids=bytime.get(t,[])
   if ids:
    dist=np.linalg.norm((r[ids,1:3]-guess[:2])/guess[2:],axis=1)
    j=ids[dist.argmin()]
    if dist.min()<.43:
     if len(text[j])>=3 and text[j]!=team and text[j] in view.get('known',()):
      box=None;continue
     guess=.35*guess+.65*r[j,1:5]
   if aux and (guess[0]-960)*(box[0]-960)<0:
    box=None;continue
   box=guess
   if t not in best or best[t][0]>abs(t-start):best[t]=(abs(t-start),box)
 return best

def extend(d,team,base,flow,models,review=None,aux_review=None):
 seeds={row[0]:row for row in base}
 extra={}
 for row in reidentify(d,team,base):
  recent=base[abs(base[:,0]-row[0])<.7]
  if len(recent) and np.min(np.linalg.norm(recent[:,1:3]-row[1:3],axis=1))>90:continue
  seeds.setdefault(row[0],row)
 if 'aux' in d:
  aux=d['aux'];a=aux['rows']
  read=labels(aux)==team
  aux['known']=d['known']
  anchors=a[corroborated(a,read),:5]
  extra=follow(aux,team,flow,[*reidentify(aux,team,anchors),*anchors,*(aux_review or [])],1.6,True)
  for t,(_,box) in extra.items():
   for side,M,src in models:
    if (box[0]-960)*side<=0 or np.min(np.linalg.norm((src-box[:2])/[90,25],axis=1))>1:continue
    xy=M@np.r_[box[:2],1]
    near=d['rows'][d['rows'][:,0]==t]
    if not len(near):continue
    dist=np.linalg.norm(near[:,1:3]-xy,axis=1)
    if dist.min()<38 and (dist<45).sum()==1 and t not in seeds:
     seeds[t]=near[dist.argmin(),:5]
 if review:
  for t,x,y in review:
   t=flow[0][np.argmin(abs(flow[0]-t))]
   if t not in d['confirmed']:
    seeds[t]=np.array([t,x,y,102,83])
 visual=follow(d,team,flow,seeds.values(),1.7)
 rows=np.array([[t,*box] for t,(_,box) in sorted(visual.items())])
 secondary=[[round(float(v),3) for v in (t,*box)] for t,(_,box) in sorted(extra.items())]
 return rows,secondary

def reidentify(view,team,track):
 """Require repeated appearance wins against confirmed rival exemplars."""
 r=view['rows'];text=labels(view);f=view['features'].astype('float32')
 ix={(row[0],row[1]):i for i,row in enumerate(r)}
 pos=np.array([ix[(b[0],b[1])] for b in track if (b[0],b[1]) in ix],int)
 neg=np.where(np.isin(text,list(view['known']-{team})))[0]
 if len(pos)<6 or len(neg)<12:return []
 # Exclude position-only predictions and balance the reference banks.
 def affinity(ids):
  ids=ids[::max(1,len(ids)//400)]
  sims=f@f[ids].T
  return np.partition(sims,-3,axis=1)[:,-3:].mean(1)
 match=affinity(pos);margin=match-affinity(neg)
 good=(margin>.085)&(match>1.55)&(r[:,5]>.23)
 good[neg]=False
 good[pos]=False
 stable=corroborated(r,good)
 return r[stable,:5]
