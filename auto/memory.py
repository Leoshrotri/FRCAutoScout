"""Per-match appearance learning and bidirectional evidence along robot tracks."""
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.ndimage import gaussian_filter1d
from identity import decode, corroborated, number_scores
from multiview import advance


def register(d, team, info):
    """Use a roster as a constraint. Never equate a suffix with its parent team."""
    if not info:
        return
    names = info['teams'].copy()
    if team not in names:
        # A substitute may wear another number. Require repeated visual support
        # on the matching color and exactly one unresolved slot there.
        r = d['rows']
        score = number_scores(d['nums'], [int(team)])[:, 0]
        hits = r[score > -4]
        if len(hits) < 6 or abs(hits[:, 6].mean()) < .45:
            return
        slots = [j for j, name in enumerate(names) if not name.isdigit() and (j<3)==(hits[:,6].mean()>0)]
        if len(slots) != 1:
            return
        names[slots[0]] = team
    d['roster'] = names


def seeds(d, team):
    """Require independent, same-color bursts before relaxing sparse OCR."""
    if team not in d.get('roster', []):
        return None
    r = d['rows']
    color = 1 if d['roster'].index(team)<3 else -1
    score = number_scores(d['nums'], [int(team)])[:,0]
    exact = np.array([decode(v)==team for v in d['nums'].argmax(2)])
    hits = (r[:,6]==color) & (score > -3.7)
    support = corroborated(r, hits)
    strong = hits & exact & (score > -2.6)
    if strong.sum()<3 or np.ptp(r[strong,0])<2 or support.sum()<6:
        return None
    return support & (score > -2.6)


def chains(d, flow):
    """Link adjacent detections using measured optical flow and appearance."""
    r, f = d['rows'], d['features']
    times, links = flow
    splits = np.split(np.arange(len(r)), np.flatnonzero(np.diff(r[:,0]))+1)
    ids = np.arange(len(r))
    for a,b in zip(splits,splits[1:]):
        dt = r[b[0],0]-r[a[0],0]
        if dt > .38:
            continue
        boxes = r[a,1:5].copy()
        i,j = np.searchsorted(times,r[[a[0],b[0]],0]-.001)
        for pts in links[i:j]:
            pts = pts[np.isfinite(pts[:,0])]
            for k,box in enumerate(boxes):
                shift = advance(box,pts,True)
                if shift is not None:
                    boxes[k] = shift
        delta = (boxes[:,None,:2]-r[b,1:3])/np.maximum(35,boxes[:,None,2:4])
        cost = np.linalg.norm(delta,axis=2)+.32*np.maximum(0,2-f[a]@f[b].T)
        cost += (r[a,6,None]*r[b,6]<0)*.8
        cost += .17*abs(np.log(r[a,3,None]/r[b,3]))
        u,v = linear_sum_assignment(cost)
        for x,y in zip(u,v):
            if cost[x,y]<.64:
                ids[b[y]] = ids[a[x]]
    return [g for g in np.split(np.argsort(ids,kind='stable'),np.cumsum(np.unique(ids, return_counts=True)[1])[:-1])]


def unit(x):
    return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-6)


def learn(d, flow, names, colors):
    """Fit a kernel ridge classifier from independent tracklets in this match."""
    r=d['rows']
    z=number_scores(d['nums'],list(map(int,names)))
    z[r[:,6,None]*colors<0]=-100
    groups=chains(d,flow)
    text=np.array([decode(v) for v in d['nums'].argmax(2)])
    # Keep training examples near trusted reads. Don't train on predictions.
    anchors=np.zeros_like(z)
    for k,name in enumerate(names):
        strong=(text==name)&(z[:,k]>-1.6)
        anchors[:,k]=corroborated(r,strong)*1.
        soft=seeds(d,name)
        if soft is not None:
            anchors[soft,k]=1
    labels=np.full(len(r),-1)
    for g in groups:
        for i in g[anchors[g].any(1)]:
            near=g[abs(r[g,0]-r[i,0])<1.6]
            k=anchors[i].argmax()
            if np.count_nonzero(anchors[near].sum(0))==1:
                labels[near]=k
    patch=d['patch'][:,:14].astype(float)/255
    gray=patch.mean(3)
    gray-=gray.mean((1,2),keepdims=True)
    x=np.hstack([unit(d['features']),.53*unit(gray.reshape(len(r),-1)),
                 .38*unit((patch-patch.mean(3,keepdims=True)).reshape(len(r),-1))])
    x=unit(x)
    examples=[]
    for k in range(len(names)):
        ix=np.where(labels==k)[0]
        examples.extend(ix[::max(1,int(np.ceil(len(ix)/100)))])
    if not examples:
        return {}
    kernel=np.exp(7*(x@x[examples].T-1))
    coef=np.linalg.solve(kernel[examples]+.24*np.eye(len(examples)),np.eye(len(names))[labels[examples]])
    pred=kernel@coef
    # Fuse appearance with bumper likelihoods, looking both forward and back.
    evidence=pred+np.clip((z+5)/5,0,1)*.84+anchors*2
    for g in groups:
        if len(g)>1:
            evidence[g]=.35*evidence[g]+.65*gaussian_filter1d(evidence[g],3,axis=0,mode='nearest')
    evidence[r[:,6,None]*colors<0]=-1
    tracks={name:[] for name in names}
    for ix in np.split(np.arange(len(r)),np.flatnonzero(np.diff(r[:,0]))+1):
        a,b=linear_sum_assignment(-evidence[ix])
        for i,k in zip(ix[a],b):
            rivals=evidence[i,np.arange(len(names))!=k]
            score=evidence[i,k]
            if score>.38 and score>max(rivals,default=0)+.14:
                tracks[names[k]].append([*r[i,:5],score])
    return {name:np.asarray(p) for name,p in tracks.items() if len(p)>=3}


def build(d, flow, team, color, names):
    if 'roster' in d:
        roster = d['roster']
        ids = [t for t in roster if t.isdigit()]
        colors = np.array([1 if roster.index(t)<3 else -1 for t in ids])
    else:
        from collections import Counter
        from multiview import labels
        words=labels(d)
        ids=[str(t) for t in names]
        sides=[color]*len(ids)
        for side in (color,-color):
            for word,n in Counter(words[d['rows'][:,6]==side]).most_common():
                if sides.count(side)>=3 or n<10:
                    break
                if len(word)>=3 and word not in ids and word[0]!='0':
                    ids.append(str(word))
                    sides.append(side)
        colors=np.array(sides)
    tracks=learn(d,flow,ids,colors)
    d['memory']=tracks
    d['color']=color
    # Compare against a bank of real reads even when machine vision has
    # suggested a long, otherwise unsupported path.
    f=unit(d['features'])
    good=(number_scores(d['nums'],[int(team)])[:,0]>-3.7)&(d['rows'][:,6]==color)
    if good.sum()>=3:
        similar=f@f[good].T
        d['affinity']=np.partition(similar,-3,axis=1)[:,-3:].mean(1)
    d['allies']=[name for name,c in zip(ids,colors) if c==color and name!=team]


def combine(d, path, team, rim):
    # A confident appearance observation outweighs a conflicting extrapolation.
    bank=d['memory']
    keep=[]
    target=bank.get(team,np.empty((0,6)))
    r=d['rows']
    sparse=len(d['confirmed'])<12
    for row in path:
        t=row[0]
        if t in d['confirmed']:
            keep.append(row)
            continue
        if np.any(abs(target[:,0]-t)<.04):
            continue
        if any(np.any((abs(bank[k][:,0]-t)<.1)&(np.linalg.norm(bank[k][:,1:3]-row[1:3],axis=1)<.45*rim[2])) for k in d['allies'] if k in bank):
            continue
        near=np.where((abs(r[:,0]-t)<.11)&(np.linalg.norm(r[:,1:3]-row[1:3],axis=1)<.45*rim[2]))[0]
        if len(near) and 'affinity' in d:
            if sparse and (d['affinity'][near].max()<.76 or not np.any(r[near,6])):
                continue
            if np.all(r[near,6]==-d['color']):
                continue
        keep.append(row)
    merged=np.vstack([np.asarray(keep).reshape(-1,5),target[:,:5]])
    return merged[np.unique(merged[:,0],return_index=True)[1]]
