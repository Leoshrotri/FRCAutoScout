import cv2 as c, numpy as np
p=c.VideoCapture("match.mp4")
p.set(1,14*60)
d=[]
for j in range(39*30):
 p.grab(); ok,f=p.read()
 a=f[161:530,1116:1836];b,g,r=c.split(a)
 d.append(c.blur(c.subtract(c.min(g,r),b),(5,5)))
d=np.stack(d)
np.save('high',d)
