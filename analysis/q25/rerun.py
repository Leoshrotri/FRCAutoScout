from track import *
original=windows.copy()
for i,(a,b) in enumerate(original):
 windows[i]=(a-1,b+1)
 make(i)
 d=np.loadtxt('v%d.txt'%i)
 np.savetxt('v%d.txt'%i,d[(d[:,0]>=a)&(d[:,0]<b)],fmt='%.3f %d %d %d %.2f %.2f')
