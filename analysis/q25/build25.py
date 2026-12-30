from events import *
import re,base64,json,urllib.parse
from pathlib import Path
out=Path('../../outputs')
s=Path('../red/site.html').read_text()
def sub(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b)
def cut(a,b,q):
 global s
 i=s.index(a);j=s.index(b,i);s=s[:i]+q+s[j:]
def js(x):return json.dumps(x,separators=(',',':'))
A=[[q for q in E if q[6]==k] for k in range(11)]
est=[0]+[sum(q[7] for q in a) for a in A[1:]]
n=sum(map(len,A[1:]));m=sum(est);print(n,m,m/n)
notes=['','Mirage stops at the near bump but fires back toward the hub. Long throws come from the opposite direction.','The release point moves left with Mirage. The final long flight is faint.','Look below Clockwork’s higher arc for the stream from the near wall.','The stream shifts left and gets higher as Mirage moves away. The final four are tentative.','Clockwork passes behind Mirage. I used the steadier lower stream and excluded coincident tracks that follow Clockwork.','Follow the source from the left corner toward the hub. Multiple arcs cross as Mirage advances.','All three shoot close together. I counted only the short group aligned with the near rail.','Mirage stays still while Clockwork moves across the far side. Several shots approach the right rim.','The lower group comes from the stationary robot left of the hub.','The short, steady arc comes from the back wall. Clockwork shoots from the near corner and SCORPS shoots closer to the hub.']
csv='run,first_apex_s,last_apex_s,shots,likely_in,notes\n'+''.join(f'{i},{a[0][0]},{a[-1][0]},{len(a)},{est[i]},"{notes[i]}"\n' for i,a in enumerate(A) if i)
cut('data:text/csv','" download=', 'data:text/csv;charset=utf-8,'+urllib.parse.quote(csv))
for a,b in [('Q12','Q25'),('qm12','qm25'),('fsCkn4IcjmE','kd17Vc5VWeI'),('Qualification 12 · Far-side start. Estimates for Mirage alone, excluding 973, 980 and human throws.','Qualification 25 · Near-camera start. Mirage only, excluding Clockwork (4322), SCORPS (6934) and human throws.'),('>259<',f'>{n}<'),('>234<',f'>{m}<'),('>25<',f'>{n-m}<'),('90.3%',f'{m/n:.1%}'),('396</td><td>406</td><td>−10','530</td><td>531</td><td>−1')]:sub(a,b)
cut('<div class="callout">','<p><a href="https://firstfrc','''<div class="callout"><b>530 visual vs. 531 official</b><p>Red’s projected total is one below <a href="https://www.thebluealliance.com/match/2026catt_qm25">The Blue Alliance</a>. Auto is four low and Shift 3 is three high. These differences offset each other. The gap cannot establish Mirage’s individual accuracy.</p><p>The live graphic stops at 513. The <a href="https://www.youtube.com/watch?v=kd17Vc5VWeI&amp;t=204s">results screen</a> shows 47 auto and 484 teleop fuel. The extra 18 count for Red. Only visible paths contribute to Mirage’s estimate.</p>''')
cut('I followed the far-side','<p><b>Timing.', '''Mirage starts near the camera, SCORPS in the middle and Clockwork on the far side. The brackets interpolate hand-marked positions. Gold dashes indicate obstructed views.</p>
<p><b>Ball paths.</b> I fitted curves to moving yellow regions across frames and compared the projected launch points with each robot. Gold dashed circles mark weaker detections. Gray paths include other robots and long throws. The last run and the three-way overlap near 2:00 are especially hard to separate.</p>
<p><b>Scoring.</b> Cyan marks paths projected within 45 pixels of the hub center at rim height. Orange marks paths outside that band. This single view cannot show depth, every bounce or sensor timing. The same test applies to all Red paths. Even an apparent perfect run can include misses.</p>
''')
sub('with a brief pan','with two pans')
sub('Other robot paths','Other Red paths')
cut('path=[[','function flight','path='+js([list(map(float,l.split())) for l in Path('path.txt').read_text().splitlines()])+',raw='+js(E)+''';
const phases=['Auto','Transition','Shift 1','Shift 2','Shift 3','Shift 4','Endgame'],starts=[13.2,36.3,46.3,71.2,96.3,121.2,146.2],official=[47,9,130,0,154,0,191],visual='''+js(V)+''';
const phaseNotes=['Stuck beside the near bump, Mirage still fires a short volley.','Mirage breaks free. The first moving volley is grouped with Shift 1.','Three runs from the near lane. The last shots reach the changeover.','Follow the pan into the opposite corner.','Watch for Clockwork crossing behind the lower stream.','Another trip across the field for fuel.','Three runs, finishing with closely spaced partner shots.'];
const notes='''+js(notes)+',estimates='+js(est)+';\n')
for a,b in [('r===11?684:r&&r<9?557:588','[588,662,660,644,655,685,627,690,636,630,580][r]'),('g,h,546','g,h,549'),('i===0?9','i===0?11'),('9,10,11]','9,10]'),('1,2,4,6,7,8,11','2,4,5,6,7,8,10'),('(t-8)/172','(t-11)/170'),('min="8" max="180" value="157"','min="11" max="181" value="149"'),('Math.max(8,Math.min(180','Math.max(11,Math.min(181'),('||157','||149'),(' / 3:00',' / 3:01'),('179.99','180.99'),('v.currentTime=8','v.currentTime=11'),('v.currentTime>=180','v.currentTime>=181'),('v.currentTime>180','v.currentTime>181'),('v.currentTime=180','v.currentTime=181'),('go(156.4)','go(149.2)'),('go(8,true)','go(11,true)'),('??180','??181'),('??8','??11'),('176.6','179.2'),('173.6?','176.2?'),('The live graphic holds at 432. Red finishes with 436 points, including 406 fuel.','Red finishes with 531 fuel, 18 above the frozen graphic.'),('Watch the red turret collect fuel on the far side.','Watch Mirage start on the near side.')]:
 if a=='176.6':a='t>=176.6';b='t>=179.2'
 sub(a,b)
cut(' if(t>153.4',' ctx.fillStyle='," if(y>=710){ctx.translate(x<190?w+48:-w-48,0);top=-20}\n")
cut('const pan=t','let oldP','const pan=t=>2*Math.round(280*Math.max(0,Math.min(1,(t-75.5)/2,(91-t)/2),Math.min(1,(t-123.4)/2,(132-t)/2)));')
cut("$('phase').textContent=", " $('status').textContent=", """$('phase').textContent=t<13.2?'Near-side start':t>=179.2?'Final review':t>=176.2?'Processing':t>=33.2&&t<36.3?'Auto review':phases[p];
 let scenes=['','Near bump','Moving left','Near wall','Left corner','Near rail','Moving right','Three streams','Opening endgame volley','Stationary volley','Back wall'];
""")
sub("t<16?'Watch","t>=19&&t<38.4?'Mirage is stuck beside the near bump.':t<16?'Watch")
sub('<span><i class="dot mixed"></i>Run estimate</span>','<span>Gold dashes · uncertain</span>')
Path('site.html').write_text(s)
sub('__MEDIA__',base64.b64encode(Path('pan.mp4').read_bytes()).decode())
(out/'Mirage-Q25.html').write_text(s)
for i in [12,25,47]:
 p=out/f'Mirage-Q{i}.html'
 nav='<nav><a href="index.html">FRCAutoScout</a>'+''.join(f'<span>Q{j}</span>' if i==j else f'<a href="Mirage-Q{j}.html">Q{j}</a>' for j in [12,25,47])+'</nav>'
 p.write_text(re.sub('<nav>.*?</nav>',nav,p.read_text()))
