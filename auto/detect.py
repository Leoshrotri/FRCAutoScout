"""Find field landmarks and estimate team identity from broadcast frames."""
import os,time,cv2 as cv,numpy as np
from pathlib import Path
from reader import SmallReader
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
 if not fps or count/fps>610:raise ValueError('Use a single match clip up to ten minutes.')
 progress('Checking camera and hub visibility',4)
 found=[]
 for f in np.linspace(.10,.79,12):
  cap.set(1,int(count*f))
  ok,img=cap.read()
  if not ok:continue
  pred=model(img,imgsz=960,conf=.12,device=dev,verbose=False)[0]
  for x,y,r,b,conf,cls in pred.boxes.data.cpu().numpy():
   if cls==2 and (r-x)*1920/img.shape[1]>=36 and (y+b)/2>(r-x)*.42:
    found.append((f,(x+r)/2/img.shape[1],(y+b)/2/img.shape[0]))
  if any(len({u for u,x,y in found if abs(x-a)<.04 and abs(y-b)<.05})>=3 for _,a,b in found):break
 else:
  raise ValueError('Camera check failed. No stable hub opening was visible in the sampled frames. Try a wide field view.')
 cap.set(1,0)
 step=max(1,round(fps/6))
 rows=[];hubs=[];n=0;batch=[];nums=[];features=[];patch=[]
 def flush():
  if not batch:return
  preds=model([f for _,f in batch],imgsz=1088,conf=.16,device=dev,verbose=False)
  strips=[]
  for pred,(t,f) in zip(preds,batch):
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
   batch.append((n/fps,cap.retrieve()[1]))
   if len(batch)==6:flush()
   if n%(step*60)==0:progress('Finding robots and reading bumpers',round(n/count*55)+5)
  n+=1
 flush();cap.release()
 if not rows or not hubs:raise ValueError('No robots or hub found in this view.')
 return dict(rows=np.array(rows),hubs=np.array(hubs),nums=np.array(nums),features=np.array(features),patch=np.array(patch),duration=n/fps)
if __name__=='__main__':
 import sys
 np.savez_compressed(sys.argv[2],**scan(sys.argv[1],Path(sys.argv[3])))
