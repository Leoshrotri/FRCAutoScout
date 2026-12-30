from listpts import *
def assign(t,x,y,v,s,l,ll,r):
 if 20.7<t<23 and l>690:return 1
 if 46.4<t<49.2 and 418<l<480 and y>=447 or 49.4<t<51.4 and 230<l<410:return 2
 if 52.8<t<56.8 and 380<l<435 and y>=451:return 3
 if 65<t<72.8 and l<418 and y>=451:return 4
 if 96<t<105.1 and 420<l<480 and y>=450:return 5
 if 108.3<t<111.3 and l<355 or 111.3<t<114.75 and 280<l<480:return 6
 if 119.45<t<121 and 427<l<460 and y>=460:return 7
 if 146.35<t<154 and 395<l<460 and y>=450:return 8
 if 161<t<165.6 and 365<l<430 and y>=450:return 9
 if 173.1<t<177.2 and 395<l<430 and y>=438:return 10
 return 0
E=[];V=[0]*7
for q in D:
 t,x,y,v,s,l,ll,r=q
 if s<.5:continue
 k=assign(*q)
 if t in [97.533,97.8,98.233,98.533,108.733,112.167,173.733] or t==98.4 and y==453 or t==173.9 and y==456:k=0
 if 70.45<t<72.65 and l<385:k=4
 p=0 if t<37 else 1 if t<45 else 2 if t<90 else 4 if t<135 else 6
 ok=int(abs(r-640)<=45)
 V[p]+=ok
 E.append([float(t),int(x),int(y),int(v),435,p,k,ok,-.06,12,int(s<.7)])
if __name__=='__main__':
 print(V,sum(V))
 for i in range(1,11):
  a=[q for q in E if q[6]==i]
  print(i,len(a),sum(q[7] for q in a),a[0][0],a[-1][0],sum(q[-1] for q in a),[round(q[0],2) for q in a if q[7]==0])
