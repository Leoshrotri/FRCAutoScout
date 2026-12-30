from fit import *
def xt(a,b,xlo,xhi,ylo,yhi,sx,sy):
 q=A[a*60:b*60,ylo-350:yhi-350,xlo-300:xhi-300]
 f=np.clip((q.astype(np.float32)-np.percentile(q[::5],25,axis=0)-10)/75,0,1).astype('float32')
 img=np.zeros((xhi-xlo,len(f),3),np.float32)
 for z in range(len(f)):
  m=f[z]
  ch=m.max(0)
  yy=(m.argmax(0)+ylo-410)/110
  img[:,z]=np.stack([1-yy,np.ones_like(yy)*.8,yy],1)*ch[:,None]
 out=c.resize(np.uint8(np.clip(img*255,0,255)),None,fx=sx,fy=sy)
 for i in range(a,b):
  j=(i-a)*60*sx;out[:,j,0]=200;c.putText(out,str(i),(j,18),0,.55,(225,225,225),1,c.LINE_AA)
 for i in range(xlo,xhi,20):
  j=(i-xlo)*sy;out[j,:,2]=100;c.putText(out,str(i),(0,j+10),0,.4,(255,255,255),1,c.LINE_AA)
 return out
for i,win in enumerate(windows):
 a,b,*_=win
 if i<8:c.imwrite('x%d.png'%i,xt(a,b,590,730,395,532,3 if i in (3,6) else 4,3))
