from plot import *
rows=[]
for a,b in [(16,25),(25,35),(40,49),(69,79),(82,89),(93,99),(119,130),(136,144),(155,164),(165,172),(174,179)]:
 last=None; row=[]
 for i in range(a*10,b*10):
  f=s[i,:,:80]
  if last is None or abs(f.astype(float)-last).mean()>9:
   last=f.astype(float)
   z=np.zeros((60,83,3),np.uint8);z[20:,:80]=f
   c.putText(z,str(i/10),(0,15),0,.45,(255,255,255),1,c.LINE_AA)
   row.append(z)
 while len(row)%19: row.append(z*0)
 for j in range(0,len(row),19):rows.append(np.hstack(row[j:j+19]))
c.imwrite('scores.jpg',np.vstack(rows))
