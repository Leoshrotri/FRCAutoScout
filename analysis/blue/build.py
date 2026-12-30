from count import *
import json,base64
events=[]
for t,y,x,v,s,l,r,p,q in allshots():
 p,q=map(int,(p,q))
 if t in [126.20,127.90,146.867,146.967,171.133] and q:
  if t in [126.2,127.9,171.133]:continue
  q=0
 if t==147.133 and q:continue
 if t==147.267 and x==1380:q=9
 if t==80.5 and x==1407:q=0
 if t==80.333 and x==1353:q=0
 if t==48.733 and y==510:continue
 if t==47.633 and y==510:continue
 if t<37 and y>=500 and l<1390:continue
 if p==1 and t<46 and t>44 and v>=0:continue
 if p==3 and t<73 and l<1380 and y>500:continue
 if 143.8<t<145 and q and (x<1385 and v<-255):q=0
 events.append([t,y,x,v,p,q])
events.extend([[19.2,438,1283,65,0,11],[48.867,498,1302,20,1,2]])
# long arcs from the right in auto
hp=[(20.97,1313,-225),(16.87,1326,-234),(17.24,1357,-196),(19.09,1260,-253),(20.93,1290,-269),(17.99,1353,-242),(19.10,1295,-263),(24.36,1303,-227),(22.57,1289,-240),(24.60,1325,-231),(26.56,1342,-191),(22,1234,-338),(24.36,1323,-221),(27.22,1306,-253),(28.77,1362,-187),(28.09,1261,-304),(32.60,1309,-262),(32.91,1359,-177)]
def analyze():
 out=[]
 for t,y,x,v,p,q in sorted(events):
  y,x,v=map(int,(y,x,v))
  ac=409 if 84<t<89 or 121<t<136 else 450
  dt=np.sqrt((551-y)/ac)
  r=x+v*dt*(1-.06*dt)
  # assign across continuous active blue shift by estimated arrival at opening
  if p in [5,6]:
   p=5 if t+dt<147.45 else 6
   if q in [8,9]:q=8 if p==5 else 9
  valid=abs(r-1273)<=43 and ((p!=1 or t+dt<=50.45) and (p!=3 or t+dt>=72.45) and (p!=5 or t+dt>=122.45))
  out.append([round(float(t),3),x,y,v,ac,p,q,int(valid)])
 return out
def stats(out):
 h=sum(abs(r-1273)<=43 for t,r,v in hp)
 print('human',h)
 for j in [5,6]:
  for k in range(0 if j==5 else 1,7 if j==5 else 12):
   a=[e for e in out if e[j]==k]
   print(j,k,len(a),sum(e[-1] for e in a)+(h if k==0 else 0),[round(e[0],2) for e in a if not e[-1] and e[6]])
 m=[e for e in out if e[6]]
 print('total',len(m),sum(e[-1] for e in m),sum(e[-1] for e in out)+h)
if __name__=='__main__':stats(analyze())
