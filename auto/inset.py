"""Read the lower cameras independently of the field calibration crop."""
import cv2 as cv
import numpy as np
from reader import SmallReader
def scan_inset(video,folder,cache):
 if cache.exists():
  with np.load(cache) as data:return dict(data)
 import torch
 from ultralytics import YOLO
 dev='mps' if torch.backends.mps.is_available() else 'cuda' if torch.cuda.is_available() else 'cpu'
 model=YOLO(str(folder/'detector.pt'))
 reader=SmallReader(str(folder/'reader.pt'),dev)
 cap=cv.VideoCapture(str(video));fps=cap.get(5);step=max(1,round(fps/4))
 batch=[];rows=[];nums=[]
 def flush():
  strips=[]
  for pred,(t,f) in zip(model([a for _,a in batch],imgsz=960,conf=.14,device=dev,verbose=False),batch):
   for x,y,r,b,conf,cls in pred.boxes.data.cpu().numpy():
    if cls!=1 or r-x<40 or b-y<28:continue
    h=b-y;w=r-x
    crop=f[int(y+.45*h):int(b+.08*h),max(0,int(x-.05*w)):int(r+.05*w)]
    strips.append(cv.resize(crop,(192,48),interpolation=cv.INTER_CUBIC))
    rows.append([t,(x+r)/2,720+(y+b)/2,w,h,conf])
  if strips:nums.extend(reader.digits(np.array(strips)))
  batch.clear()
 i=0
 while cap.grab():
  if i%step==0:
   frame=cv.resize(cap.retrieve()[1],(1920,1080))
   batch.append((i/fps,frame[720:]))
   if len(batch)==8:flush()
  i+=1
 if batch:flush()
 cap.release()
 np.savez_compressed(cache,rows=rows,nums=nums)
 return dict(rows=np.array(rows),nums=np.array(nums))
