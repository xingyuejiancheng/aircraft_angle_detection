import csv,json,itertools
import numpy as np
from study import world,scan,estimate,mounts
from pathlib import Path
rows=list(csv.DictReader(open('frames.csv')))
assert len(rows)==1400
summary=[]
traces={}
examples={}
def short(x):
    return round(float(x),4) if x!='' else None
for key,items in itertools.groupby(rows,lambda r:tuple(r[k] for k in ('phase','mode','mount','case'))):
    phase,mode,mount,case=key
    g=list(items)
    e=[float(r['error']) for r in g if r['error']]
    bad=sum(x>1.5 for x in e)
    s=[*key,len(g),len(e),bad,short(np.percentile(e,95)) if e else None,short(max(e)) if e else None]
    print(*s)
    summary.append(s)
    traces['/'.join(key)]=[[short(r['truth']),short(r['estimate']),int(r['seed']),r['status'],int(r['candidates'])] for r in g]
    if phase=='test' and mode=='dense' and case in ('clear','block','bias','clutter'):
        r=g[30] if case!='block' else g[21]
        scene=world(float(r['truth']),case,0)
        cloud=scan(scene,mounts[mount],mode,np.random.default_rng(int(r['seed'])),case)
        value,centers,_=estimate(cloud)
        assert short(value if value is not None else '')==short(r['estimate'])
        p=cloud[(cloud[:,2]>1.22)&(cloud[:,2]<2.48)&(cloud[:,0]>2)]
        examples[case]=[scene,np.round(p[::max(1,len(p)//340)],2).tolist(),np.round(centers,3).tolist(),float(r['truth']),short(r['estimate']),r['seed']]
with open('summary.csv','w') as f:
    w=csv.writer(f)
    w.writerow('phase sensor mount case total outputs bad p95 max'.split())
    w.writerows(summary)
data=json.dumps([summary,traces,examples,mounts],ensure_ascii=False,separators=(',',':'))
Path('review.html').write_text(Path('template.html').read_text().replace('DATA_HERE',data))
