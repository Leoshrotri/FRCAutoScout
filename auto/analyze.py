import os,sys,subprocess as sp, json, re
from pathlib import Path
import numpy as np
from prepare import CACHE,setup
from identity import identify,attribute,recover,separate_views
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

def run(key,team,progress=print):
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
 base,rim,teams,n,c=identify(d,team)
 side='left' if rim[0]<960 else 'right'
 fuel=CACHE/(key+'-v3-'+side+'.npy')
 if not fuel.exists():
  arcs=extract(video,rim,float(d['duration']),progress)
  temp=CACHE/(key+'-tmp.npy')
  np.save(temp,arcs);temp.replace(fuel)
 progress('Matching launches to the robot and estimating outcomes',95)
 d['flights']=np.load(fuel)
 path=recover(d,base,teams,c,rim)
 d['partners']=[]
 for name in teams[1:]:
  view=d.copy()
  try:track,hub,names,_,color=identify(view,str(name))
  except ValueError:continue
  if abs(hub[0]-rim[0])<rim[2]:
   d['partners'].append((recover(view,track,names,color,hub),view['confirmed']))
 events=attribute(d,path,rim,d['flights'],c)
 rawtimes=d['confirmed']
 times=d['hubs'][:,0]; windows=np.unique(np.round(times))
 seen=sum(np.min(abs(path[:,0]-t))<.5 for t in windows)
 coverage=round(100*seen/max(1,len(windows)))
 if len(path)<15 or coverage<10:raise ValueError('Too little reliable tracking to report a shot count for this robot.')
 return dict(tracker=3,limited=bool(rim[1]<rim[2]*1.8),key=key,team=team,reads=n,coverage=coverage,rim=np.round(rim,2).tolist(),side=side,
  path=[[round(float(v),3) for v in a]+[int(a[0] not in rawtimes)] for a in path],
  events=[[round(float(v),4) for v in a] for a in events])
if __name__=='__main__':
 result=run(sys.argv[1],sys.argv[2])
 print('Attempts',len(result['events']),'Likely in',sum(q[7] for q in result['events']),'Coverage',result['coverage'])
