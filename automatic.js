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
 function fail(e){
  done();msg(e.message);connection(false);reviewed();
  if(!usingCloud)return;
  const local=document.createElement('a');
  local.href='http://127.0.0.1:8765/'+(file?'':'#match='+encodeURIComponent(key)+'&team='+teamNumber);
  local.textContent=file?' Open the local site and select your file again.':' Retry on this computer →';
  $('msg').append(' Reviewed replays still work. Start the local engine first.',local);
 }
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
let displayPath=[];
const alternatives=document.createElement('label');
const showOthers=document.createElement('input');
showOthers.type='checkbox';
alternatives.append(showOthers,' Show excluded flights · purple for another robot, gray for unresolved');
alternatives.style.cssText='display:flex;align-items:center;gap:8px;margin:12px 0;font-size:15px';
showOthers.style.width='auto';
$('evidence').after(alternatives);
alternatives.style.display='none';
showOthers.onchange=()=>drawAuto();
function pathWithHints(data){
 const hints=(data.positionHints||[]).map(([time,x,y,label])=>[time,x,y,120,105,1,0,label]);
 const visible=data.streamMode?data.path.filter(row=>!hints.some(h=>Math.abs(h[0]-row[0])<.22)):data.path;
 return [...visible,...hints].sort((a,b)=>a[0]-b[0]);
}
function showReport(data,file){
 report=data;
 // Use display-only hints. No interpolated position can manufacture an attempt.
 displayPath=pathWithHints(data);
 alternatives.style.display=data.otherFlights?'flex':'none';
 showOthers.checked=false;
 $('reviewContext')?.remove();
 document.querySelector('#analysis .tag').textContent=data.dumpReview?'Einstein · Match 7 · Reviewed volleys':'Automatic estimate';
 const {key,team,path,reads,events,coverage}=data,n=events.length,scored=events.filter(q=>q[7]).length;
 $('analysis').hidden=false;$('autoName').textContent='Team '+team;
 $('original').hidden=!!file; $('original').href='https://www.youtube.com/watch?v='+key;
 $('attempts').textContent=n||'—';$('makes').textContent=n?scored:'—';
 const unknown=events.filter(q=>q[7]==null).length;
 $('accuracy').parentNode.lastChild.textContent=unknown?'Classified shots only':'Est. accuracy';
 $('accuracy').textContent=pct(scored,n-unknown);$('coverage').textContent=coverage+'%';
 $('warning').textContent=!n?'No attributable flights detected. Results are inconclusive.':
 (coverage<70||reads<12?'Low confidence. ':'Partial estimate. ')+
 'Counts cover detected flights only. Missing stretches and overlapping shots may change the result.';
 if(data.tracker>=4){
  $('warning').textContent+=(data.reviewed?' This match uses manually reviewed position markers.':'')+' Coverage counts seconds with a nearby track, including inferred positions. It does not measure identity accuracy.';
 }
 if(data.limited)$('warning').textContent+=' High hub position. The top of some flights may be hidden.';
 $('evidence').textContent=reads+' corroborated track reads · '+(data.tracker>=3?events.filter(q=>q[10]).length+' attempts with inferred identity (dashed) · ':'Earlier tracker · ')+events.filter(q=>q[8]).length+' uncertain attempts · '+data.side+' hub · '+n+' estimated attempts';
 if(data.dumpReview){
  const paired=events.filter(q=>q[11]).length,down=events.filter(q=>q[13]==='descent').length;
  $('warning').textContent='Partial scouting estimate. Manually reviewed release windows isolate red 2910. Inferred runs use the close-up camera or flight direction when the wide view loses 2910. Dashed zones estimate position between sightings and do not increase measured coverage. The final score confirms 707 red fuel across all three robots.';
  $('evidence').textContent=paired+' flight estimates pair a rise with a descent. '+down+' use the descent alone. '+(n-paired-down)+' project the outcome from the rise alone. All paths are estimates. Select a run to review it at half speed.';
 }
 if(data.streamMode){
  const count=kind=>events.filter(q=>q[14]===kind).length;
  const other=data.otherFlights.filter(q=>q[14]==='other').length;
  $('evidence').textContent=count('bumper')+' attempts linked by bumper reads · '+count('track')+' by position · '+count('inset')+' by close-up · '+count('exclusion')+' by partner elimination. Excluded flights include '+other+' linked to other robots and '+(data.otherFlights.length-other)+' unresolved. Missing or duplicate detections can affect totals.';
 }
 if(unknown){
  $('warning').textContent=unknown+' unclear outcomes excluded from accuracy. Of '+(n-unknown)+' classified shots, '+scored+' likely went in and '+(n-unknown-scored)+' likely missed. '+events.filter(q=>q[15]==='projected').length+' outcomes rely on projected rim crossings. Numbers are estimates.';
  $('evidence').textContent='Solid circles follow detected centers. Dotted circles show a projected position. Blue means the outcome is unclear. '+$('evidence').textContent;
 }
 if(data.context){
  const c=data.context;
  const panel=document.createElement('div');
  panel.id='reviewContext';
  panel.style.cssText='padding:14px 18px;background:#e4edf7;color:#112943;border-radius:12px;margin:12px 0';
  const line=(s)=>{const p=document.createElement('p');p.style.margin='6px 0';p.textContent=s;panel.append(p);return p};
  const roles=c.roles;
  if(!data.streamMode){
   const indirect=(roles.vision||0)+(roles.corridor||0)+(roles.exclusion||0)+(roles.volley||0);
   $('evidence').textContent=reads+' corroborated reads · '+(n-indirect)+' linked by appearance or position · '+indirect+' inferred from context. Rim crossings are projected. Dashed paths indicate uncertain identity.';
   if(n)$('warning').textContent='Experimental estimate. '+unknown+' unclear outcomes excluded from accuracy. Robot coverage includes inferred positions. Overlapping streams can be missed or assigned to another robot.';
   line('Inferred attempts · '+(roles.corridor||0)+' between sightings · '+(roles.exclusion||0)+' by partner elimination · '+(roles.volley||0)+' from nearby flights · '+(roles.vision||0)+' vision-supported');
  }
  line('Appearance models with tracks · '+(Object.keys(c.tracked).join(', ')||'none'));
  line('Hub check · '+c.candidateCount+' candidate flights · '+c.candidateIn+' likely in · '+c.ambiguous+' unclear outcomes · '+c.unresolved+' unresolved shooters');
  if(c.official!=null){
   const p=line(c.alliance.toUpperCase()+' · '+c.candidateIn+' projected makes vs '+c.official+' official fuel points ('+(c.difference>0?'+':'')+c.difference+'). ');
   const a=document.createElement('a');a.textContent='View TBA breakdown ↗';a.href='https://www.thebluealliance.com/match/'+encodeURIComponent(c.match);a.target='_blank';a.rel='noopener';a.style.color='#094c63';p.append(a);
   line('The camera estimate includes all candidate flights, even during inactive periods. This check flags gaps without changing team counts.');
  }else line('No verified official score for this video.');
  if(data.vision){
   const v=data.vision;
   if(v.status)line(v.status);
   else {
    line(v.model+' · '+v.clips.length+' clips checked locally · '+v.added+' proposed attempts').style.fontWeight='bold';
    line('Six frames per clip. The model checks the launch area. Suggestions can include partners and stay out of the main totals and CSV.');
    if(v.added){
     const preview=document.createElement('label');
     const toggle=document.createElement('input');toggle.type='checkbox';toggle.id='previewVision';toggle.style.width='auto';
     const extra=v.suggestions.filter(e=>e[7]===1).length;
     const missing=v.suggestions.filter(e=>e[7]==null).length;
     preview.append(toggle,' Highlight suggestions in pink · preview '+(n+v.added)+' attempts / '+(scored+extra)+' likely in / '+(unknown+missing)+' unclear');
     preview.style.cssText='display:block;margin:10px 0';
     toggle.onchange=drawAuto;panel.append(preview);
    }
    const labels={TOWER:'Hub',ROBOT:'Robot',EMPTY:'Open floor',UNCLEAR:'Unclear'};
    for(const clip of v.clips){
     const btn=document.createElement('button');
     btn.textContent=format(clip.start)+' · '+labels[clip.label]+(clip.added?' +'+clip.added:clip.conflict?' · Check':'');
     btn.style.margin='4px';
     btn.onclick=()=>{if($('previewVision'))$('previewVision').checked=true;showOthers.checked=true;replay.currentTime=Math.max(0,clip.start-.65);replay.playbackRate=.5;$('autoSpeed').value='.5';replay.play();$('autoStage').scrollIntoView({block:'center'})};
     panel.append(btn);
    }
   }
  }
  if(c.reviewWindows.length){
   line('Review unresolved shooters at half speed');
   for(const [start,end,count] of c.reviewWindows){
    const btn=document.createElement('button');btn.textContent=format(start)+' · '+count+' flights';btn.style.margin='4px';
    btn.onclick=()=>{showOthers.checked=true;replay.currentTime=Math.max(0,start-.6);replay.playbackRate=.5;$('autoSpeed').value='.5';replay.play();$('autoStage').scrollIntoView({block:'center'})};
    panel.append(btn);
   }
  }
  alternatives.after(panel);
 }
 const runs=[];
 for(const a of events){
  let group=runs.at(-1);
  if(!group||a[0]-group.at(-1)[0]>2){group=[];runs.push(group)}
  group.push(a);
 }
 $('runsList').replaceChildren();
 for(const group of runs){
  const unclear=group.filter(q=>q[7]==null).length;
  const btn=document.createElement('button');btn.textContent=format(group[0][5])+' · '+group.filter(a=>a[7]).length+'/'+(group.length-unclear)+(unclear?' + '+unclear+' unclear':'')+(group[0][12]?' · Inferred':'');
  btn.onclick=()=>{replay.currentTime=Math.max(0,group[0][5]-.6);replay.playbackRate=.5;$('autoSpeed').value='.5';replay.play()};
  $('runsList').append(btn);
 }
 for(const id of ['backShot','nextShot','saveAuto'])$(id).disabled=!n;
 replay.onloadedmetadata=()=>{
  overlay.height=Math.round(1920*replay.videoHeight/replay.videoWidth);
  $('timeline').max=replay.duration;
  replay.currentTime=0;
  $('autoSpeed').value='1';replay.playbackRate=1;
 };
 loadReplay(data,file,activeJob);
 if(!file){
  try{
   const recent=JSON.parse(localStorage.getItem('reports-v1')||'[]').filter(r=>r.team!==team||r.key!==key);
   localStorage.setItem('reports-v1',JSON.stringify([data,...recent].slice(0,6)));
   listReports();
  }catch{}
 }
 $('analysis').scrollIntoView({block:'start',behavior:'smooth'});
}
function observedCenter(trace,time){
 if(!Array.isArray(trace)||!trace.length)return null;
 const frame=Math.round(time*60);
 const point=trace.find(p=>p[0]===frame);
 return point?[point[1],point[2]]:null;
}
for(const dir of [-1,1]){
 const btn=document.createElement('button');
 btn.textContent=dir<0?'‹ Frame':'Frame ›';
 btn.onclick=()=>{replay.pause();replay.currentTime=Math.max(0,Math.min(replay.duration,(Math.round(replay.currentTime*60)+dir)/60))};
 $('saveAuto').before(btn);
}
function drawAuto(){
 if(!report)return;
 const t=replay.currentTime,g=brush,path=displayPath,{team,rim,events}=report;
 g.clearRect(0,0,1920,overlay.height);
 let k=path.findIndex(q=>q[0]>t);
 const a=path[k<0?path.length-1:k-1],b=path[k];
 let found=false;
 const hidden=events.find(q=>q[12] && t>=q[5] && t<=q[6]);
 const gap=a&&b?b[0]-a[0]:0;
 const estimate=a&&b&&(gap>.39||a[7]||b[7]||hidden) && (!report.context||gap<3.5);
 let status='';
 if(estimate){
  const u=(t-a[0])/gap;
  const x=a[1]+u*(b[1]-a[1]),y=a[2]+u*(b[2]-a[2]);
  const zone=hidden?.[12]||(u<.5?a[7]:b[7])||'between sightings';
  const spread=Math.min(300,Math.max(55,Math.min(t-a[0],b[0]-t)*150));
  g.save();g.strokeStyle='#ffdc76';g.fillStyle='rgba(255,215,95,.12)';
  g.lineWidth=4;g.setLineDash([12,9]);g.beginPath();
  g.ellipse(x,y,spread,spread*.56,0,0,2*Math.PI);g.fill();g.stroke();
  g.setLineDash([]);g.fillStyle='#061d32';const labelX=Math.min(1790,Math.max(130,x));
  g.fillRect(labelX-122,y-78,244,36);g.fillStyle='#ffdc76';g.font='bold 23px system-ui';g.textAlign='center';
  g.fillText(team+' · Estimated',labelX,y-52);g.restore();
  status=' · Estimated · '+zone;
 }else if(a && t-a[0]<.34){
  const [start,X,Y,w,h,recovered]=a;
  const f=b&&b[0]-start<.39?(t-start)/(b[0]-start):0;
  let x=X+(f?f*(b[1]-X):0),y=Y+(f?f*(b[2]-Y):0);
  found=true;g.strokeStyle=recovered?'#ffd864':'#40f8fe';g.lineWidth=4;
  if(recovered)g.setLineDash([9,6]);
  g.strokeRect(x-w/2-5,y-h/2-5,w+10,h+10);g.setLineDash([]);
  g.fillStyle='#061d32';g.fillRect(x-46,y+h/2+6,92,34);
  g.fillStyle=g.strokeStyle;g.font='bold 23px system-ui';g.textAlign='center';g.fillText(team,x,y+h/2+31);
 }
 if(!found&&!estimate&&hidden)status=' · Inferred shot · '+hidden[12];
 const angle=report.secondary?.findLast(q=>q[0]<=t);
 if(angle && t-angle[0]<.19){
  const [,x,y,w,h]=angle;
  g.save();g.strokeStyle='#7efcd7';g.lineWidth=4;
  g.strokeRect(x-w/2,y-h/2,w,h);
  g.fillStyle='#061d32';g.fillRect(x-91,y-h/2-34,182,32);
  g.font='bold 21px system-ui';g.textAlign='center';g.fillStyle='#7efcd7';
  g.fillText(team+' · View 2',x,y-h/2-10);g.restore();
 }
 if(showOthers.checked && report.otherFlights){
  g.save();g.lineWidth=4;
  for(const [peak,x,y,v,G,launch,end,,,,,,,leg,origin,,trace] of report.otherFlights){
   if(t<launch||t>end||(leg==='descent'&&t<peak))continue;
   const d=t-peak;
   g.strokeStyle=origin==='other'?'#dca2ff':'#bcc5d4';
   g.beginPath();g.arc(...(observedCenter(trace,t)||[x+v*(d-.06*d*d),y+G*(1+.028*d)*d*d]),14,0,Math.PI*2);g.stroke();
  }
  g.restore();
 }
 if($('previewVision')?.checked && report.vision?.suggestions){
  g.save();g.strokeStyle='#ff5aaf';g.lineWidth=5;
  for(const [peak,x,y,v,G,launch,end] of report.vision.suggestions){
   if(t<launch||t>end)continue;
   const dt=t-peak;
   g.beginPath();g.arc(x+v*(dt-.06*dt*dt),y+G*dt*dt*(1+.028*dt),17,0,Math.PI*2);g.stroke();
  }
  g.restore();
 }
 let made=0,shots=0,finished=0,unclear=0;
 for(const [peak,x,y,v,G,launch,end,ok,weak,quality,inferred,paired,reason,evidence,,,trace] of events){
  if(t<launch)continue;
  shots++;if(t>=end){if(ok==null)unclear++;else{made+=ok;finished++}}
  if(t>end+.23 || (evidence==='descent' && t<peak))continue;
  const d=Math.min(t,end)-peak;
  let color=t<end?(weak?'#ffdc76':'#45f6ff'):ok==null?'#65baff':ok?'#49ff8b':'#ff8845';
  g.lineWidth=3.5;g.strokeStyle=color;g.beginPath();
  const pos=z=>observedCenter(trace,peak+z)||[x+v*(z-.06*z*z),y+G*(1+.028*z)*z*z];
  for(let z=Math.max(launch-peak,d-.24);z<d;z+=.012)g.lineTo(...pos(z));
  if(inferred)g.setLineDash([8,5]);
  g.stroke();
  g.setLineDash(trace&&!observedCenter(trace,peak+d)?[3,5]:[]);
  g.beginPath();g.arc(...pos(d),12,0,Math.PI*2);g.stroke();g.setLineDash([]);
 }
 $('at').textContent=format(t);$('timeline').value=t;
 $('liveTotals').textContent=shots+' shots · '+made+' in · '+pct(made,finished)+(unclear?' · '+unclear+' unclear':'')+(status||(found?'':' · Outside tracked interval'));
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
 const rows=['video_id,team,release_seconds,peak_seconds,rim_seconds,estimated_in,uncertain,inferred_identity,paired_descent,occlusion,flight_evidence,attribution,rim_evidence',...report.events.map(q=>[report.key,report.team,...[q[5],q[0],q[6],q[7],q[8],q[10]??"",q[11]??"",q[12]??"",q[13]??"",q[14]??"",q[15]??""]].join(','))];
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([rows.join('\n')],{type:'text/csv'}));a.download='team-'+report.team+'-auto.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};

if(location.origin===engine && location.hash){
 const params=new URLSearchParams(location.hash.slice(1));
 if(/^[a-zA-Z0-9_-]{11}$/.test(params.get('match')||'')&&/^[1-9][0-9]{0,4}$/.test(params.get('team')||'')){
  $('url').value='https://youtu.be/'+params.get('match');$('team').value=params.get('team');
  history.replaceState(null,'','/');
  setTimeout(()=>$('form').requestSubmit(),0);
 }
}

let loadNumber=0,localVideo='';
const playback=document.createElement('p');
playback.setAttribute('role','status');
$('autoStage').before(playback);
async function loadReplay(data,file,job){
 const serial=++loadNumber;
 const current=()=>serial===loadNumber&&report===data;
 replay.onerror=null;replay.pause();replay.removeAttribute('src');replay.load();
 if(localVideo)URL.revokeObjectURL(localVideo);
 const label=t=>{if(current())playback.textContent=t};
 function retry(reason){
  if(!current())return;
  label(reason+' Your counts are still available. ');
  if(file){label('Unable to decode the chosen video. Use an H.264 MP4.');return}
  const btn=document.createElement('button');btn.textContent='Restore replay';
  btn.onclick=()=>loadReplay(data,null,'');
  const pick=document.createElement('input');
  pick.type='file';pick.accept='video/mp4';pick.hidden=true;
  const attach=document.createElement('button');attach.textContent='Attach matching MP4';
  attach.onclick=()=>pick.click();
  pick.onchange=()=>{if(pick.files[0])loadReplay(data,pick.files[0],'')};
  playback.append(btn,' ',attach,pick);
 }
 try{
  label('Loading replay…');
  let blob=file,store;
  const cacheKey=new URL('./saved-media/'+data.key,location.href).href;
  if(!file){
   try{
    store=await caches.open('frc-replay-v1');
    const saved=await store.match(cacheKey);
    if(saved)blob=await saved.blob();
   }catch{}
   if(!blob){
    let res;
    if(job)res=await fetch(engine+'/api/video/'+job);
    if(!res?.ok){
     label('Restoring video without repeating analysis…');
     const start=await fetch(engine+'/api/restore',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key:data.key,team:data.team})});
     const status=await start.json();
     if(!status.job)return retry(status.error||'Video recovery failed.');
     while(current()){
      const state=await (await fetch(engine+'/api/status/'+status.job)).json();
      if(state.error)return retry(state.error);
      if(state.result)break;
      await new Promise(resolve=>setTimeout(resolve,1500));
     }
     if(!current())return;
     res=await fetch(engine+'/api/video/'+status.job);
    }
    if(!res.ok)throw Error();
    label('Saving video for uninterrupted playback…');
    blob=await res.blob();
    if(!blob.size||!blob.type.startsWith('video/'))throw Error();
    if(store&&current()){
     store.put(cacheKey,new Response(blob,{headers:{'Content-Type':'video/mp4'}})).then(async()=>{
      for(const entry of (await store.keys()).slice(0,-2))await store.delete(entry);
     }).catch(()=>{});
    }
   }
  }
  if(!current())return;
  localVideo=URL.createObjectURL(blob);
  replay.onerror=()=>{if(store)store.delete(cacheKey).catch(()=>{});retry('This video could not be decoded.')};
  replay.src=localVideo;label('');
 }catch{retry('The video transfer was interrupted.')}
}
function listReports(){
 const box=$('recentReports');box.replaceChildren();
 let saved=[];
 try{saved=JSON.parse(localStorage.getItem('reports-v1')||'[]')}catch{}
 if(!saved.length)return;
 const title=document.createElement('strong');title.textContent='Recent reports on this browser';box.append(title);
 for(const r of saved){
  const btn=document.createElement('button');btn.textContent='Team '+r.team+' · '+r.key+(r.tracker>=4?'':' · Earlier tracker');
  btn.onclick=()=>{msg('');$('url').value='https://youtu.be/'+r.key;$('team').value=r.team;activeJob='';showReport(r,null)};
  box.append(btn)
 }
 const clear=document.createElement('button');clear.textContent='Clear saved reports and videos';
 clear.onclick=()=>{localStorage.removeItem('reports-v1');if(window.caches)caches.delete('frc-replay-v1');listReports()};
 box.append(clear);
}
listReports();

async function einsteinReview(){
 const hash=location.hash;
 if(!['#einstein-2910','#auto-2910'].includes(hash))return;
 try{
  const response=await fetch(hash==='#auto-2910'?'./auto/auto2910.json':'./auto/einstein2910.json');
  if(!response.ok)throw Error();
  const data=await response.json();
  if(report||location.hash!==hash)return;
  $('url').value='https://youtu.be/'+data.key;
  $('team').value=data.team;
  showReport(data,null);
 }catch{msg('Could not load the Einstein report. Refresh to retry.')}
}
if(usingCloud)einsteinReview();
