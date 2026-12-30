from fit import *
from scipy.signal import find_peaks
def rise(ind,sign=-1):
 a,b,x1,x2=windows[ind]
 if ind in [3,4,6] and sign==-1:x2=649 if ind!=6 else 658
 if ind==0 and sign==-1:x1,x2=623,660
 if ind==1 and sign==-1:x1,x2=620,652
 if ind==7 and sign==-1:x1,x2=610,669
 if ind==8 and sign==-1:x2=570
 if ind==9 and sign==-1:x2=495
 if sign==1 and ind in [1,3,4,6]:x1=645
 q=A[a*60:b*60,:,x1-300:x2-300]
 f=(q.astype(float)-np.percentile(q[::6],25,axis=0)).max(2).T
 f=np.clip((f-9)/85,0,1).astype('float32')
 lo,hi=(458,529) if ind<8 else (441,572)
 if sign==1: hi=530
 if ind==7:hi=524
 h,w=f.shape
 apex=443 if ind<8 else 422 if ind==8 else 432
 g=np.sqrt((np.arange(lo,hi)-apex)/(395 if sign<0 else 450))*60
 d=(g-np.sqrt((500-apex)/(395 if sign<0 else 450))*60)*sign
 r=c.remap(f,(np.arange(w)[None,:]+d[:,None]).astype('float32'),np.broadcast_to(np.arange(lo-350,hi-350)[:,None],(hi-lo,w)).astype('float32'),c.INTER_LINEAR)
 v=r.mean(0)
 peaks,prop=find_peaks(v,distance=4,prominence=.045,height=.075)
 scale=4
 img=c.cvtColor(c.resize(np.uint8(r*255),(w*scale,180)),c.COLOR_GRAY2BGR)
 img=np.pad(img,((60,65),(0,0),(0,0)))
 for j in range(0,w,60):
  img[:,j*scale,0]=178
  c.putText(img,str(a+j//60),(j*scale,58),0,.45,(200,220,80),1,c.LINE_AA)
 for j,u in enumerate(v):img[302-int(u*83):,j*scale:(j+1)*scale,1]=160
 for i,j in enumerate(peaks):
  col=(0,240,240) if prop['prominences'][i]>.1 else (50,80,254)
  c.putText(img,str(i+1),(j*scale-7,13+14*(i%3)),0,.4,col,1,c.LINE_AA)
  c.line(img,(j*scale+2,46),(j*scale+2,60),col)
  img[240:251,j*scale+1:j*scale+4]=col
 print(ind,sign,len(peaks),sum(prop['prominences']>.1))
 return img
for ind in range(len(windows)):c.imwrite('r%d.png'%ind,np.vstack([rise(ind),rise(ind,1)]))
