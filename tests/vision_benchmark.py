"""Reproduce the automatic tracker, motion-only and local MLX preview totals."""
import copy
import json
from analyze import run, CACHE
from vision import apply, groups, signature


def benchmark():
    for q,key,team in ((12,'fsCkn4IcjmE','9995'), (25,'kd17Vc5VWeI','9995'),
                       (47,'OMIWogOCcVQ','9995'), (43,'ZIlDmz1-EqA','8005')):
        report=run(key,team,review={})
        if 'clips' not in report['vision']:
            raise RuntimeError(report['vision']['status'])
        plans=groups(report)
        votes=json.loads((CACHE/(signature(CACHE/(key+'.mp4'),plans,report)+'.vision.json')).read_text())
        control=copy.deepcopy(report)
        apply(control,plans,votes,ablation=True)
        for label,additional in [('tracker',[]),('motion',control['vision']['suggestions']),
                                 ('preview',report['vision']['suggestions'])]:
            events=report['events']+additional
            print(q,label,len(events),sum(e[7]==1 for e in events),sum(e[7] is None for e in events))
        (CACHE/f'vision-Q{q}.json').write_text(json.dumps(report))


if __name__=='__main__':
    benchmark()
