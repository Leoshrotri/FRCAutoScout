"""Find field landmarks and estimate team identity from broadcast frames."""
import os,time,cv2 as cv,numpy as np
from pathlib import Path
from reader import SmallReader
def landmarks(img):
 # Front-facing pairs on the near faces of the two 2026 hubs.
 detector=cv.aruco.ArucoDetector(cv.aruco.getPredefinedDictionary(cv.aruco.DICT_APRILTAG_36h11))
 corners,ids,_=detector.detectMarkers(img[:int(len(img)*.67)])
 if ids is None:return []
 pts={int(i):a.reshape(-1,2).mean(0)*1920/img.shape[1] for i,a in zip(ids.flatten(),corners)}
 out=[]
 for a,b in [(27,18),(5,8)]:
  if a not in pts or b not in pts:continue
  x,y=(pts[a]+pts[b])/2
  gap=abs(pts[a][0]-pts[b][0])
  if 11<gap<68 and abs(pts[a][1]-pts[b][1])<gap*.35:
   out.append([x+np.sign(960-x)*gap*1.1,y-1.6*gap,4.15*gap,2*gap,.7])
 return out

def scan(video,folder,progress=print):
 import torch
 os.environ['YOLO_CONFIG_DIR']=str(folder/'config')
 from ultralytics import YOLO
 torch.set_num_threads(4)
 dev='mps' if torch.backends.mps.is_available() else 'cuda' if torch.cuda.is_available() else 'cpu'
 model=YOLO(str(folder/'detector.pt'))
 reader=SmallReader(str(folder/'reader.pt'),dev)
 cap=cv.VideoCapture(str(video))
 fps=cap.get(5); count=cap.get(7)
 if not fps or count<1 or count/fps>610 or cap.get(3)>4096 or cap.get(4)>2160:raise ValueError('Use a single match clip up to ten minutes.')
 progress('Checking camera and hub visibility',4)
 found=[];tags=[];limit=1;hubs0=[]
 for f in np.linspace(.10,.79,12):
  cap.set(1,int(count*f))
  ok,img=cap.read()
  if not ok:continue
  tags.extend([f*count/fps,*q] for q in landmarks(img))
  pred=model(img,imgsz=960,conf=.12,device=dev,verbose=False)[0]
  for x,y,r,b,conf,cls in pred.boxes.data.cpu().numpy():
   if cls==2 and (r-x)*1920/img.shape[1]>=36 and (y+b)/2>(r-x)*.42:
    found.append((f,(x+r)/2/img.shape[1],(y+b)/2/img.shape[0]))
  if any(len({u for u,x,y in found if abs(x-a)<.04 and abs(y-b)<.05})>=3 for _,a,b in found):break
 else:
  if len(tags)>=3:
   # Require repeated field landmarks before using a fixed calibration.
   for left in [True,False]:
    qs=[a[1:] for a in tags if (a[1]<960)==left]
    if len(qs)<3:continue
    center=np.median(qs,axis=0)
    if sum(np.linalg.norm(q[:2]-center[:2])<28 for q in qs)>=3:
     hubs0.append(center)
  if not hubs0:raise ValueError('Camera check failed. No stable hub opening was visible in the sampled frames. Try a wide field view.')
 if hubs0:
  progress('Calibrating from field markers',5)
  limit=.69
 cap.set(1,0)
 step=max(1,round(fps/(4 if dev=='cpu' else 6)))
 rows=[];hubs=[];n=0;batch=[];nums=[];features=[];patch=[]
 def flush():
  if not batch:return
  preds=model([f for _,f in batch],imgsz=1088,conf=.16,device=dev,verbose=False)
  strips=[]
  for pred,(t,f) in zip(preds,batch):
   if hubs0:hubs.extend([t,*q] for q in hubs0)
   scale=1920/f.shape[1];d=pred.boxes.data.cpu().numpy()
   for x,y,r,b,conf,cls in d[d[:,5]==2]:
    hubs.append([t,(x+r)*scale/2,(y+b)*scale/2,(r-x)*scale,(b-y)*scale,conf])
   for x,y,r,b,conf,cls in d[d[:,5]==1]:
    w=r-x;h=b-y;cx=x+w/2;cy=y+h/2
    if w*scale<28 or h*scale<30 or w*scale>280:continue
    bumper=d[(d[:,5]>=3)&((d[:,0]+d[:,2])/2>=x)&((d[:,0]+d[:,2])/2<=r)&((d[:,1]+d[:,3])/2>=cy-h*.12)&((d[:,1]+d[:,3])/2<=b+h*.16)]
    col=0 if not len(bumper) else (1 if bumper[0,5]==4 else -1)
    rows.append([t,cx*scale,cy*scale,w*scale,h*scale,conf,col])
    crop=f[max(0,int(y)):int(b),max(0,int(x)):int(r)]
    patch.append(cv.resize(crop,(28,20)))
    strip=f[max(0,int(y+.45*h)):int(b+.08*h),max(0,int(x-.05*w)):int(r+.05*w)]
    strips.append(cv.resize(strip,(192,48),interpolation=cv.INTER_CUBIC))
    # Coarse spatial color histograms preserve distinctive upper frame colors.
    hsv=cv.cvtColor(cv.resize(crop,(48,36)),cv.COLOR_BGR2HSV)
    feat=[]
    for band in [hsv[:22],hsv[22:]]:
     feat.extend(np.sqrt(cv.calcHist([band],[0,1,2],None,[12,3,4],[0,180,0,256,0,256]).ravel()/band.shape[0]/48))
    features.append(feat)
  if strips:nums.extend(reader.digits(np.array(strips)))
  batch.clear()
 while cap.grab():
  if n%step==0:
   batch.append((n/fps,cap.retrieve()[1][:int(cap.get(4)*limit)]))
   if len(batch)==6:flush()
   if n%(step*60)==0:progress('Finding robots and reading bumpers',round(n/count*55)+5)
  n+=1
 flush();cap.release()
 if not rows or not hubs:raise ValueError('No robots or hub found in this view.')
 return dict(rows=np.array(rows),hubs=np.array(hubs),nums=np.array(nums),features=np.array(features),patch=np.array(patch),duration=n/fps)
if __name__=='__main__':
 import sys
 np.savez_compressed(sys.argv[2],**scan(sys.argv[1],Path(sys.argv[3])))
