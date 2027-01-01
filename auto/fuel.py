"""Fit short ballistic arcs to moving yellow regions in a wide field view."""
import numpy as np, cv2 as cv
from scipy.ndimage import maximum_filter
import subprocess as sp
def arcs(images,offset,rim,side):
 # Canonical field pixels at hub width 112, hub centered at (450,240).
 f=np.array(images)
 # A flight must move relative to the same pixels four frames away.
 # Use both directions so a following ball does not erase the first.
 k=np.arange(len(f))
 bg=np.minimum(f[np.maximum(k-4,0)],f[np.minimum(k+4,len(f)-1)])
 f=np.stack([cv.GaussianBlur(np.clip((a.astype('float32')-back-10)/75,0,1),(13,13),2.7)[::3,::3] for a,back in zip(f,bg)])
 # Examine possible peaks in the upper part of the flight.
 region=f[:,10:69,20:219]
 ti,yi,xi=np.where((region==maximum_filter(region,(1,3,3)))&(region>.09))
 yi+=10;xi+=20
 if not len(ti):return []
 tt=np.arange(-19,18);dt=tt/30
 dx=np.arange(-260,581,20)
 xs=np.rint(dx[:,None]*(dt-.06*dt**2)/3).astype(int)
 ys=np.rint((435*dt**2+12*dt**3)/3).astype(int)
 choices=[]
 for i in range(len(dx)):
  end=3*xi+.98*dx[i]*np.sqrt((240-3*yi)/450)
  sel=np.where(abs(end-450)<110)[0]
  if not len(sel):continue
  t=ti[sel,None]+tt;x=xi[sel,None]+xs[i];y=yi[sel,None]+ys
  ok=(t>=0)&(t<len(f))&(x>=0)&(x<f.shape[2])&(y<106)&((tt<0)|(y<79))
  p=f[np.where(ok,t,0),np.where(ok,y,0),np.where(ok,x,0)]*ok
  quality=p.sum(1)*2/np.maximum(ok.sum(1)*2,41)**.67
  ix=np.where((quality>.43)&((p[:,:17]>.09).sum(1)>=4)&((p[:,19:]>.09).sum(1)>=3))[0]
  if len(ix):choices.extend(zip(quality[ix],sel[ix],np.full(len(ix),i)))
 res=[];accepted=[]
 for _,k,i in sorted(choices,reverse=True):
  a,b,c=ti[k],xi[k],yi[k]
  if f[a,c,b]<.03:continue
  t=a+tt;x=b+xs[i];y=c+ys
  ok=(t>=0)&(t<len(f))&(x>=0)&(x<f.shape[2])&(y<106)&((tt<0)|(y<79))
  t,x,y=t[ok],x[ok],y[ok]
  p=f[t,y,x];score=p.sum()*2/max(len(p)*2,41)**.67
  if score<.48 or sum(p>.09)<8 or sum((p>.09)&(t<a-2))<3 or sum((p>.09)&(t>a+2))<2:continue
  # Separate tight streams while suppressing multiple fits to the same arc.
  if any(abs(a-aa)<2.1 and abs(b-bb)<=2 and abs(c-cc)<=2 and abs(i-ii)<=3
         for aa,bb,cc,ii in accepted):continue
  accepted.append((a,b,c,i))
  for u,v,w in zip(t,y,x):f[u,v-2:v+3,max(0,w-2):w+3]=0
  hx,hy,hw=rim;scale=hw/112
  res.append([offset+a/30,hx+(b*3-450)*scale*side,hy+(c*3-240)*scale,dx[i]*scale*side,435*scale,score])
 return res

def extract(video,rim,duration,progress=print):
 hx,hy,hw=rim;side=1 if hx<960 else -1
 scale=hw/112
 w=round(1920/scale/2)*2
 left=round((hx if side==1 else 1920-hx)/scale-450)
 top=round(hy/scale-240)
 # Pad only missing pixels. Preserve the hub-centered coordinate system.
 cap=cv.VideoCapture(str(video))
 height=round(w*cap.get(4)/cap.get(3)/2)*2
 cap.release()
 xpad=max(0,-left);ypad=max(0,-top)
 pw=max(w+xpad,left+xpad+720);ph=max(height+ypad,top+ypad+320)
 vf=f'fps=30,scale={w}:{height},format=bgr24,'+('hflip,' if side<0 else '')+f'pad={pw}:{ph}:{xpad}:{ypad}:black,crop=720:320:{left+xpad}:{top+ypad}'
 cmd=['ffmpeg','-loglevel','error','-i',str(video),'-vf',vf,'-pix_fmt','bgr24','-f','rawvideo','-']
 proc=sp.Popen(cmd,stdout=sp.PIPE)
 data=[];res=[];start=0
 try:
  while True:
   raw=proc.stdout.read(720*320*3)
   if raw:
    b,g,r=cv.split(np.frombuffer(raw,np.uint8).reshape(320,720,3))
    data.append(cv.blur(cv.subtract(cv.min(g,r),b),(5,5)))
   if len(data)==360 or not raw:
    if len(data)>16:
     for e in arcs(data,start/30,rim,side):
      if (not start or e[0]>=(start+30)/30) and (not raw or e[0]<(start+330)/30):res.append(e)
    start+=300;data=data[-60:]
    progress('Fitting fuel paths',min(93,62+round(start/30/duration*31)))
   if not raw:break
  if proc.wait():raise ValueError('Could not decode the hub region.')
 finally:
  if proc.poll() is None:proc.kill();proc.wait()
 return np.array(sorted(res))
if __name__=='__main__':
 import sys
 np.save('arcs.npy',extract(sys.argv[1],[647,543,112],215))
