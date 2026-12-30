import numpy as np, cv2 as c,sys
A=np.memmap('chroma',dtype='uint8',mode='r',shape=(178*60,260,480))
def ky(t1,t2,x1,x2,scale=3):
 a=A[t1*60:t2*60,:,x1-300:x2-300]
 z=c.resize(np.clip((a.astype(float)-np.percentile(a[::6],20,axis=0)).max(2).T*2.7-15,0,255).astype('uint8'),((t2-t1)*60*scale,390),interpolation=c.INTER_LINEAR)
 b=c.cvtColor(z,c.COLOR_GRAY2BGR)
 for i in range((t2-t1)*10):
  x=6*scale*i;b[:,x,0]=70 if i%10 else 230
  if i%10==0:c.putText(b,str(t1+i//10),(x,24),0,.65,(100,240,240),1,c.LINE_AA)
 for y in range(50,260,50): b[int(y*1.5),:,2]=70
 return b
if __name__=='__main__':
 for i,s in enumerate(sys.argv[1:]):c.imwrite('k%d.png'%i,ky(*map(int,s.split(','))))
