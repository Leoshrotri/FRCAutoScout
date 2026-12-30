from plot import *
a,b,x1,x2=map(float,sys.argv[1:])
for t in range(int(a*60),int(b*60)):
 d=D[(D[:,0]==t)&(D[:,1]>=x1)&(D[:,1]<x2)&(D[:,2]<550)&(D[:,5]>12)]
 print('%.3f'%(t/60),' '.join('%d,%d[%d]'%(x,y,ar) for i,x,y,w,h,ar,z in d))
