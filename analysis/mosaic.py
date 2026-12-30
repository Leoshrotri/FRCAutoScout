import cv2 as c,numpy as np,subprocess,sys
t,b,step,x1,y1,w,h,n=map(float,sys.argv[1:])
x1,y1,w,h,n=map(int,[x1,y1,w,h,n])
p=subprocess.Popen(('ffmpeg -loglevel error -ss %s -i match.mp4 -t %s -vf crop=%d:%d:%d:%d -f rawvideo -pix_fmt bgr24 -'%(t,b-t,w,h,x1,y1)).split(),stdout=subprocess.PIPE)
rows=[]
for i in range(round((b-t)*60)):
 d=p.stdout.read(w*h*3)
 if i%int(step):continue
 f=np.frombuffer(d,np.uint8).reshape(h,w,3).copy()
 c.putText(f,'%.2f'%(t+i/60),(0,15),0,.46,(245,255,255),1,c.LINE_AA)
 rows.append(f)
while len(rows)%n:rows.append(rows[-1]*0)
c.imwrite('mo.jpg',np.vstack([np.hstack(rows[k:k+n]) for k in range(0,len(rows),n)]),[1,95])
