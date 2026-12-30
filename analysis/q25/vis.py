import numpy as np, cv2 as c,sys
A=np.memmap('chroma',dtype='uint8',mode='r',shape=(193*30,320,720))
S=np.load('sc.npy');C=np.load('cl.npy')
def plot(a,b,scale=3):
 d=A[a*30:b*30,:,:].astype('float32');d=np.clip((d-np.percentile(d[::6],25,axis=0)-17)/70,0,1).astype('float32')
 img=np.zeros((600,len(d),3),np.float32)
 for z,m in enumerate(d[:,:265,84:684]):
  ch=m.max(0);yy=np.clip((m.argmax(0)-105)/145,0,1)
  img[:,z]=np.stack([1-yy,np.ones_like(yy)*.85,yy],1)*ch[:,None]
 out=c.resize(np.uint8(np.clip(img*255,0,255)),None,fx=scale,fy=1)
 out=np.pad(out,((27,40),(0,0),(0,0)))
 for i in range(a,b):
  j=(i-a)*30*scale;out[:,j,0]=170;c.putText(out,str(i),(j,18),0,.55,(225,225,225),1,c.LINE_AA)
  out[-40:,j:j+30*scale]=S[i*10,:,:min(150,scale*30)]
 for i in range(1200,1800,50):
  j=(i-1200)+27;out[j,:,2]=100;c.putText(out,str(i),(0,j+10),0,.4,(255,255,255),1,c.LINE_AA)
 return out
if __name__=='__main__':
 for i,s in enumerate(sys.argv[1:]):c.imwrite('q%d.png'%i,plot(*map(int,s.split(','))))
