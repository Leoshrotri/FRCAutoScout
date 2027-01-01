import os,sys,subprocess as sp, json, re
from pathlib import Path
import numpy as np
from prepare import CACHE,setup
from identity import identify,attribute,recover,separate_views,burst_context
from detect import scan
from fuel import extract

def with_audio(key,p):
 # Preserve video timestamps so robot boxes and shot peaks remain synchronized.
 probe=sp.check_output(['ffprobe','-v','error','-select_streams','a:0','-show_entries','stream=codec_name','-of','csv=p=0',str(p)])
 if probe.strip():return p
 sound=CACHE/(key+'.sound.m4a')
 tmp=CACHE/(key+'.mux.mp4')
 try:
  sp.run([sys.executable,'-m','yt_dlp','--ignore-config','--no-playlist','--quiet','--js-runtimes','node','--retries','1','--socket-timeout','15','--max-filesize','32M','-f','ba[ext=m4a]/ba','-o',str(sound),'https://www.youtube.com/watch?v='+key],check=True,timeout=110)
  sp.run(['ffmpeg','-loglevel','error','-y','-i',str(p),'-i',str(sound),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','128k','-movflags','+faststart',str(tmp)],check=True,timeout=90)
  tmp.replace(p)
 except (sp.SubprocessError,OSError):
  print('Original audio unavailable. Keeping video.',flush=True)
 finally:
  sound.unlink(missing_ok=True);tmp.unlink(missing_ok=True)
 return p

def source(key):
 if not re.fullmatch('[a-zA-Z0-9_-]{11}',key):raise ValueError('Enter an individual match video.')
 p=CACHE/(key+'.mp4')
 if p.exists():return with_audio(key,p)
 temp=CACHE/(key+'.source.%(ext)s')
 cmd=[sys.executable,'-m','yt_dlp','--ignore-config','--no-playlist','--no-progress','--quiet','--js-runtimes','node','--match-filter','duration <= 600 & !is_live','--max-filesize','450M','--socket-timeout','20','--retries','2','-f','bv[vcodec^=avc][height<=1080]/b[height<=1080]/bv[height<=1080]','-o',str(temp),'--print','after_move:filepath','https://www.youtube.com/watch?v='+key]
 q=sp.run(cmd,capture_output=True,text=True,timeout=360)
 if q.returncode or not q.stdout.strip():
  print('Video retrieval failed:',q.stderr[-550:],flush=True)
  raise ValueError('The engine could not read this YouTube video. Try Use a video file with a permitted MP4 copy, or check the ten-minute limit.')
 src=Path(q.stdout.strip().splitlines()[-1])
 tmp=CACHE/(key+'.tmp.mp4')
 codec=sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=codec_name','-of','csv=p=0',str(src)]).strip()
 sp.run(['ffmpeg','-loglevel','error','-y','-i',str(src),'-map','0:v:0','-map','0:a:0?','-c:a','aac','-c:v','copy' if codec==b'h264' else 'libx264','-movflags','+faststart',str(tmp)],check=True)
 tmp.replace(p);src.unlink()
 return with_audio(key,p)

def run(key,team,progress=print,review=None):
 setup()
 progress('Reading public match video',2)
 video=CACHE/(key+'.mp4') if re.fullmatch('file[0-9a-f]{7}',key) and (CACHE/(key+'.mp4')).exists() else source(key)
 data=CACHE/(key+'.npz')
 if not data.exists():
  raw=scan(video,CACHE,progress)
  temp=CACHE/(key+'.tmp.npz')
  np.savez_compressed(temp,**raw);temp.replace(data)
 with np.load(data) as f:d=dict(f)
 progress('Checking team identity and alliance partners',61)
 separate_views(d)
 from matchinfo import lookup
 from memory import register,build,combine
 from context import decide,audit
 info=lookup(key,CACHE)
 register(d,team,info)
 base,rim,teams,n,c=identify(d,team)
 side='left' if rim[0]<960 else 'right'
 fuel=CACHE/(key+'-v4-'+side+'.npy')
 if not fuel.exists():
  arcs=extract(video,rim,float(d['duration']),progress)
  temp=CACHE/(key+'-tmp.npy')
  np.save(temp,arcs);temp.replace(fuel)
 progress('Aligning synchronized cameras',95)
 d['flights']=np.load(fuel)
 from multiview import motion,calibrate,extend,labels
 progress('Following robot features across camera frames',96)
 flow=motion(video,d,CACHE/(key+'-flow2.npz'))
 models=calibrate(d)
 d['known']=set(teams)
 for v in [d]+([d['aux']] if 'aux' in d else []):
  from collections import Counter
  d['known'].update(x for x,k in Counter(labels(v)).items() if k>=15 and len(x)>=3)
 base,secondary=extend(d,team,base,flow,models,(review or {}).get(team),(review or {}).get(team+'aux'))
 if not review:
  progress('Learning robot appearances across the match',97)
  build(d,flow,team,c,teams)
  base=combine(d,base,team,rim)
 visual=set(base[:,0])
 path=recover(d,base,teams,c,rim)
 d['partners']=[]
 for name in teams[1:]:
  view=d.copy()
  try:track,hub,names,_,color=identify(view,str(name))
  except ValueError:continue
  if abs(hub[0]-rim[0])<rim[2]:
   track,_=extend(view,str(name),track,flow,models,(review or {}).get(str(name)),(review or {}).get(str(name)+'aux'))
   d['partners'].append((recover(view,track,names,color,hub),view['confirmed']))
 progress('Comparing shot origins across alliance tracks',99)
 events=attribute(d,path,rim,d['flights'],c)
 events=burst_context(d,path,rim,d["flights"],c,events)
 if not review:
  events,excluded=decide(d,team,path,rim,c,events)
 rawtimes=d['confirmed']
 times=d['hubs'][:,0]; windows=np.unique(np.round(times))
 seen=sum(np.min(abs(path[:,0]-t))<.5 for t in windows)
 coverage=round(100*seen/max(1,len(windows)))
 if len(path)<15 or coverage<10:raise ValueError('Too little reliable tracking to report a shot count for this robot.')
 report=dict(tracker=4,secondary=secondary,reviewed=bool(review),visualCoverage=round(100*sum(np.min(abs(base[:,0]-t))<.5 for t in windows)/max(1,len(windows))),limited=bool(rim[1]<rim[2]*1.8),key=key,team=team,reads=n,coverage=coverage,rim=np.round(rim,2).tolist(),side=side,
  path=[[round(float(v),3) for v in a]+[int(a[0] not in rawtimes),int(a[0] in visual)] for a in path],
  events=events if not review else [[round(float(v),4) for v in a] for a in events])
 if not review:
  report.update(tracker=5,otherFlights=excluded)
 # High, large hubs in 60fps split broadcasts support separate flight legs.
 if not review and rim[2]>=150 and rim[1]<rim[2]*1.8:
  import cv2
  cap=cv2.VideoCapture(str(video));fps=cap.get(5);aspect=cap.get(3)/cap.get(4);cap.release()
  if fps>=55 and abs(aspect-16/9)<.02:
   from inset import scan_inset
   from streams import legs,analyze_streams,frame_points,align_frames
   progress('Reading lower cameras independently',99)
   inset=scan_inset(video,CACHE,CACHE/(key+'-inset.npz'))
   if len(inset['rows'])>30 and np.any((inset['rows'][:,1]-960)*(rim[0]-960)>0):
    progress('Matching launch and descent streams',99)
    cache=CACHE/(key+'-'+side+'-v3-legs.npz')
    up,down=legs(video,rim,cache)
    if len(up)>10 and len(down)>10:
     streams=analyze_streams(d,team,c,rim,path,inset,up,down)
     if streams['events']:
      points=frame_points(video,rim,cache.with_suffix('.points.npz'))
      report.update(align_frames(streams,points,rim))
 if not review:
  from vision import review as vision_review
  vision_review(video,report,CACHE,progress)
  progress('Checking unresolved volleys and alliance totals',99)
  audit(report,info,c,d['memory'])
 return report
if __name__=='__main__':
 result=run(sys.argv[1],sys.argv[2])
 print('Attempts',len(result['events']),'Likely in',sum(q[7] or 0 for q in result['events']),'Coverage',result['coverage'])
