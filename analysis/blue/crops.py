import sys,cv2 as c,numpy as np
imgs=[]
for s in sys.argv[1:]:
 t,x,y=map(float,s.split(','));x,y=int(x)-480,int(y)-310
 a=c.imread('f/%d.jpg'%round(t*2))[y-50:y+50,x-85:x+85]
 a=c.resize(a,(476,280),interpolation=c.INTER_CUBIC)
 c.putText(a,str(t),(5,30),0,.8,(255,255,255),2)
 imgs.append(a)
while len(imgs)%3:imgs.append(imgs[-1]*0)
c.imwrite('z.jpg',np.vstack([np.hstack(imgs[i:i+3]) for i in range(0,len(imgs),3)]),[1,97])
