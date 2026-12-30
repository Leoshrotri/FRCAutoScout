from show import *
names=['Auto','Transition','Shift 1','Shift 2','Shift 3','Shift 4','Endgame']
def pick(i):
 w=np.loadtxt('w%d.txt'%i)
 for t,y,x,v,s,init in (w if i in (4,6) else data(i)[:,:6]):
  base=409 if i in (4,6) else 450
  l=x-v*np.sqrt((600-y)/440)
  r=x+v*np.sqrt((551-y)/440)*.98
  if l<1210 or (s<.47 and i not in (4,6)) or s<.375: continue
  phase=[0,1,1,3,3,3,5,5 if t<147.04 else 6,6,6][i]
  run=0
  if i==0:
   if t<21.8 or (l<1390 and 24<t<33.4):continue
  if i==1:run=1
  if i==2 and l<1390:
   if not 47.6<=t<=48.75:continue
   run=2
  if i==3 and l<1495:
   if t<72.45 or y>495 or t==76.633 or t==73.800 or t==78.600:continue
   run=3
  if i==4:
   if l<1390:continue
   run=4
  if i==5:
   if t>98.6:continue
   if l<1350:
    if t<96 or y>470:continue
    run=5
  if i==6:
   if (l<1380 or (t>129 and y>485)):continue
   if l<np.interp(t,[120,125,125.9,126.6,127.6,128,129,130,131,131.2],[1525,1525,1548,1551,1550,1540,1520,1490,1490,1520]):
    run=6 if t<129.5 else 7
    if t>=129.5 and y>455:continue
  if i==7:
   if l<1350 or (t>=140 and y>498 and l<1370):continue
   if t>=143.8 and l>1500 and (t<147 or t>=148.2 or (l>=1525 and v>=-240)):
    run=8 if phase==5 else 9
  if i==8 and (t>159 and l<1380 or l<1290):continue
  if i==9:
   if l<1380 and t<173:continue
   if (t<171.3 or (t<171.87 and l>1460 and v<=-180 and x>1369) or (171.88<t<172.35 and l<1498 and v>=-220) or (172.35<t<175 and 1445<l<1510)):
    run=10
  yield [t,y,x,v,s,l,r,phase,run]
def allshots():return np.array([a for i in range(10) for a in pick(i)])
if __name__=='__main__':
 d=allshots()
 for j in [7,8]:
  for k in range(0 if j==7 else 1,7 if j==7 else 11):
   a=d[d[:,j]==k]
   print(j,k,len(a),[int(sum(abs(a[:,6]-1272)<=m)) for m in [42,46,50,54,58]])
   if j==8:print(' '.join('%.2f:%d'%(t,r) for t,y,x,v,s,l,r,p,q in a))
