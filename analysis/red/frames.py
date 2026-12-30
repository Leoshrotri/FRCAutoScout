import numpy as np,subprocess,cv2 as c
p=subprocess.Popen('ffmpeg -loglevel error -i match.mp4 -t 181 -vf fps=10,crop=1440:840:0:0 -f rawvideo -pix_fmt bgr24 -'.split(),stdout=subprocess.PIPE)
cl=[]
for i in range(1810):
 f=np.frombuffer(p.stdout.read(1440*840*3),np.uint8).reshape(840,1440,3)
 if i%5==0:c.imwrite('red/f/%d.jpg'%(i//5),f[500:,:],[1,93])
 cl.append(f[60:150,900:1020].copy())
C=np.stack(cl);np.save('red/clock',C)
for a in [9,29,32,42,67,92,117,142,172]:
 print(a,[(round(a+(j+1)/10,1),round(v,1)) for j,v in enumerate(np.abs(np.diff(C[a*10:a*10+40].astype(float),axis=0)).mean((1,2,3))) if v>3])
c.imwrite('red/times.jpg',np.vstack([np.hstack([C[i*10] for i in a]) for a in [[9,10,11,12,30,31,32,33,34],[43,44,68,93,118,143,173,174,175]]]))
