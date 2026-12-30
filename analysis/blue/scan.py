import cv2 as c,numpy as np,subprocess
p=subprocess.Popen('ffmpeg -loglevel error -i match.mp4 -t 193 -vf fps=30,crop=1440:840:480:0 -f rawvideo -pix_fmt bgr24 -'.split(),stdout=subprocess.PIPE)
A=np.memmap('chroma',dtype='uint8',mode='w+',shape=(193*30,320,720))
S=[];C=[]
for i in range(len(A)):
 f=np.frombuffer(p.stdout.read(840*1440*3),np.uint8).reshape(840,1440,3)
 if i%15==0:c.imwrite('f/%d.jpg'%(i//15),f[310:,:],[1,94])
 if i%3==0:S.append(f[70:110,1256:1406].copy());C.append(f[60:164,420:540].copy())
 b,g,r=c.split(f[300:620,636:1356]);A[i]=c.blur(c.subtract(c.min(g,r),b),(5,5))
 if i%900==0:print(i/30,flush=True)
np.save('sc',S);np.save('cl',C)
