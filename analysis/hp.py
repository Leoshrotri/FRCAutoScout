from plot import *
q=D[(D[:,1]<390)&(D[:,2]<480)&(D[:,5]>45)]
for i in np.unique(q[:,0]//60).astype(int):
 f=q[q[:,0]//60==i][::3]
 print(i,' '.join('%.2f:%d,%d'%(t/60-i,x,y) for t,x,y,*_ in f[:10]))
