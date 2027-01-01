"""Second opinion on ambiguous streams. No model-generated coordinates or counts."""
import cv2 as cv
import numpy as np
from pathlib import Path
import tempfile, subprocess, json, os, re, hashlib

VERSION='qwen3-vl-4b-v1'
LIMIT=12

def source(e):
    dt=np.clip(e[5]-e[0],-1.1,-.28)
    return e[1]+e[3]*(dt-.06*dt*dt)

def groups(report):
    width=report['rim'][2]
    selected=[]
    for pool,roles in [('otherFlights',{'unresolved'}),('events',{'corridor','exclusion','volley','track'})]:
        runs=[]
        for i,e in sorted(enumerate(report.get(pool,[])),key=lambda x:x[1][0]):
            if e[14] not in roles or e[9]<.55 or e[13]=='descent':continue
            def distance(run):
                if e[0]-run[-1][1][0]>1.15 or e[0]-run[0][1][0]>5:return 99
                f=np.median([v[:6] for _,v in run[-8:]],0)
                return np.linalg.norm([(source(e)-source(f))/(.75*width),(e[2]-f[2])/(width*.35),(e[3]-f[3])/(width*1.05)])
            near=min(runs,key=distance,default=None)
            if near and distance(near)<1:near.append((i,e))
            else:runs.append([(i,e)])
        for run in runs:
            if len(run)<4 or not 0<=np.median([source(v) for _,v in run])<1920:continue
            ids,rows=zip(*run)
            selected.append(dict(pool=pool,ids=list(ids),start=round(float(min(e[5] for e in rows)),2),
                                 end=round(float(max(e[6] for e in rows)),2),x=int(np.median([source(e) for e in rows]))))
    # Reserve room for false positives as well as missing volleys.
    selected.sort(key=lambda g:-len(g['ids']))
    picked=[g for g in selected if g['pool']=='events'][:LIMIT//3]
    picked.extend([g for g in selected if g not in picked][:LIMIT-len(picked)])
    return sorted(picked,key=lambda g:g['start'])

def frames(video,report,plans,folder):
    cap=cv.VideoCapture(str(video))
    fps=cap.get(5)
    if fps<=0:raise ValueError('Unreadable video')
    last=max(0,int(cap.get(7))-1)
    def grab(t):
        cap.set(1,max(0,min(last,round(t*fps))))
        ok,f=cap.read()
        if not ok:raise ValueError('Missing frame')
        return cv.resize(f,(1920,round(f.shape[0]*1920/f.shape[1])))
    def crop(im,x,y,w,h):
        a,b=int(np.clip(x-w/2,0,max(0,im.shape[1]-w))),int(np.clip(y-h/2,0,max(0,im.shape[0]-h)))
        return im[b:b+h,a:a+w]
    try:
        hx,hy,hw=report['rim']
        jobs=[]
        for i,g in enumerate(plans):
            start,stop=g['start'],g['end']
            center=(start+stop)/2
            tiles=[]
            for t in sorted([start-.65,start+.1,center-.28,center+.08,stop-.68,stop+.4]):
                t=max(0,t)
                img=grab(t)
                w=int(min(1920,hw*2.35))
                h=int(w*.91)
                cy=hy+.65*hw
                if not 0<=g['x']<img.shape[1]:raise ValueError('Source off screen')
                a=int(np.clip(g['x']-w/2,0,img.shape[1]-w))
                tile=cv.resize(crop(img,g['x'],cy,w,h),(256,224))
                xpos=int((g['x']-a)*256/w)
                cv.arrowedLine(tile,(xpos,223),(xpos,204),(255,0,255),3)
                tiles.append(tile)
            sheet=np.vstack([np.hstack(tiles[k:k+2]) for k in (0,2,4)])
            name=f'{i}.jpg'
            if not cv.imwrite(str(folder/name),sheet):raise OSError('Frame write failed')
            jobs.append(dict(image=name,team=report['team']))
        (folder/'jobs.json').write_text(json.dumps(jobs))
    finally:cap.release()

def parse(text):
    m=re.match(r'^\s*(TOWER|ROBOT|EMPTY|UNCLEAR)\b',text.strip('* '),re.I)
    return m[1].upper() if m else 'UNCLEAR'

def apply(report,plans,votes,ablation=False):
    """Only add a continuation of an already supported stream. Never relabel a partner."""
    width=report['rim'][2]
    selected=set()
    original=report['events']
    other=report['otherFlights']
    path=np.array(report['path'])
    checks=[]
    for i,plan in enumerate(plans):
        label=parse(votes[f'{i}.jpg'])
        x=plan['x']
        at_hub=abs(x-report['rim'][0])<.62*width
        near=path[(path[:,0]>=plan['start']-.3)&(path[:,0]<=plan['end']-.4)]
        conflict=any(not p[5] and abs(p[1]-x)>1.25*width for p in near)
        agrees=label==('TOWER' if at_hub else 'ROBOT')
        ids=[]
        if plan['pool']=='otherFlights' and (agrees or ablation) and not conflict:
            for j in plan['ids']:
                e=other[j]
                if e[14]!='unresolved' or e[9]<.62:continue
                def similar(f):
                    return (abs(f[0]-e[0])<1.6 and abs(source(f)-source(e))<.55*width
                            and abs(f[2]-e[2])<.32*width and abs(f[3]-e[3])<.74*width)
                allies=[f for f in original if similar(f)]
                if len(allies)<3 or any(f[14]=='other' and similar(f) for f in other):continue
                if at_hub and not any(f[14] in ('exclusion','appearance','bumper','inset') for f in allies):continue
                ids.append(j)
            if len(ids)<2:ids=[]
            selected.update(ids)
        checks.append(dict(start=plan['start'],end=plan['end'],size=len(plan['ids']),label=label,
                           added=len(ids),pool=plan['pool'],conflict=bool(conflict or not agrees)))
    recovered=[]
    for i in sorted(selected):
        row=list(other[i])
        row[8]=row[10]=1
        row[12]='vision-supported continuation'
        row[14]='vision'
        recovered.append(row)
    # Keep hypotheses separate. A visible robot does not prove which team shot.
    report['vision']=dict(model='Qwen3-VL 4B',clips=checks,added=len(recovered),
                          before=len(original),suggestions=recovered)

def signature(video,plans,report):
    h=hashlib.sha256()
    h.update(Path(__file__).read_bytes())
    h.update(Path(__file__).with_name('vision_worker.py').read_bytes())
    h.update(json.dumps([VERSION,report['team'],report['rim'],plans],sort_keys=True).encode())
    with open(video,'rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def read_votes(lines):
    out={}
    for line in lines:
        if line.startswith('VERDICT '):
            image,text=json.loads(line[8:])
            out[image]=text
    return out

def review(video,report,cache,progress):
    py=cache/'vision/bin/python'
    model=cache/'qwen'
    if os.getenv('FRC_VISION','1')=='0' or not py.exists() or not (model/'model.safetensors').exists():
        report['vision']={'status':'Local vision model unavailable or disabled'}
        return
    plans=groups(report)
    if not plans:
        report['vision']={'status':'No eligible ambiguous clips'}
        return
    try:
        path=cache/(signature(video,plans,report)+'.vision.json')
        if path.exists():
            votes=json.loads(path.read_text())
        else:
            with tempfile.TemporaryDirectory() as tmp:
                folder=Path(tmp)
                progress(f'Sampling six frames from each of {len(plans)} ambiguous clips',99)
                frames(video,report,plans,folder)
                progress(f'Qwen3-VL reviewing {len(plans)} clips on this computer',99)
                proc=subprocess.run([str(py),str(Path(__file__).with_name('vision_worker.py')),tmp,str(model)],
                                    timeout=480,capture_output=True,text=True,check=True)
                votes=read_votes(proc.stdout.splitlines())
                if len(votes)!=len(plans):raise ValueError('Incomplete review')
                path.write_text(json.dumps(votes))
        apply(report,plans,votes)
    except (OSError,ValueError,KeyError,cv.error,subprocess.SubprocessError) as exc:
        print('Local vision review failed:',type(exc).__name__,flush=True)
        report['vision']={'status':'Vision review failed. Showing tracking results only.'}
