from vis import *
import scipy.ndimage as nd
for a,b in [(14,38),(38,52),(52,70),(70,101),(101,120),(120,154),(154,182)]:
 f=A[a*30:b*30,:130,:].astype('float32');d=(f-np.percentile(f[::8],40,axis=0)).astype('float32')
 img=np.zeros((len(f),720),np.uint8)
 for i,k in enumerate(d):img[i]=np.uint8(np.clip(c.GaussianBlur(k,(11,11),2).max(0)*2.5,0,255))
 img=c.resize(img.T,None,fx=1.5,fy=.37)
 for i in range(a,b):img[:,(i-a)*45]=120;c.putText(img,str(i),((i-a)*45,18),0,.4,199,1)
 c.imwrite('h%d.png'%a,img)
