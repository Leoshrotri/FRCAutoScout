"""Resolve a whole volley against independent flights, tracks and competing shooters."""
from collections import Counter
import numpy as np
from scipy.spatial import cKDTree


def stable_times(hubs,rim):
    x,y,w=rim
    times=hubs[(abs(hubs[:,1]-x)<.55*w)&(abs(hubs[:,2]-y)<.35*w),0]
    # The opposite hub can verify that the same wide camera is still on air.
    other=hubs[(hubs[:,1]-960)*(x-960)<0]
    if len(times)>=10 and len(other)>15:
        center=np.median(other[:,1:4],axis=0)
        fixed=other[np.linalg.norm((other[:,1:4]-center)/w,axis=1)<.23]
        if len(fixed) and (cKDTree(fixed[:,0:1]).query(times[:,None])[0]<.18).sum()>=6:
            times=np.r_[times,fixed[:,0]]
    return times


def fit(p,arc,w):
    t,x,y,v,g,_=arc
    near=p[(p[:,0]>t-1.42)&(p[:,0]<t-.06)]
    if not len(near):
        return 9.,t-.6,None
    rise=np.sqrt(np.maximum(.025,(near[:,2]-.62*near[:,4]-y)/g))
    err=np.hypot((x-v*(rise+.06*rise**2)-near[:,1])/np.maximum(w*.48,near[:,3]*.52),
                 (near[:,0]-t+rise)/.23)
    i=err.argmin()
    return float(err[i]),float(t-rise[i]),near[i]


def decide(d,team,path,rim,color,old):
    hx,hy,w=rim
    times=stable_times(d['hubs'],rim)
    allies=d['allies']
    tracks=d['memory']
    r=d['rows']
    old={tuple(e[:5]):e for e in old}
    fitted=[]
    for arc in d['flights']:
        t,x,y,v,g,q=arc
        if not np.isfinite(arc).all() or g<=0 or y>=hy or not len(times) or np.min(abs(times-t))>.75:
            continue
        dt=np.sqrt((hy-y)/(g*1.03))
        offset=abs(x+v*(dt-.06*dt**2)-hx)/w
        if offset>.94:
            continue
        err,start,bot=fit(path,arc,w)
        other=[fit(tracks[k],arc,w)[0] if k in tracks else 9. for k in allies]
        alt=min(other,default=9.)
        cost,_,learned=fit(tracks.get(team,np.empty((0,6))),arc,w)
        trusted=cost<1.1 or (bot is not None and bot[0] in d['confirmed'])
        possible=r[(abs(r[:,0]-start)<.21)&(r[:,6]!=-color)]
        if bot is not None:
            possible=possible[np.linalg.norm(possible[:,1:3]-bot[1:3],axis=1)>.55*w]
        rival=fit(possible,arc,w)[0]
        # Keep unresolved when another identifiable shooter fits equally well.
        reason='unresolved'
        if alt<1.15 and alt<err+.2:
            reason='other'
        elif bot is not None and (bot[1]-hx)*np.sign(hx-960)>-1.1*w and alt>err+.2:
            if trusted and err<1.32 and rival>err-.12:
                reason='appearance'
            elif tuple(arc[:5]) in old and err<1.4:
                reason='track'
            elif err<.84 and rival>err+.3 and q>.7:
                reason='track'
        # Back-project a possible hidden launch close behind the hub.
        rise=np.sqrt(max(.025,(hy+.32*w-y)/g))
        hidden=abs(x-v*(rise+.06*rise**2)-hx)<.63*w
        if reason=='unresolved' and hidden and q>.55 and len(other)==2 and alt>1.15:
            present=all(k in tracks and np.min(abs(tracks[k][:,0]-(t-rise)))<.46 for k in allies)
            nearby=path[abs(path[:,0]-(t-rise))<.38]
            conflict=any(np.any((abs(tracks[k][:,0]-t+rise)<.35)&(abs(tracks[k][:,1]-hx)>w))
                         for k in [team] if k in tracks)
            if present and not conflict and (len(d['confirmed'])<12 or not len(nearby) or np.min(abs(nearby[:,1]-hx))<w):
                reason='exclusion'
                start=t-rise
        fitted.append([arc,start,t+dt,offset,reason,err,alt,rival,hidden])
    if not fitted:
        return [],[]
    # Freeze direct evidence before inference. Newly inferred shots cannot
    # recursively validate other shots or alter the measured trajectory count.
    coords=np.array([a[:4] for a,*_ in fitted])/[1.65,.43*w,.34*w,.76*w]
    tree=cKDTree(coords)
    decisions=[e[4] for e in fitted]
    # Revisit windows with competing hypotheses. Compare launch origins
    # with robot detections along the corridor between prior and next sighting.
    reliable=tracks.get(team,np.empty((0,6)))
    accepted=[];excluded=[]
    grid=coords.copy()
    grid[:,0]*=.55
    window=cKDTree(grid)
    for i,(arc,start,end,offset,why,err,alt,rival,hidden) in enumerate(fitted):
        if why!='unresolved' or err<1.6 or alt<1.25 or arc[5]<.57:
            continue
        t,x,y,v,g,q=arc
        near=window.query_ball_point(grid[i],1)
        if len(near)<4 or np.ptp([fitted[j][0][0] for j in near])<.24:
            continue
        # Evidence from both sides of an occlusion must be physically reachable.
        before=path[path[:,0]<t-.5]
        after=path[path[:,0]>t-.5]
        if not len(before) or not len(after):
            continue
        left,right=before[-1],after[0]
        gap=right[0]-left[0]
        if gap>24 or gap<.6:
            continue
        region=np.where((abs(r[:,0]-t+.65)<1.25)&(r[:,6]!=-color)&(r[:,3]>.3*w))[0]
        rows=r[region]
        if not len(rows):continue
        rise=np.sqrt(np.maximum(.025,(rows[:,2]-.62*rows[:,4]-y)/g))
        dx=abs(x-v*(rise+.06*rise**2)-rows[:,1])/w
        reachable=np.ones(len(rows),bool)
        for endpoint in [left,right]:
            distance=np.hypot(rows[:,1]-endpoint[1],1.6*(rows[:,2]-endpoint[2]))
            reachable &= distance < w*(.76+3.1*abs(rows[:,0]-endpoint[0]))
        ids=region[(dx<.41)&reachable]
        if len(ids)<3 or np.ptp(r[ids,0])<.25:
            continue
        # A nearby ally with a confirmed label overrides proximity.
        at=r[ids]
        anchor=np.median(at[:,1:3],axis=0)
        if any(np.any((abs(tracks[k][:,0]-t+.65)<.55)&
                      (np.linalg.norm(tracks[k][:,1:3]-anchor,axis=1)<.53*w))
               for k in allies if k in tracks):
            continue
        if 'affinity' not in d or np.median(d['affinity'][ids])<.74:
            continue
        if len(reliable) and np.any((abs(reliable[:,0]-t+.65)<.5)&(abs(reliable[:,1]-anchor[0])>w)):
            continue
        # Require a same-color candidate or the other two partners elsewhere.
        elsewhere=all(k in tracks and np.min(abs(tracks[k][:,0]-t+.65))<2.1 for k in allies)
        if not ((at[:,6]==color).sum()>=3 or (len(allies)==2 and elsewhere)):
            continue
        if min(abs(left[1]-anchor[0]),abs(right[1]-anchor[0]))>3*w:
            continue
        fitted[i][1]=t-float(np.median(np.sqrt(np.maximum(.025,(at[:,2]-.62*at[:,4]-y)/g))))
        fitted[i][4]='corridor'
        decisions[i]='corridor'
    for i,(arc,start,end,offset,why,err,alt,rival,hidden) in enumerate(fitted):
        t,x,y,v,g,q=arc
        close=tree.query_ball_point(coords[i],1)
        support=[j for j in close if j!=i and decisions[j] in ('appearance','track','exclusion','corridor')]
        against=sum(decisions[j]=='other' for j in close)
        if why=='unresolved' and q>.57 and alt>1.35 and not against and len(support)>=3:
            before=min(fitted[j][0][0] for j in support)<t
            after=max(fitted[j][0][0] for j in support)>t
            if (err<1.65 and rival>.7) or (before and after and (hidden or err==9.)):
                why='volley'
                start=t-np.median([fitted[j][0][0]-fitted[j][1] for j in support])
        if why=='exclusion' and (not support or against>len(support)):
            why='unresolved'
        if why=='track' and len(close)<3 and err>.6:
            why='unresolved'
        evidence=why in ('volley','exclusion','corridor')
        result=None if .36<offset<.46 else int(offset<=.36)
        row=[round(float(n),4) for n in [t,x,y,v,g,start,end]]
        row.extend([result,int(evidence or q<.7 or result is None),round(float(q),4),int(why!='appearance'),0,
                    'between sightings' if why=='corridor' else 'partner elimination' if why=='exclusion' else 'nearby flights' if why=='volley' else '', 'arc',why,'projected'])
        (excluded if why in ('unresolved','other') else accepted).append(row)
    if len(d['confirmed'])<12 and 'affinity' in d:
        # A weak path cannot overrule a visually inconsistent shooter. Check
        # whole bursts so a single unusual orientation cannot erase a volley.
        kept=[]
        for run in np.split(np.arange(len(accepted)),np.where(np.diff([e[0] for e in accepted])>1.3)[0]+1):
            evidence=[]
            for j in run:
                t,x,y,v,g=accepted[j][:5]
                rise=np.sqrt(np.maximum(.025,(r[:,2]-.62*r[:,4]-y)/g))
                err=np.hypot((x-v*(rise+.06*rise**2)-r[:,1])/(.48*w),(t-rise-r[:,0])/.4)
                visible=(r[:,6]==color)&(err<1.15)
                if visible.any():
                    evidence.append(d['affinity'][visible].mean())
            weak=len(evidence)>=3 and np.median(evidence)<.76
            for j in run:
                e=accepted[j]
                if weak and e[14] in ('corridor','track','volley'):
                    e[14]='unresolved'
                    excluded.append(e)
                else:
                    kept.append(e)
        accepted=kept
    return accepted,sorted(excluded,key=lambda e:e[0])


def audit(report,info,color,bank):
    events=report['events']
    others=report.get('otherFlights',[])
    allshots=events+others
    check=dict(roles=dict(Counter(e[14] for e in events if len(e)>14)),
               tracked={k:len(v) for k,v in bank.items()},
               candidateCount=len(allshots),candidateIn=sum(e[7]==1 for e in allshots),
               ambiguous=sum(e[7] is None for e in allshots),
               unresolved=sum(e[14]=='unresolved' for e in others))
    if info:
        check.update(match=info['match'],alliance='red' if color>0 else 'blue')
        scores=info['scores'].get('Total Fuel Points')
        if scores:
            check['official']=scores[int(color<0)]
            check['difference']=check['candidateIn']-check['official']
    # Revisit the largest unexplained runs for review without treating
    # official totals as a target for allocating attempts or makes.
    gaps=[]
    for e in sorted(others,key=lambda e:e[0]):
        if e[14]!='unresolved':
            continue
        if not gaps or e[0]-gaps[-1][-1][0]>1.2:
            gaps.append([])
        gaps[-1].append(e)
    check['reviewWindows']=[[round(g[0][5],2),round(g[-1][6],2),len(g)]
                            for g in sorted(gaps,key=len,reverse=True)[:6] if len(g)>=4]
    report['context']=check
