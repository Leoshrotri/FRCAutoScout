from slices import *
windows=[(16,23,620,676),(27,34,610,682),(43,48,580,677),(68,78,608,670),(81,87,606,674),(92,97,615,673),(118,130,620,696),(135,143,610,705),(154,160,480,679),(165,170,325,680),(173,177,315,680)]
def fit(ind):
 a,b,x1,x2=windows[ind]
 q=A[a*60:b*60,:,x1-300:x2-300]
 f=(q.astype(float)-np.percentile(q[::6],30,axis=0)).max(2).T
 f=np.clip((f-12)/67,0,1).astype('float32')
 img=ky(a,b,x1,x2,4)
 scale=4; y0=350
 t=np.arange(-36,37)/60
 p=np.arange(405,497,2)
 y=np.round(p[:,None]-y0+t[None,:]**2*np.where(t<0,395,450)).astype(int)
 if ind>=9: y=np.round(p[:,None]-y0+t[None,:]**2*np.where(t<0,425,460)).astype(int)
 m=(y<=(178 if ind<8 else 216)) & (t<.47)
 y=np.clip(y,0,259)
 weights=(m*(.66+np.abs(t)*2)*np.where(t>0,.9,1))
 weights/=weights.sum(1,keepdims=True)
 h,w=f.shape
 def scores(f):
  out=np.zeros((len(p),w))
  g=c.GaussianBlur(f,(3,15),.62,sigmaY=3.0)
  for j,i in enumerate(range(-36,37)):
   sl=slice(max(0,-i),min(w,w-i));sr=slice(max(0,i),min(w,w+i))
   out[:,sl]+=g[y[:,j],sr]*weights[:,j,None]
  return out
 shots=[]
 while len(shots)<120:
  v=scores(f)
  k,u=np.unravel_index(v.argmax(),v.shape);val=v[k,u]
  if val<.095:break
  j=np.flatnonzero(m[k] & (np.arange(-36,37)+u>=0)&(np.arange(-36,37)+u<w))
  xs=j-36+u;ys=y[k,j]
  shots.append((u/60+a,p[k],val))
  for dy in range(-16,17):
   f[ys+dy,xs]*=min(1,max(0,(abs(dy)-7)/6))
  color=(0,160,0) if val>.24 else (0,160,255) if val>.15 else (0,0,255)
  c.polylines(img,[np.column_stack([xs*scale+2,ys*1.5]).astype('int32')],False,color,1,c.LINE_AA)
 for i,(t0,yp,v) in enumerate(sorted(shots)):
  j=round((t0-a)*60)*scale
  c.putText(img,str(i+1),(j-8,20+15*(i%4)),0,.4,(0,255,0) if v>.24 else (0,160,255) if v>.15 else (0,0,255),1,c.LINE_AA)
 print(ind,len(shots),[sum(v>k for _,_,v in shots) for k in [.12,.15,.18,.21,.24]],flush=True)
 with open('o%d.txt'%ind,'w') as w:
  for i,s in enumerate(sorted(shots)): print('%02d %.3f %d %.3f'%((i+1,)+s),file=w)
 c.imwrite('o%d.png'%ind,img)
if __name__=='__main__':
 for i in range(len(windows)):fit(i)
