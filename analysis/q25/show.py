from track import *
def data(i):
 a=np.loadtxt('v%d.txt'%i)
 t,y,x,v,s,_=a.T
 l=x-v*np.sqrt((600-y)/440)
 r=x+v*np.sqrt((550-y)/465)
 return np.c_[a,l,r]
def show(ii):
 a,b=windows[ii[0]][0],windows[ii[-1]][1]
 w=1280
 out=np.zeros((710,w+50,3),np.uint8)
 def xx(t):return int(40+(t-a)*w/(b-a))
 for t in range(a,b):
  i=xx(t);out[:,i]=60;c.putText(out,str(t),(i,18),0,.45,(200,220,220),1,c.LINE_AA)
  out[-40:,i:i+min(xx(t+1)-i,150)]=S[t*10,:,:min(xx(t+1)-i,150)]
 for low,high,offset,mult in [(1200,1800,40,.6),(390,510,430,1.8)]:
  for j in range(low,high,50 if low==1200 else 15):
   yc=int((j-low)*mult)+offset;out[yc,:]=65;c.putText(out,str(1919-j if low==1200 else j),(1,yc),0,.45,(200,220,220),1,c.LINE_AA)
 for i in ii:
  for t,y,x,v,s,_,l,r in data(i):
   col=(255,200,40) if y<451 else (20,240,240) if y<469 else (120,80,255)
   col=tuple(int(j*min(1,s/1.05)) for j in col)
   for yy in (int((l-1200)*.6+40),int((y-390)*1.8+430)):
    c.circle(out,(xx(t),yy),2 if s<.54 else 4,col,-1 if s>=.54 else 1,c.LINE_AA)
 c.imwrite('g%d.png'%ii[0],out)
if __name__=='__main__':
 for i in [[0,1],[2,3,4],[5,6,7],[8,9,10]]:show(i)
