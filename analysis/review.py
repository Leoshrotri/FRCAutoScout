from tally import *
import csv,html,io,urllib.parse
data=[
('Auto',16,23,22,'Two paths around 0:19 overlap heavily. I included both as possible attempts. Long throws cross this burst.'),
('Auto',27,33,27,'The turret fires from behind the hub. Several long throws arrive from the left. The apparent perfect run is uncertain.'),
('Transition',44,47,5,'Two groups of three and four shots. The counter rises from 83 to 88 after the preceding burst.'),
('Shift 2',68,78,49,'The far-side stream overlaps a second stream from the left around 1:14–1:16. The split between robots is an estimate.'),
('Shift 2',81,87,22,'The fuel counter rises from 162 to 184. Mirage has the clearest shooting path during this run.'),
('Shift 2',93,96,2,'Two nearly vertical paths bracket the other robot’s diagonal volley. The second arrives near the shift change.'),
('Shift 4',118,129,44,'Four early paths drift right. Two streams overlap around 2:02–2:04, making the split uncertain.'),
('Shift 4',135,143,12,'The counter rises from 296 to 308 with no other clear red shooter. Several shots that appear on target from this angle do not register.'),
('Endgame',154,160,26,'The counter rises from 336 to 362 before the next robot’s volley reaches the hub.'),
('Endgame',165,170,21,'The 21-shot stream follows a separate long throw. I excluded the earlier point from Mirage’s tally.'),
('Endgame',173,176,4,'Five late arcs. Red had 402 fuel before this burst and finished with 406. The fifth outcome is uncertain.')]
checks=[('Auto',59,60),('Transition',25,28),('Shift 2',132,132),('Shift 4',89,88),('Endgame',91,98)]
url='https://www.youtube.com/watch?v=fsCkn4IcjmE'
tba='https://www.thebluealliance.com/match/2026catt_qm12'
def ts(t):return '%d:%02d'%(t//60,t%60)
def link(a):return url+'&amp;t='+str(a)+'s'
rows='';att=made=0
out=io.StringIO();w=csv.writer(out)
w.writerow(['Event','Match','Team','Phase','Start (s)','End (s)','Estimated shots','Estimated scored','Estimated misses','Estimated accuracy','Video','Review notes'])
for i,(phase,a,b,s,note) in enumerate(data):
 t,x=shots('v',i)
 points=[(r,False) for r in t]
 if i==0:points+= [(19.050,True),(19.350,True)]
 pts=sorted(points);l=len(pts);att+=l;made+=s
 axis=''.join(f'<i class="{"weak" if weak else ""}" style="left:{(u-a)/(b-a)*100:.3f}%"></i>' for u,weak in pts)
 times=' · '.join('%.2f%s'%(u,'?' if weak else '') for u,weak in pts)
 rows+=f'''<tr><td><a href="{link(a)}" target="_blank">{ts(a)}–{ts(b)} ↗</a><small>{phase}</small></td><td>{l}</td><td>{s}</td><td>{l-s}</td><td>{s/l:.0%}</td><td class="note"><details><summary>{note}</summary><div class="track">{axis}</div><small>Estimated arc peaks in video seconds</small><p>{times}</p></details></td></tr>'''
 w.writerow(['Tidal Tumble 2026','Q12','9995',phase,a,b,l,s,l-s,f'{s/l:.1%}',url+'&t=%ds'%a,note])
print(att,made,made/att)
assert att==259 and made==234
body=''.join(f'<tr><td>{p}</td><td>{v}</td><td>{r}</td><td>{v-r:+d}</td></tr>' for p,v,r in checks)
result=f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Mirage • Tidal Tumble Q12</title>
<style>
*{{box-sizing:border-box}}body{{margin:0 auto;padding:36px 5% 72px;max-width:1130px;background:#f6f7f8;color:#182734;font:16px/1.5 system-ui,sans-serif;font-variant-numeric:tabular-nums}}h1{{letter-spacing:-.04em;font-size:clamp(28px,5vw,46px);margin:7px 0}}h2{{margin:32px 0 8px;letter-spacing:-.025em;font-size:23px}}p{{max-width:850px;margin:6px 0 13px}}.top{{font-size:13px;font-weight:750;color:#ad2637;letter-spacing:.1em}}a{{color:#125d70;text-underline-offset:3px}}.stats{{background:#112d3b;display:grid;grid-template-columns:repeat(4,1fr);padding:20px;color:#e3edf0;border-left:5px solid #d54150;gap:12px;margin:22px 0}}strong{{display:block;font-size:clamp(24px,4.2vw,40px);color:white}}.wrap{{overflow:auto}}table{{width:100%;border-collapse:collapse;font-size:14px;background:white}}th,td{{padding:12px;text-align:right;border-bottom:1px solid #d7dfe1;vertical-align:top}}th{{background:#e5ecee}}th:first-child,td:first-child,.note{{text-align:left}}td:first-child{{white-space:nowrap;font-weight:600}}.note{{min-width:300px;width:51%}}small{{display:block;color:#54646e;font-weight:500}}summary{{cursor:pointer}}tfoot{{font-weight:750;background:#e6edef}}.track{{position:relative;margin:16px 0 6px;height:24px;background:#ebf1f2}}i{{position:absolute;height:24px;width:2px;background:#12647b}}i.weak{{background:#c03145}}details p{{font-size:12px;color:#365362}}.foot{{font-size:14px;margin-top:18px}}@media(max-width:680px){{.stats{{grid-template-columns:1fr 1fr}}body{{padding:24px 12px}}td,th{{padding:9px}}}}@media print{{.wrap{{overflow:visible}}table{{font-size:11px}}td,th{{padding:5px}}tr{{break-inside:avoid}}.stats{{color:#182734;background:white}}strong{{color:#182734}}}}
</style>
<div class="top">TIDAL TUMBLE 2026 &nbsp; / &nbsp; QUALIFICATION 12 &nbsp; / &nbsp; RED</div>
<h1>9995 · Mirage</h1>
<p>Video scouting estimate for the far-side turret robot, listed as 8005B on The Blue Alliance. The robot totals exclude alliance partners and human throws.</p>
<div class="stats"><div><strong>{att}</strong>Shots</div><div><strong>{made}</strong>Fuel scored</div><div><strong>{att-made}</strong>Unscored</div><div><strong>{made/att:.1%}</strong>Accuracy</div></div>
<h2>Shooting runs</h2><p>Open a time range to watch the replay or expand a note to see the estimated time of each ball’s highest point. A question mark flags the two least certain auto attempts. Times refer to the video clock.</p>
<div class="wrap"><table><thead><tr><th>Video</th><th>Shots</th><th>Scored</th><th>Unscored</th><th>Accuracy</th><th class="note">Review notes</th></tr></thead><tbody>{rows}</tbody><tfoot><tr><td>Total</td><td>{att}</td><td>{made}</td><td>{att-made}</td><td>{made/att:.1%}</td><td></td></tr></tfoot></table></div>
<p class="foot"><a href="data:text/csv;charset=utf-8,{urllib.parse.quote(out.getvalue())}" download="Mirage-Q12.csv">Download the run log as CSV</a></p>
<h2>Red alliance cross-check</h2>
<p>The video-only estimate came to <b>396 apparent scores</b>, 10 below the 406 fuel points on <a href="{tba}">The Blue Alliance</a>. Red also received 30 foul points. Inactive shifts 1 and 3 had no scoring runs.</p>
<div class="wrap"><table><thead><tr><th>Period</th><th>Video only</th><th>TBA fuel</th><th>Difference</th></tr></thead><tbody>{body}</tbody><tfoot><tr><td>Red total</td><td>396</td><td>406</td><td>−10</td></tr></tfoot></table></div>
<h2>How to read the counts</h2>
<p>I tracked yellow balls in successive frames and separated arcs by their origin and direction. For the alliance check I projected red shots and human throws to the height of the hub and counted paths that lined up with its opening. I did not force that total to match the published score. The camera cannot resolve depth or show the internal sensors.</p>
<p>The individual estimate also uses changes in the broadcast fuel counter during isolated runs. During simultaneous volleys I estimated Mirage’s share from its trajectory and visible rebounds. A counted arc can hide another ball, and shots heading toward the opening can bounce away. The 2.5% alliance discrepancy is not an error bound on Mirage’s total.</p>
<p class="foot"><a href="{url}">Full match</a> &nbsp; · &nbsp; <a href="{tba}">Official breakdown on TBA</a></p></html>'''
open('../outputs/Mirage-Q12.html','w').write(result)
