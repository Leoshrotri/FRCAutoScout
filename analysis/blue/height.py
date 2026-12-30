from vis import *
def yh(a,b,scale=3):
 d=A[a*30:b*30,:,:].astype('float32');d=np.clip((d-np.percentile(d[::6],25,axis=0)-17)/85,0,1).astype('float32')
 img=np.zeros((320,len(d),3),np.float32)
 for z,m in enumerate(d[:,:,95:580]):
  ch=m.max(1);xx=np.clip((m.argmax(1)-67)/168,0,1)
  img[:,z]=np.stack([xx,np.ones_like(xx)*.85,1-xx],1)*ch[:,None]
 out=c.resize(np.uint8(np.clip(img*255,0,255)),None,fx=scale,fy=1)
 for i in range(a,b):
  j=(i-a)*30*scale;out[:,j,0]=170;c.putText(out,str(i),(j,18),0,.55,(225,225,225),1,c.LINE_AA)
 for i in range(350,620,50):
  j=i-300;out[j,:,2]=100;c.putText(out,str(i),(0,j+10),0,.4,(255,255,255),1,c.LINE_AA)
 return out
for i,s in enumerate(sys.argv[1:]):c.imwrite('q%d.png'%i,yh(*map(int,s.split(','))))
