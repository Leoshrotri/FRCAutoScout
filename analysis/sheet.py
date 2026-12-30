import cv2 as c,numpy as np,sys
a,b,step,n,sz,x1,x2,y1,y2=[float(k) for k in sys.argv[1:]]
a,b,step,n,x1,x2,y1,y2=map(int,[a,b,step,n,x1,x2,y1,y2])
rows=[]
for i in range(a,b,step):
 f=c.imread('f/%d.jpg'%i)[y1-220:y2-220,x1-100:x2-100];f=c.resize(f,None,fx=sz,fy=sz,interpolation=c.INTER_AREA)
 c.putText(f,str(i),(6,25),0,.75,(255,255,255),2)
 rows.append(f)
while len(rows)%n:rows.append(rows[-1]*0)
c.imwrite('sheet.jpg',np.vstack([np.hstack(rows[k:k+n]) for k in range(0,len(rows),n)]),[1,95])
