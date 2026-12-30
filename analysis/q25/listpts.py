from show import *
def points(i):
 t,y,x,v,s,r,l,end=data(i).T
 v=-v;x=1919-x
 return np.c_[t,x,y,v,s,x-v*np.sqrt((600-y)/430),x-v*np.sqrt((678-y)/420),x+v*np.sqrt((549-y)/450)*.98]
D=np.vstack([points(i) for i in range(11)])
if __name__=='__main__':
 for i in range(*map(int,sys.argv[1:])):
  q=D[(D[:,0]//1==i)&(D[:,4]>=.39)]
  if len(q):print(i,' '.join('%02d.%d/%d/%d/%d'%(round((t-i)*30),l,y,r,round(s*10)) for t,x,y,v,s,l,ll,r in q))
