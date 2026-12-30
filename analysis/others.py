s=open("track.py").read()
s=s[:s.index('def make')]+'''windows=[(40,44,460,711),(73,78,300,715),(88,92,510,711),(93,96,405,711),(121,126,350,711),(147,151,459,712),(160,163,500,700)]
def make(ind):
 a,b,x1,x2=windows[ind]
'''+s[s.index(' q=A'):s.index(' # apex')]+'''
 v=[(165,285),(307,488),(60,177),(177,351),(213,384),(120,287),(67,190)][ind]
 x0,xh=[(543,617),(438,555),(562,643),(488,605),(467,587),(538,633),(547,639)][ind]
 y0,yh=[(463,526),(393,484),(423,515),(417,515),(413,506),(449,512),(449,510)][ind]
 base=[464,498,465,457,465,516,449][ind]
'''+s[s.index(' cand=[]'):]
s=s.replace('12 if ind<8 else 22','20').replace('vx*.065','vx*(-.103 if ind in (1,5) else -.05)').replace('48*t**3','(-48 if ind in (1,5) else -25)*t**3').replace('t+.065*t*t','t+(-.103 if ind in (1,5) else -.05)*t*t').replace('180 if ind<8 else 225','240').replace('180//3','199//3').replace('ys<60','ys<66').replace("range(11)","range(7)").replace("'t%d.txt'","'p%d.txt'").replace('size=(5,5,5)','size=(3,3,3)').replace('vals[n]<.28','vals[n]<.35')
exec(s)
