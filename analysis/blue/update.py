p='site.html'
s=open(p).read().replace('</style>','''
.stage{overflow:hidden}.stage video,#paint{transform-origin:top left}#tv{position:absolute;display:none;left:auto;bottom:auto;top:3%;right:1.55%;width:17.5%;height:auto}.closeup #tv{display:block}.big{position:fixed;inset:0;z-index:5;overflow:auto;display:flex;justify-content:center;flex-direction:column}#zoom[aria-pressed=true]{background:#267777;color:white}
@media(max-width:560px){.transport #zoom{order:6}.transport #start{order:5}.transport #expand{order:7}.transport #prev{margin-left:auto}.transport #next{margin-right:auto}.transport #play{min-width:69px}.transport button,.transport select{padding:6px}.transport{gap:4px}time{margin-left:3px}}
</style>''').replace('</canvas></div>','</canvas><canvas id="tv" width="238" height="66"></canvas></div>').replace('<button id="expand">','<button id="zoom" aria-pressed="false">Zoom in</button><button id="expand">').replace('Press Start for auto.', 'Press Start for auto or Zoom in for a closer look.').replace("let oldP=-1,oldR=-1;", """let oldP=-1,oldR=-1,zoomed=false;
$('zoom').onclick=()=>{
 zoomed=!zoomed;$('zoom').setAttribute('aria-pressed',String(zoomed));$('zoom').textContent=zoomed?'Zoom out':'Zoom in';$('stage').classList.toggle('closeup',zoomed);render()
};
function zoomView(t){
 let style='none';
 if(zoomed){
 const i=path.findIndex(k=>k[0]>t),a=path[i-1],b=path[i],x=a[1]+(b[1]-a[1])*(t-a[0])/(b[0]-a[0]);
 const left=Math.max(0,Math.min(439, (x<1100?x+100:1200+(x-1100)*.55)-544-1360/3));
 style='translate('+(-left*150/1360)+'%,-39.8%) scale(1.5)';
 if(v.readyState>=2)$('tv').getContext('2d').drawImage(v,1098,20,238,66,0,0,238,66)
 }
 for(let el of [v,$('paint')])el.style.transform=style;
}""").replace("let hidden=robot(t);","zoomView(t);let hidden=robot(t);").replace("clip of", "clip of")
s=s.replace("let t=v.currentTime||76,","let t=Math.max(12,Math.min(183,v.currentTime||76)),").replace("if(v.currentTime>=183){v.pause();v.currentTime=183}","if(v.currentTime>=183){v.pause();if(v.currentTime>183)v.currentTime=183}")
s=s.replace("else $('player').classList.toggle('big')","else {$('player').classList.toggle('big');$('expand').textContent=$('player').classList.contains('big')?'Exit full screen':'Full screen'}")
s=s.replace('0.25×','0.25×').replace('The silent video', 'Use the left and right arrow keys outside the controls to step one video frame at a time. The silent video')
open(p,'w').write(s)
