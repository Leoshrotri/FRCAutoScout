"""Local or cloud analysis service. Only public YouTube IDs are accepted."""
import json,re,threading,uuid,traceback,time,sys,os
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
from prepare import CACHE
ROOT=Path(__file__).resolve().parents[1]
CLOUD=os.getenv('FRC_CLOUD')=='1'
ADDR='127.0.0.1:8765'
PAGES='https://leoshrotri.github.io'
uploads={};jobs={};lock=threading.Lock()

def worker(job,key,team,restore=False):
 def progress(label,pct):jobs[job]=dict(label=label,pct=pct)
 try:
  if restore:
   from analyze import source
   progress('Restoring replay video',10)
   source(key)
   jobs[job]=dict(pct=100,label='Ready',result=dict(key=key))
   return
  from analyze import run
  report=run(key,team,progress)
  jobs[job]=dict(pct=100,label='Ready',result=report)
 except Exception as e:
  traceback.print_exc()
  jobs[job]=dict(error=str(e) if isinstance(e,ValueError) else 'Analysis failed. See the local engine log and try a different clip.')
 finally:lock.release()

class App(BaseHTTPRequestHandler):
 def send(self,status,data):
  body=json.dumps(data).encode()
  self.send_response(status);self.send_header('Content-Type','application/json')
  self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store')
  self.end_headers();self.wfile.write(body)
 def allowed(self):
  if CLOUD:
   return self.headers.get('Origin') in (PAGES,None) and (self.command!='POST' or self.headers.get('Origin')==PAGES)
  return self.headers.get('Host')==ADDR and self.headers.get('Origin') in (None,'http://'+ADDR,PAGES)
 def end_headers(self):
  if self.headers.get('Origin')==PAGES:
   self.send_header('Access-Control-Allow-Origin',PAGES);self.send_header('Access-Control-Allow-Private-Network','true')
   self.send_header('Access-Control-Allow-Methods','GET,POST,OPTIONS')
   self.send_header('Access-Control-Allow-Headers','Content-Type')
  self.send_header('X-Content-Type-Options','nosniff')
  self.send_header('X-Frame-Options','DENY')
  super().end_headers()
 def do_OPTIONS(self):
  self.send(200 if self.allowed() else 403,{})
 def upload(self):
  # Only accept a single ordered MP4 upload. Never use client filenames.
  if not lock.acquire(False):return self.send(409,dict(error='Engine busy. Retry shortly.'))
  try:
   p=self.path.split('/')[-1]
   n=int(self.headers.get('Content-Length','0'))
   if not 0<n<=3000000:return self.send(400,dict(error='Invalid chunk size.'))
   self.connection.settimeout(45)
   chunk=self.rfile.read(n)
   if len(chunk)!=n:raise ValueError()
   if p=='new':
    if chunk[4:8]!=b'ftyp':return self.send(400,dict(error='Choose an MP4 video file.'))
    for k in list(uploads):
     if time.time()-uploads[k]>120:
      (CACHE/(k+'.part')).unlink(missing_ok=True);del uploads[k]
    if len(uploads)>=3:return self.send(409,dict(error='Upload slots busy. Please retry in two minutes.'))
    p=uuid.uuid4().hex;uploads[p]=time.time()
   if p not in uploads:raise ValueError()
   f=CACHE/(p+'.part')
   if (f.stat().st_size if f.exists() else 0)+n>450000000:raise ValueError()
   with f.open('ab') as stream:stream.write(chunk)
   uploads[p]=time.time()
   return self.send(200,dict(upload=p))
  except (ValueError,OSError):return self.send(400,dict(error='Upload interrupted. Please retry.'))
  finally:lock.release()
 def do_POST(self):
  if self.allowed() and self.path.startswith('/api/upload/'):
   return self.upload()
  if not self.allowed() or self.path not in ('/api/start','/api/restore') or self.headers.get('Content-Type')!='application/json':return self.send(403,{})
  try:
   length=int(self.headers.get('Content-Length','0'))
   assert 0<length<512
   q=json.loads(self.rfile.read(length));key=q['key'];team=q['team']
   if not re.fullmatch('[a-zA-Z0-9_-]{11}',key) or not re.fullmatch('[1-9][0-9]{0,4}',team):raise ValueError()
  except Exception:return self.send(400,{'error':'Use an individual video and numeric team number.'})
  restore=self.path=='/api/restore'
  if restore and q.get('upload'):return self.send(400,{})
  if q.get('upload'):
   token=q['upload']
   if not isinstance(token,str) or token not in uploads:return self.send(400,dict(error='Upload expired.'))
   uploads.pop(token,None)
   key='file'+uuid.uuid4().hex[:7]
   (CACHE/(token+'.part')).replace(CACHE/(key+'.mp4'))
  if CLOUD:
   for old,item in list(jobs.items()):
    res=item.get('result',{})
    if res.get('key')==key and (restore or res.get('team')==team) and (CACHE/(key+'.mp4')).is_file():
     return self.send(200,dict(job=old))
  job=uuid.uuid4().hex
  if not lock.acquire(False):return self.send(409,{'error':'The engine is already working on a match. Let it finish before starting another.'})
  if CLOUD:
   while len(jobs)>=40:jobs.pop(next(iter(jobs)))
   videos=sorted(CACHE.glob('*.mp4'),key=lambda p:p.stat().st_mtime)
   for old in videos[:-7]:
    if old.stem!=key and re.fullmatch('[a-zA-Z0-9_-]{11}',old.stem):
     for f in CACHE.glob(old.stem+'*'):f.unlink(missing_ok=True)
  jobs[job]=dict(pct=1,label='Preparing local analysis')
  threading.Thread(target=worker,args=(job,key,team,restore),daemon=True).start()
  self.send(200,dict(job=job))
 def do_GET(self):
  if not self.allowed():return self.send(403,{})
  name=urlsplit(self.path).path[1:] or 'index.html'
  if name=='api/health':return self.send(200,{'service':'FRCAutoScout','busy':lock.locked()})
  if name.startswith('api/status/'):return self.send(200,jobs.get(name.split('/')[-1],{'error':'Session expired.'}))
  if name.startswith('api/video/'):
   q=jobs.get(name.split('/')[-1],{}).get('result')
   if not q:return self.send(404,{})
   p=CACHE/(q['key']+'.mp4')
  elif CLOUD:return self.send(404,{})
  elif re.fullmatch(r'vision-review\.html|mirage-context\.csv|mirage-comparison\.html|index\.html|scout\.js|automatic\.js|q(12|25|47)\.jpg|Mirage-Q(12|25|47)\.(html|mp4)',name):p=ROOT/name
  else:return self.send(404,{})
  if not p.is_file():return self.send(404,{})
  size=p.stat().st_size
  match=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range',''))
  start=int(match[1]) if match else 0
  stop=min(size,int(match[2])+1) if match and match[2] else size
  if start>=stop:return self.send(416,{})
  self.send_response(206 if match else 200)
  self.send_header('Content-Type',{'.csv':'text/csv','.mp4':'video/mp4','.js':'text/javascript','.html':'text/html; charset=utf-8','.jpg':'image/jpeg'}[p.suffix])
  self.send_header('Accept-Ranges','bytes')
  self.send_header('Content-Length',str(stop-start))
  if match:self.send_header('Content-Range',f'bytes {start}-{stop-1}/{size}')
  self.end_headers()
  with p.open('rb') as f:
   f.seek(start)
   try:
    while start<stop:
     data=f.read(min(524288,stop-start))
     if not data:break
     self.wfile.write(data);start+=len(data)
   except (ConnectionResetError,BrokenPipeError):pass

if __name__=='__main__':
 server=ThreadingHTTPServer(('0.0.0.0' if CLOUD else '127.0.0.1',8765),App)
 print('FRCAutoScout ready at http://'+ADDR,flush=True)
 if '--open' in sys.argv:
  import webbrowser
  webbrowser.open('http://'+ADDR)
 server.serve_forever()
