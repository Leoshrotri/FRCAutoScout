'use strict';
const remoteEngine='https://leoshrotri--frcautoscout-web.us-east.modal.run';
const usingCloud=!!remoteEngine && location.hostname==='leoshrotri.github.io';
const engine=usingCloud?remoteEngine:'http://127.0.0.1:8765';
const replay=$('replay'), overlay=$('overlay'),brush=overlay.getContext('2d');
let report=null, activeJob='', refreshTimer;
function connection(ok){
 if(usingCloud){$('engineState').textContent=ok?'Cloud connected':'Cloud unavailable';return}
 $('engineState').textContent=ok?'● Local engine connected':'Local engine offline';
 $('connect').hidden=ok;
}
if(usingCloud){
 $('engineState').textContent='Cloud analysis · first request may take a minute';
 $('waiting').querySelector('small').textContent='Processing on a shared cloud CPU. This may take several minutes. Keep this page open.';
}else fetch(engine+'/api/health',{signal:AbortSignal.timeout(3500)}).then(r=>r.json()).then(j=>connection(j.service==='FRCAutoScout')).catch(()=>connection(false));
const pct=(x,n)=>n?(x*100/n).toFixed(1)+'%':'—';
async function automatic(key,teamNumber,file=null){
 if(location.protocol==='file:'&&!file){
  location.href=engine+'/#match='+key+'&team='+teamNumber;return
 }
 const known=matches.find(a=>a[1]===key&&teamNumber==='9995');
 function reviewed(){
  if(!known)return;
  const ref=document.createElement('a');ref.href='Mirage-Q'+known[0]+'.html';ref.textContent=' Open reviewed Q'+known[0]+' →';
  $('msg').append(ref)
 }
 if(!/^[1-9]\d{0,4}$/.test(teamNumber))return msg('Enter the one to five digits printed on the bumper.');
 clearTimeout(refreshTimer);replay.pause();$('analysis').hidden=true;
 $('waiting').hidden=false;$('progress').value=0;$('step').textContent=usingCloud?'Connecting to the cloud…':'Connecting to the local engine…';
 $('form').querySelector('button').disabled=true;
 function done(){$('waiting').hidden=true;$('form').querySelector('button').disabled=false}
 function fail(e){done();msg(e.message);connection(false)}
 try{
  let upload;
  if(file){
   if(file.size>450000000||!file.size){done();msg('Use an MP4 under 450 MB.');return}
   for(let pos=0;pos<file.size;pos+=2800000){
    $('step').textContent='Uploading MP4 · '+Math.floor(100*pos/file.size)+'%';
    const rr=await fetch(engine+'/api/upload/'+(upload||'new'),{method:'POST',body:file.slice(pos,pos+2800000)});
    const chunk=await rr.json();
    if(chunk.error){done();msg(chunk.error);return}
    upload=chunk.upload;
   }
  }
  const response=await fetch(engine+'/api/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key,team:teamNumber,upload})});
  const data=await response.json();connection(true);
  if(data.error){done();msg(data.error);return}
  activeJob=data.job;
  async function poll(){
   try{
    const j=await (await fetch(engine+'/api/status/'+activeJob)).json();
    if(j.error){done();msg(j.error);reviewed();return}
    $('progress').value=j.pct;$('step').textContent=j.label+' · '+j.pct+'%';
    if(j.result){done();showReport(j.result,file);reviewed();return}
    refreshTimer=setTimeout(poll,1200);
   }catch(e){fail(new Error(usingCloud?'The cloud engine disconnected. Try again.':'The analysis engine disconnected. Start it again to resume with cached video.'))}
  }
  poll();
 }catch(e){fail(new Error(usingCloud?'Could not reach the cloud engine. Try again later.':'Start FRCAutoScout on this computer and open the local site to analyze a match.'))}
}
function showReport(data,file){
 report=data;
 const {key,team,path,reads,events,coverage}=data,n=events.length,scored=events.filter(q=>q[7]).length;
 $('analysis').hidden=false;$('autoName').textContent='Team '+team;
 $('original').hidden=!!file; $('original').href='https://www.youtube.com/watch?v='+key;
 $('attempts').textContent=n||'—';$('makes').textContent=n?scored:'—';
 $('accuracy').textContent=pct(scored,n);$('coverage').textContent=coverage+'%';
 $('warning').textContent=!n?'No attributable flights detected. Results are inconclusive.':
 (coverage<70||reads<12?'Low confidence. ':'Partial estimate. ')+
 'Counts cover detected flights only. Missing stretches and overlapping shots may change the result.';
 if(data.limited)$('warning').textContent+=' High hub position. The top of some flights may be hidden.';
 $('evidence').textContent=reads+' matching bumper reads · '+events.filter(q=>q[8]).length+' uncertain attempts · '+data.side+' hub · '+n+' estimated attempts';
 const runs=[];
 for(const a of events){
  let group=runs.at(-1);
  if(!group||a[0]-group.at(-1)[0]>2){group=[];runs.push(group)}
  group.push(a);
 }
 $('runsList').replaceChildren();
 for(const group of runs){
  const btn=document.createElement('button');btn.textContent=format(group[0][5])+' · '+group.filter(a=>a[7]).length+'/'+group.length;
  btn.onclick=()=>{replay.currentTime=Math.max(0,group[0][5]-.6);replay.playbackRate=.5;$('autoSpeed').value='.5';replay.play()};
  $('runsList').append(btn);
 }
 for(const id of ['backShot','nextShot','saveAuto'])$(id).disabled=!n;
 replay.onloadedmetadata=()=>{
  overlay.height=Math.round(1920*replay.videoHeight/replay.videoWidth);
  $('timeline').max=replay.duration;
  replay.currentTime=Math.max(0,(events[0]?.[0]??path[0][0]));
  $('autoSpeed').value='1';replay.playbackRate=1;
 };
 replay.onerror=()=>msg('Replay unavailable. Try running the match again.');
 replay.src=file?URL.createObjectURL(file):engine+'/api/video/'+activeJob;
 $('analysis').scrollIntoView({block:'start',behavior:'smooth'});
}
function drawAuto(){
 if(!report)return;
 const t=replay.currentTime,g=brush,{team,path,rim,events}=report;
 g.clearRect(0,0,1920,overlay.height);
 let k=path.findIndex(q=>q[0]>t);
 const a=path[k<0?path.length-1:k-1],b=path[k];
 let found=false;
 if(a && t-a[0]<.34){
  const [start,X,Y,w,h,recovered]=a;
  const f=b&&b[0]-start<.39?(t-start)/(b[0]-start):0;
  let x=X+(f?f*(b[1]-X):0),y=Y+(f?f*(b[2]-Y):0);
  found=true;g.strokeStyle=recovered?'#ffd864':'#40f8fe';g.lineWidth=4;
  if(recovered)g.setLineDash([9,6]);
  g.strokeRect(x-w/2-5,y-h/2-5,w+10,h+10);g.setLineDash([]);
  g.fillStyle='#061d32';g.fillRect(x-46,y+h/2+6,92,34);
  g.fillStyle=g.strokeStyle;g.font='bold 23px system-ui';g.textAlign='center';g.fillText(team,x,y+h/2+31);
 }
 let made=0,shots=0,finished=0;
 for(const [peak,x,y,v,G,launch,end,ok,weak] of events){
  if(t<launch)continue;
  shots++;if(t>=end){made+=ok;finished++}
  if(t>end+.23)continue;
  const d=Math.min(t,end)-peak;
  let color=t<end?(weak?'#ffdc76':'#45f6ff'):ok?'#49ff8b':'#ff8845';
  g.lineWidth=3.5;g.strokeStyle=color;g.beginPath();
  const pos=z=>[x+v*(z-.06*z*z),y+G*(1+.028*z)*z*z];
  for(let z=Math.max(launch-peak,d-.24);z<d;z+=.012)g.lineTo(...pos(z));
  g.stroke();g.beginPath();g.arc(...pos(d),12,0,Math.PI*2);g.stroke();
 }
 $('at').textContent=format(t);$('timeline').value=t;
 $('liveTotals').textContent=shots+' shots · '+made+' in · '+pct(made,finished)+(found?'':' · No robot lock');
}
replay.onseeked=replay.ontimeupdate=drawAuto;
function loop(){drawAuto();if(!replay.paused)requestAnimationFrame(loop)}
replay.onplay=()=>{$('toggleAuto').textContent='Pause';loop()};
replay.onpause=()=>{$('toggleAuto').textContent='Play';drawAuto()};
$('toggleAuto').onclick=$('autoStage').onclick=()=>replay.paused?replay.play():replay.pause();
$('timeline').oninput=e=>replay.currentTime=+e.target.value;
$('autoSpeed').onchange=e=>replay.playbackRate=+e.target.value;
for(let [id,dir] of [['backShot',-1],['nextShot',1]])$(id).onclick=()=>{
 replay.pause();
 const candidates=dir>0?report.events:[...report.events].reverse();
 const next=candidates.find(a=>(a[0]-replay.currentTime)*dir>.01);
 if(next)replay.currentTime=next[0];
};
$('saveAuto').onclick=()=>{
 const rows=['video_id,team,release_seconds,peak_seconds,rim_seconds,estimated_in,uncertain',...report.events.map(q=>[report.key,report.team,...[q[5],q[0],q[6],q[7],q[8]]].join(','))];
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([rows.join('\n')],{type:'text/csv'}));a.download='team-'+report.team+'-auto.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};

if(location.origin===engine && location.hash){
 const params=new URLSearchParams(location.hash.slice(1));
 if(/^[a-zA-Z0-9_-]{11}$/.test(params.get('match')||'')&&/^[1-9][0-9]{0,4}$/.test(params.get('team')||'')){
  $('url').value='https://youtu.be/'+params.get('match');$('team').value=params.get('team');
  history.replaceState(null,'','/');
  $('form').requestSubmit();
 }
}
