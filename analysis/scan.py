import cv2 as c, numpy as np,subprocess
p=subprocess.Popen('ffmpeg -loglevel error -i match.mp4 -t 181 -vf crop=1160:760:0:0 -f rawvideo -pix_fmt bgr24 -'.split(),stdout=subprocess.PIPE)
s=[]; blobs=[]
for i in range(181*60):
 f=np.frombuffer(p.stdout.read(760*1160*3),np.uint8).reshape(760,1160,3)
 if i%60==0: c.imwrite('f/%d.jpg'%(i//60),f[220:,100:], [1,96])
 if i%6==0:s.append(f[70:110,83:229].copy())
 b,g,r=c.split(f[210:610,150:840]);z=c.subtract(c.min(g,r),b)
 mask=((z>38)&(g>75)&(r>85)).astype('uint8')
 n,l,st,cent=c.connectedComponentsWithStats(mask)
 for k in np.flatnonzero(st[:,4]>=9)[1:]:
  x,y,w,h,a=st[k]
  u,v=cent[k]; blobs.append((i,round(u+150,1),round(v+210,1),w,h,a,z[y:y+h,x:x+w].max()))
 if i%1200==0: print(i,flush=True)
np.save('blobs',np.array(blobs));np.save('s',np.array(s))
