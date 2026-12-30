import numpy as np, cv2 as c,sys
D=np.load('blobs.npy')
s=np.load('s.npy')
def plot(a,b,xlo=480,xhi=780,scale=3):
 w=int((b-a)*60*scale);h=350+xhi-xlo+100
 out=np.zeros((h,w,3),np.uint8)
 for i in range(a,b):
  j=(i-a)*60*scale
  out[:h,j]=100;out[:,j+30*scale]=42
  c.putText(out,str(i),(j,23),0,.6,(255,255,255),1,c.LINE_AA)
  out[-40:,j:j+145]=s[i*10,:,:min(145,w-j)]
 for y in range(300,601,50):
  out[y-220,:]=46;c.putText(out,str(y),(0,y-220),0,.4,(255,255,255))
 for x in range(xlo,xhi,30):
  out[390+x-xlo,:]=46;c.putText(out,str(x),(0,390+x-xlo),0,.4,(255,255,255))
 d=D[(D[:,0]>=a*60)&(D[:,0]<b*60)&(D[:,1]>=xlo)&(D[:,1]<=xhi)&(D[:,2]>260)&(D[:,5]>25)]
 for i,x,y,bw,bh,ar,z in d:
  j=int(i-a*60)*scale;v=min(255,int(z*1.7))
  color=(v,100,30) if x<570 else ((40,v,80) if x<630 else ((40,v,v) if x<665 else (80,60,v)))
  for k in [int(y)-220,390+int(x)-xlo]:out[k-1:k+2,j:j+scale]=color
 return out
if __name__=='__main__':c.imwrite('plot.png',plot(*map(int,sys.argv[1:])))
