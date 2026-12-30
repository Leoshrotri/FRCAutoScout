import cv2 as c,numpy as np,sys
a,b,step,n,sz,x1,x2,y1,y2=[float(k) for k in sys.argv[1:]]
n,x1,x2,y1,y2=map(int,[n,x1,x2,y1,y2])
rows=[]
for t in np.arange(a,b,step):
 f=c.imread('f/%d.jpg'%round(t*2))[y1-310:y2-310,x1-480:x2-480];f=c.resize(f,None,fx=sz,fy=sz,interpolation=c.INTER_AREA)
 c.putText(f,'%g'%t,(6,22),0,.68,(255,255,255),2)
 rows.append(f)
while len(rows)%n:rows.append(rows[-1]*0)
c.imwrite('sheet.jpg',np.vstack([np.hstack(rows[k:k+n]) for k in range(0,len(rows),n)]),[1,95])
