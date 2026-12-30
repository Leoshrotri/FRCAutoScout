from tally import *
# horizontal limits from hub
def calc(lo,hi):
 g=[]
 for n,N in [('v',11),('p',7)]:
  scores=[]
  for i in range(N):
   t,x=shots(n,i)
   scores.append(int(sum((x>=lo)&(x<=hi))))
  if n=='v': s=scores;g.append([sum(s[:2]),s[2],sum(s[3:6]),sum(s[6:8]),sum(s[8:])])
  else: s=scores;g.append([0,s[0],sum(s[1:4]),s[4],sum(s[5:])])
 hp=[[681,584,645,633,709,607,610,727,697,573,682,678,634,750,722,724,522,688,728,687],[601,738],[],[761],[674]]
 g.append([sum(lo<=x<=hi for x in l) for l in hp])
 print(lo,hi,g,np.sum(g,axis=0),np.sum(g))
for l,h in [(600,690),(598,692),(596,694),(594,696),(604,686)]:calc(l,h)
