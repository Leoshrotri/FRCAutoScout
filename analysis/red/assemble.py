from pathlib import Path
import numpy as np, json,base64,re
root=Path(__file__).parent
ns={}
exec(Path('tally.py').read_text().split("if __name__")[0].replace('return t,xx','return d,xx'),ns)
exec(Path('review.py').read_text().split('data=',1)[1].split('url=')[0].join(['data=','']),ns)
data=ns['data']
phases=['Auto','Transition','Shift 1','Shift 2','Shift 3','Shift 4','Endgame']
events=[]
for name,n in [('v',11),('p',7)]:
 for i in range(n):
  d,xx=ns['shots'](name,i)
  if name=='v':
   if not i:
    w=np.loadtxt('v0.txt');d=np.vstack([d,w[np.isin(w[:,0],[19.05,19.35])]])
   g=410 if i<9 else 445
   ph=phases.index(data[i][0])
   r=i+1
   c=.065;h=48
  else:
   g=[464,498,465,457,465,516,449][i];ph=[1,3,3,3,5,6,6][i];r=0;c=-.103 if i in (1,5) else -.05;h=-48 if i in (1,5) else -25
  for j,(t,y,x,v,*_) in enumerate(d):
   status=-1
   if r:
    if data[i][3]==len(d):status=1
    elif i in [6,10]:status=int(597<=xx[j]<=695)
   events.append([float(t),int(x),int(y),int(v),g,ph,r,status,c,h,int(i==0 and t in [19.05,19.35] and r>0)])
events.sort()
assert sum(bool(e[6]) for e in events)==259
s=Path('blue/site.html').read_text()
def sub(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b)
def between(a,b,rep):
 global s
 x=s.index(a);y=s.index(b,x)
 s=s[:x]+rep+s[y:]
sub('Tidal Tumble Q47','Tidal Tumble Q12')
sub('BLUE ALLIANCE','RED ALLIANCE')
sub('<a href="Mirage-Q12.html">Q12</a><span>Q47</span>','<span>Q12</span><a href="Mirage-Q47.html">Q47</a>')
sub('Qualification 47 · Center start. Estimates for Mirage alone, excluding 4414 High Tide, 8005 and human throws.', 'Qualification 12 · Far-side start. Estimates for Mirage alone, excluding 973, 980 and human throws.')
for a,b in [('220','259'),('196','234'),('24','25'),('89.1%','90.3%')]:
 sub('>'+a+'<','>'+b+'<')
for a,b in [('#135ec7','#ba3047'),('#246ad5','#c43950'),('#185ebb','#b32a41'),('#226484','#a6293c'),('OMIWogOCcVQ','fsCkn4IcjmE'),('2026catt_qm47','2026catt_qm12'),('min="12" max="183" value="76"','min="8" max="180" value="157"'),('Blue side','Red side')]:sub(a,b)
sub('Shift 2</strong>','Endgame</strong>')
sub('Likely out</span>', 'Likely out</span><span><i class="dot mixed"></i>Run estimate</span>')
sub('</style>','''.dot.mixed,.ticks i.mixed{background:#ac92f6}.ticks i.weak{background:#ffcf5a;height:17px}.readouts b{font-size:clamp(17px,1.8vw,25px)}.readouts b.range{font-size:18px}.readouts{grid-template-columns:repeat(2,minmax(0,1fr))}.apex{font-weight:400;font-size:13px;border:0;margin:6px 0 0;padding:0}.apex summary{font-size:13px;color:#0b6489}.apex button{padding:3px;margin:3px 1px;font-size:12px}.apex .weak{background:#ffefba}.apex a{display:block;margin:6px 0}#status{min-height:74px}.dl{display:flex;align-items:center;gap:12px;flex-wrap:wrap}.dl a{font-size:14px}
@media(max-width:800px){.readouts{grid-template-columns:repeat(4,minmax(0,1fr))}.readouts b,.readouts b.range{font-size:clamp(14px,3.8vw,20px)}#status{min-height:36px}}@media(max-width:480px){.readouts b.range{font-size:13px}aside{grid-template-columns:1fr 2.85fr;column-gap:5px}}
</style>''')
between('The replay opens during','</p>', '''The replay opens on an endgame volley. Press Start for auto. The red number is the broadcast match score, including penalties. The panel counts only 9995. A range appears when the run total is clearer than individual outcomes. It narrows as shots arrive.''')
orig=(root/'original.html').read_text()
dl=re.search('<a href="data:text/csv.*?</a>',orig).group()
sub('<button class="outline" id="csv">Download shot log ↓</button>','<div class="dl">'+dl+'<button class="outline" id="csv">Download shot log ↓</button></div>')
sub('Blue alliance cross-check','Red alliance cross-check')
sub('Blue total</td><td>823</td><td>810</td><td>+13','Red total</td><td>396</td><td>406</td><td>−10')
between('<div class="callout">','</main>', '''<div class="callout"><b>396 visual vs. 406 official</b><p>The visual estimate for Red came in 10 fuel below <a href="https://www.thebluealliance.com/match/2026catt_qm12">The Blue Alliance</a>, a gap of 2.5%. Endgame accounts for seven of those ten. The official 436 points include 30 foul points.</p>
<p>The alliance check compares projected paths from all three robots and human throws with the official fuel count. Mirage’s estimate also uses the broadcast fuel counter during isolated runs. The 2.5% gap cannot tell us how accurate the individual count is.</p>
<p><a href="https://firstfrc.blob.core.windows.net/frc2026/Manual/HTML/2026GameManual.htm">FIRST §6.5</a> allows up to three seconds for fuel to register after 0:00. The replay continues through that window.</p></div></div>
<details open><summary>How to read the tracking</summary>
<p><b>Robot identity.</b> I followed the far-side turret using its route, white rear emblem and shot direction. The brackets interpolate between positions marked by hand. Dashed gold brackets mean the robot is partly or fully hidden, often behind the red hub.</p>
<p><b>Ball paths.</b> The circles follow curves fitted to moving yellow regions in successive frames. Gray paths show selected partner shots when enabled. The two dashed yellow paths near 0:19 mark possible overlapping attempts. Both count in the estimate of 259.</p>
<p><b>Scoring.</b> Cyan and orange mark likely makes and misses where the paths or the full run support that call. Purple means the run total is estimated but the specific outcome is unresolved. For example, 25 apparent attempts at 2:16–2:22 correspond to a 12-point increase. During that run, the counter shows the possible range among completed shots, then settles on 12 for the run. The camera cannot see the sensors or every rebound.</p>
<p><b>Timing.</b> The clock and match score come directly from the broadcast. The field image and graphics can be slightly out of sync. Shots crossing a boundary stay with their original scoring run. Accuracy uses completed flights. The silent replay follows the red side, with a brief pan to keep Mirage in view. Outside the controls, use the arrow keys to step one frame at a time.</p></details>
<footer><a href="Mirage-Q47.html">Qualification 47 →</a><a href="https://www.thebluealliance.com/match/2026catt_qm12">TBA results · 8005B</a><a href="https://www.youtube.com/watch?v=fsCkn4IcjmE">Match broadcast · 9995</a></footer>
''')
between('starts=[','const mine=', '''starts=[10.6,33.6,43.6,68.6,93.6,118.6,143.6],official=[60,28,0,132,0,88,98],visual=[59,25,0,132,0,89,91];
const phaseNotes=[
'Two volleys from behind the red hub. Two possible attempts near 0:19 overlap other balls.',
'Two short groups of three and four shots near the end of transition.',
'Red goes inactive. Watch Mirage collect fuel along the far wall.',
'Three runs. A second robot’s longer diagonal stream crosses Mirage’s short arc.',
'Mirage collects in neutral and returns behind the hub.',
'Four early shots drift right. In the later run, the counter rises by 12 across 25 apparent attempts.',
'Mirage moves left of the hub and finishes with a longer shot from the near side.'
];
const notes=__NOTES__, estimates=__MAKES__;
function flight(y,g,h,level,dir){
 let d=dir*Math.sqrt((level-y)/g);
 for(let i=0;i<4;i++)d=dir*Math.sqrt((level-y)/(g+h*d));
 return d
}
const shots=raw.map(([t,x,y,vx,g,p,r,ok,c,h,weak],id)=>({t,x,y,vx,g,p,r,ok,c,h,weak,id,launch:t+flight(y,g,h,r===11?684:r&&r<9?557:588,-1),end:t+flight(y,g,h,546,1)})).sort((a,b)=>a.t-b.t);
''')
sub('sum=a=>a.reduce((n,s)=>n+s.ok,0)','sum=a=>[...new Set(a.map(s=>s.r))].reduce((n,i)=>n+estimates[i],0)')
sub('i===0?13','i===0?9')
sub('sum(shots.filter(s=>s.p===i))+(i===0?10:0)','visual[i]')
sub('[11,1,2,3,4,5,6,7,8,9,10]','[1,2,3,4,5,6,7,8,9,10,11]')
sub('runs.push({start,end,i});', '''runs.push({start,end,i,a,unknown:a.filter(s=>s.ok<0).length,unresolved:estimates[i]-a.filter(s=>s.ok===1).length});
 let log='<details class="apex"><summary>Shot peaks · '+a.length+'</summary>'+a.map(s=>'<button class="'+(s.weak?'weak':'')+'" data-peak="'+s.id+'">'+s.t.toFixed(2)+(s.weak?'?':'')+'</button>').join('')+'<a target="_blank" rel="noopener" href="https://www.youtube.com/watch?v=fsCkn4IcjmE&amp;t='+Math.floor(start)+'s">Watch on YouTube ↗</a></details>';''')
sub('[2,5,6,7,11].includes','[1,2,4,6,7,8,11].includes')
sub('+notes[i],i);','+notes[i]+log,i);')
sub('100*(t-12)/171','100*(t-8)/172')
sub("s.ok?'':'no'","s.weak?'weak':s.ok<0?'mixed':s.ok?'':'no'")
sub('s.vx*(d-.06*d*d),s.y+s.g*d*d','s.vx*(d+s.c*d*d),s.y+(s.g+s.h*d)*d*d')
sub("landed?(s.ok?'#43fff0':'#ff9b4c'):'#60f5ff'", "landed?(s.ok<0?'#c5a5ff':s.ok?'#43fff0':'#ff9b4c'):s.weak?'#ffd351':'#60f5ff'")
sub('ctx.save();ctx.globalAlpha=other?.5:1;', 'ctx.save();ctx.globalAlpha=other?.5:1;if(s.weak)ctx.setLineDash([6,4]);')
sub('let oldP=-1','const pan=t=>Math.round(120*Math.max(0,Math.min(1,t-129,134-t)))*2;let oldP=-1')
sub('(x<1100?x+100:1200+(x-1100)*.55)-544','(x<825?x*.52+650*.48:x-85)-pan(t)')
sub('ctx.translate(-544,-200)','ctx.translate(-pan(t),-200)')
sub('Math.max(12,Math.min(183','Math.max(8,Math.min(180')
sub('v.currentTime||76','v.currentTime||157')
between(' let n=0,done=0,ok=0;', ' if(p!==oldP', ''' let n=0,done=0,low=0,high=0;
 for(let run of runs){
  let k=0;
  for(let s of run.a){
   if(t>=s.launch)n++;
   if(t>=s.end){done++;if(s.ok<0)k++;else{low+=s.ok;high+=s.ok}}
  }
  low+=Math.max(0,run.unresolved-(run.unknown-k));high+=Math.min(k,run.unresolved);
 }
 const range=low!==high;
 $('shots').textContent=n;$('made').textContent=range?low+'–'+high:low;$('air').textContent=n-done;
 $('rate').textContent=range?Math.floor(low*100/done)+'–'+Math.ceil(high*100/done)+'%':pct(low,done);
 for(let k of ['made','rate'])$(k).classList.toggle('range',range);
 $('stamp').textContent=dec(t)+' / 3:00';$('seek').value=t;$('elapsed').style.width=before(t)+'%';
 $('phase').textContent=t<10.6?'Far-side start':t>=176.6?'Final review':t>=173.6?'Processing':t>=30.6&&t<33.6?'Auto review':phases[p];
 let scenes=['','First auto volley','Second auto volley','Two short groups','Overlapping streams','Isolated volley','Two far-side shots','Opening Shift 4 volley','Second Shift 4 volley','Left of the hub','Far-wall volley','Final long shots'];
 $('status').textContent=t>=176.6?'Red finishes with 406 fuel and 30 foul points.':r?scenes[r]+' · '+now.a.filter(s=>s.launch<=t).length+' of '+now.a.length+' attempts.'+(range?' Individual outcomes uncertain.':hidden?' Position estimated.':''):t>=173.6?'Fuel can still register for up to three seconds after zero.':hidden?'View obstructed. Dashed brackets mark the estimated location.':t<16?'Watch the red turret collect fuel on the far side.':'Following 9995 between volleys.';
''')
sub('182.99','179.99');sub('v.currentTime=12','v.currentTime=8')
sub('v.currentTime>=183','v.currentTime>=180');sub('v.currentTime>183','v.currentTime>180');sub('v.currentTime=183','v.currentTime=180')
sub('go(76.4)','go(156.4)');sub('go(12,true)','go(8,true)');sub('?.t??183','?.t??180');sub('?.t??12','?.t??8')
sub("review(173,false)","review(171,false)")
sub('let oldP=', 'let oldP=')
sub("v.onseeked=render;", """v.onseeked=render;v.onloadeddata=render;
for(let b of document.querySelectorAll('button[data-peak]'))b.onclick=()=>{go(shots.find(s=>s.id===+b.dataset.peak).t);$('player').scrollIntoView({block:'center',behavior:'smooth'})};
""")
sub("s.ok?'likely in':'likely out'", "s.ok<0?'run estimate only':s.ok?'likely in':'likely out',estimates[s.r],s.weak?'possible':'tracked'")
sub('projection,apex_x','outcome_estimate,run_scored_estimate,attempt,apex_x')
sub("'Q47'", "'Q12'")
sub('Mirage-Q47-shots.csv','Mirage-Q12-shots.csv')
sub("let text=hidden?'9995 ?':'9995',pw=hidden?92:76,top=y>737?-u-32:u+4;", """let text=hidden?'9995 ?':'9995',pw=hidden?92:76,top=u+4;
 if(t>153.4 && t<171.9){
   ctx.translate(-w-44,-u+3);top=-14;
 } else if(y>=710) {ctx.translate(-w-48,0);top=-20}
""")
sub("Red finishes with 406 fuel and 30 foul points.", "The live graphic holds at 432. Red finishes with 436 points, including 406 fuel.")
sub("The official 436 points include 30 foul points.", "The live graphic holds at 432. The <a href='https://www.youtube.com/watch?v=fsCkn4IcjmE&amp;t=204s'>final results screen</a> shows 436 points, including 406 fuel and 30 foul points.")
sub("let text=hidden?'9995 ?':'9995',pw=hidden?92:76", "let text=hidden?'9995 ?':'9995',pw=hidden?92:76")
sub("const mine=shots.filter(s=>s.r)", "const mine=shots.filter(s=>s.r)")
sub("dec=t=>tm(t)+'.'+Math.floor(t*10)%10", "dec=t=>tm(t)+'.'+String(Math.floor(t*100+.00001)%100).padStart(2,'0')")
sub("$('.nonexistent')","") if False else None
sub("v.currentTime+.01", "v.currentTime+.005")
sub("v.currentTime-.01", "v.currentTime-.005")
sub("A range appears when the run total is clearer than individual outcomes. It narrows as shots arrive.", "When individual outcomes are unclear, the counter shows a range until the run ends.")
sub("v.onloadedmetadata=()=>go(156.4)", "v.onloadedmetadata=()=>go(156.4)")
sub('__PATH__',json.dumps([list(map(float,l.split())) for l in (root/'path.txt').read_text().splitlines()]))
sub('__DATA__',json.dumps(events,separators=(',',':')))
sub('__NOTES__',json.dumps(['']+[q[-1] for q in data]))
sub('__MAKES__',json.dumps([0]+[q[3] for q in data]))
(root/'site.html').write_text(s)
sub('__MEDIA__',base64.b64encode((root/'pan.mp4').read_bytes()).decode())
(root/'ready.html').write_text(s)
(root/'ready.html').replace('../outputs/Mirage-Q12.html')
