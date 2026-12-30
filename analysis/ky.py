import cv2 as c, numpy as np,subprocess
p=subprocess.Popen('ffmpeg -loglevel error -i match.mp4 -t 178 -vf crop=480:260:300:350 -f rawvideo -pix_fmt bgr24 -'.split(),stdout=subprocess.PIPE)
A=np.memmap('chroma',dtype='uint8',mode='w+',shape=(178*60,260,480))
for i in range(len(A)):
 f=np.frombuffer(p.stdout.read(260*480*3),np.uint8).reshape(260,480,3)
 b,g,r=c.split(f); z=c.subtract(c.min(g,r),b)
 A[i]=c.blur(z,(5,5))
