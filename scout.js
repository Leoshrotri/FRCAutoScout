'use strict';
const $=id=>document.getElementById(id);
const matches=[[12,'fsCkn4IcjmE',259,234],[25,'kd17Vc5VWeI',258,239],[47,'OMIWogOCcVQ',220,196]];
for(const [q,id,n,m] of matches){
 $('cards').insertAdjacentHTML('beforeend','<a class="card" href="Mirage-Q'+q+'.html"><img alt="" src="q'+q+'.jpg"><div class="info"><div class="row"><strong>Qualification '+q+'</strong><b>Play ↗</b></div><div class="row"><span>'+m+' / '+n+' scored</span><strong>'+(100*m/n).toFixed(1)+'%</strong></div></div></a>');
}
const v=$('v'),box=$('box'),ctx=box.getContext('2d'),buf=document.createElement('canvas'),bc=buf.getContext('2d',{willReadFrequently:true});
let local=false,live=false,team='',target=null,events=[],stream=null,fileURL=null,start=0,last=-1,frames=[],cors=true;
const msg=s=>$('msg').textContent=s,state=s=>$('state').textContent=s;
const time=()=>live?(performance.now()-start)/1000:v.currentTime;
const format=t=>Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0')+'.'+Math.floor(t*10)%10;
$('switch').onclick=()=>{
 local=!local;
 for(const id of ['url','file']){
  const show=(id==='file')===local;
  $(id).hidden=!show;$(id).style.display=show?'block':'none';$(id).disabled=!show;$(id).required=show;
 }
 $('switch').textContent=local?'Use a video link':'Use a video file';
 $('sourceLabel').textContent=local?'MP4 · Automatic mode uploads to the engine':'Match video';$('setup').hidden=true;msg('');
};
$('url').oninput=$('team').oninput=()=>{$('setup').hidden=true;msg('')};
function clearTarget(){
 target=null;ctx.clearRect(0,0,box.width,box.height);
 state('Click the center of team '+team+' to start following it.');
}
function end(){
 if(stream)stream.getTracks().forEach(t=>t.stop());
 stream=null;v.pause();v.srcObject=null;v.removeAttribute('src');v.load();
 if(fileURL)URL.revokeObjectURL(fileURL);
 fileURL=null;team='';events=[];frames=[];live=false;$('work').hidden=true;clearTarget();
}
function allow(){return !events.length||confirm('Leave this session and discard its shot log? Export first to keep it.')}
$('stop').onclick=()=>{if(allow())end()};
function begin(capture){
 end();team=$('team').value.toUpperCase();live=!!capture;stream=capture;start=performance.now();last=-1;cors=true;
 $('name').textContent='Team '+team;$('work').hidden=false;$('setup').hidden=true;
 for(const id of ['play','seek','speed'])$(id).hidden=live;
 $('speed').value='1';v.playbackRate=1;clearTarget();stats();msg('');
 if(live){
  v.srcObject=capture;
  capture.getVideoTracks()[0].onended=()=>{state('Sharing stopped. Export your log or end the session.');$('in').disabled=$('out').disabled=true;};
  v.play().catch(()=>msg('Capture could not start. Try a video file.'));
 }
 $('in').disabled=$('out').disabled=false;
}
$('form').onsubmit=e=>{
 e.preventDefault();msg('');$('setup').hidden=true;
 if(!allow())return;
 if(!local&&$('method').value==='manual')$('analysis').hidden=true;
 if(local&&$('method').value==='auto'){end();automatic('uploaded000',$('team').value,$('file').files[0]);return}
 if(local){$('analysis').hidden=true;begin(null);v.removeAttribute('crossorigin');v.src=fileURL=URL.createObjectURL($('file').files[0]);return}
 const u=new URL($('url').value);
 if(!['https:','http:'].includes(u.protocol))return msg('Use a YouTube or direct HTTPS video link.');
 const host=u.hostname.replace(/^(www\.|m\.|music\.)/,'');
 if(['youtube.com','youtu.be','youtube-nocookie.com'].includes(host)){
  let id=host==='youtu.be'?u.pathname.split('/')[1]:u.searchParams.get('v')||u.pathname.match(/^\/(?:shorts|embed|live)\/([\w-]+)/)?.[1];
  if(!/^[\w-]{11}$/.test(id||''))return msg('Paste a single YouTube video link.');

  if($('method').value==='auto'){end();automatic(id,$('team').value);return}
  $('open').href='https://www.youtube.com/watch?v='+id;$('setup').hidden=false;
  if(!navigator.mediaDevices?.getDisplayMedia)msg('Tab sharing is unavailable here. Use desktop Chrome on the hosted site or choose a file.');
  return;
 }
 if($('method').value==='auto')return msg('Automatic analysis requires a YouTube link. Choose manual review for direct files.');begin(null);v.crossOrigin='anonymous';v.src=u.href;
};
$('capture').onclick=async()=>{
 if(!navigator.mediaDevices?.getDisplayMedia)return msg('Tab sharing is unavailable in this browser.');
 try{
 const s=await navigator.mediaDevices.getDisplayMedia({video:{displaySurface:'browser'},audio:false,selfBrowserSurface:'exclude'});
 const kind=s.getVideoTracks()[0].getSettings().displaySurface;
 if(kind&&kind!=='browser'){s.getTracks().forEach(t=>t.stop());return msg('Choose a single video tab to start tracking.')}
 begin(s);
 }catch{msg('No tab shared. Choose the YouTube tab or use a local file.')}
};
v.onerror=()=>{if(team){msg('Video unavailable. Direct links must allow cross-origin playback. Try a local video file.');end()}};
v.onloadedmetadata=()=>{
 box.width=buf.width=640;box.height=buf.height=Math.round(640*v.videoHeight/v.videoWidth)||360;
 if(!live)$('seek').max=v.duration;
 $('work').scrollIntoView({block:'center',behavior:'smooth'});
};
v.onplay=()=>$('play').textContent='Pause';v.onpause=()=>$('play').textContent='Play';
$('play').onclick=()=>v.paused?v.play():v.pause();
$('seek').oninput=()=>{v.currentTime=+$('seek').value;clearTarget()};
$('speed').onchange=()=>v.playbackRate=+$('speed').value;
function pixels(){
 bc.drawImage(v,0,0,buf.width,buf.height);
 return bc.getImageData(0,0,buf.width,buf.height).data;
}
// Match a sampled RGB patch against nearby positions. Keep the original as an anchor.
const offsets=[];
for(let y=-10;y<=10;y+=2)for(let x=-15;x<=15;x+=3)offsets.push(4*(640*y+x));
function fit(x,y){return [Math.max(16,Math.min(623,x)),Math.max(11,Math.min(buf.height-12,y))]}
function sample(d,x,y){
 let a=[];
 for(let off of offsets){let k=4*(640*y+x)+off;a.push(d[k],d[k+1],d[k+2])}return a;
}
box.onclick=e=>{
 if(v.readyState<2)return;
 const r=box.getBoundingClientRect(),[x,y]=fit(Math.round(e.offsetX*640/r.width),Math.round(e.offsetY*box.height/r.height));
 let a=sample(pixels(),x,y);target={x,y,a,ref:a.slice(),dx:0,dy:0};
 state('Following '+team+' · Click the robot again to correct drift.');draw();
};
function follow(){
 const d=pixels(),o=target;let best=Infinity,bx=o.x,by=o.y;
 function test(x,y){
  if(x<16||x>623||y<11||y>buf.height-12)return;
  let cost=32*(Math.abs(x-o.x-o.dx)+Math.abs(y-o.y-o.dy)),j=0;
  for(let off of offsets){
   let k=4*(640*y+x)+off;
   for(let c=0;c<3;c++,j++)cost+=Math.abs(d[k+c]-o.a[j])+.22*Math.abs(d[k+c]-o.ref[j]);
   if(cost>=best)return;
  }
  best=cost;bx=x;by=y;
 }
 for(let y=-14;y<=14;y+=2)for(let x=-20;x<=20;x+=2)test(o.x+x,o.y+y);
 let X=bx,Y=by;for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)test(X+i,Y+j);
 if(best/o.a.length>49){clearTarget();state('Lost visual match. Click the robot again.');return}
 let a=sample(d,bx,by);o.a=o.a.map((q,i)=>.85*q+.15*a[i]);o.dx=bx-o.x;o.dy=by-o.y;o.x=bx;o.y=by;draw();
}
function draw(){
 let {x,y}=target;ctx.clearRect(0,0,640,box.height);
 ctx.lineWidth=2;ctx.strokeStyle='#52ffff';ctx.strokeRect(x-23,y-17,46,34);
 let top=y>35?y-34:y+17,left=Math.min(582,Math.max(0,x-29));
 ctx.fillStyle='#061d32';ctx.fillRect(left,top,58,16);ctx.textAlign='center';ctx.font='bold 12px system-ui';ctx.fillStyle='#65ffff';ctx.fillText(team,left+29,top+12);
}
function tick(){
 if(team&&v.readyState>=2){
 let t=time();$('clock').textContent=format(t);if(!live)$('seek').value=t;
 if(v.currentTime!==last){last=v.currentTime;if(target)follow()}
 }
 requestAnimationFrame(tick);
}tick();
function stats(){
 const n=events.length,m=events.filter(q=>q.ok).length;
 $('score').textContent=n+' shots · '+m+' in · '+(n?(100*m/n).toFixed(1)+'%':'—');
 $('log').textContent=events.map(q=>format(q.t)+(q.ok?' scored':' missed')).join(' · ')||'No shots yet.';
 $('undo').disabled=$('export').disabled=!n;
}
function mark(ok){if(team&&v.readyState>=2)events.push({t:time(),ok,x:target?.x??'',y:target?.y??''});stats()}
$('in').onclick=()=>mark(true);$('out').onclick=()=>mark(false);$('undo').onclick=()=>{events.pop();stats()};
document.onkeydown=e=>{
 if(!team||e.repeat||e.ctrlKey||e.metaKey||e.altKey||e.target.matches('input,select'))return;
 if('sm'.includes(e.key.toLowerCase()))$(e.key.toLowerCase()==='s'?'in':'out').click();
};
$('export').onclick=()=>{
 const rows=['team,seconds,outcome,x_px,y_px,width,height',...events.map(q=>[team,q.t.toFixed(3),q.ok?'in':'out',q.x,q.y,640,box.height].join(','))];
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([rows.join('\n')],{type:'text/csv'}));a.download='team-'+team+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000);
};
