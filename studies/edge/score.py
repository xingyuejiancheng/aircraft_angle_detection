from pathlib import Path
import csv,json,math,itertools
import numpy as np
names=['normal','wide','revised','stress','wideStress','holdout','fault','night','wet','shared','low_night','low_shared','alt_shared','alt_fault','alt_night','alt_wet','challenge','extra','ref_aligned','ref_moved','ref_covered']
def data(name):
 path=np.loadtxt('challenge/poses.txt' if name in ('challenge','extra') else 'poses.txt')
 rows=list(csv.DictReader(open(name+'.csv')))
 expected={'night':100,'low_night':100,'low_shared':45,'wet':110,'shared':45}.get(name.removeprefix('alt_'),45 if name.startswith('ref_') else 300)
 assert len(rows)==expected,(name,len(rows))
 for i,r in enumerate(rows):
    assert int(r['frame'])==i
    t,x,y,psi,theta,beta,v,w,wa,steer=path[i*100+50]
    r.update(time=t,x=x,y=y,psi=psi,truth=math.degrees(beta),v=v,steer=math.degrees(steer))
    r['real_delta']=2*math.sin(.65*t)+(6 if name.endswith('fault') and 24<=t<26 else 0)-r['truth']
 return rows
def score(rows,col):
 errs=[abs(float(r[col])-r['truth']) for r in rows]
 ok=[x for x in errs if math.isfinite(x)]
 miss=max([len(list(g)) for k,g in itertools.groupby(errs,key=math.isnan) if k]+[0])
 return [len(ok),sum(x>1.5 for x in ok),round(float(np.percentile(ok,95)),4) if ok else '',round(max(ok),4) if ok else '',round(.1*miss,1)]
if __name__=='__main__':
 with open('scores.csv','w') as f:
    w=csv.writer(f)
    w.writerow(['scenario','frames']+[c+'_'+m for c in ['raw','estimate','checked'] for m in ['n','bad','p95','max','gap_s']]+['delta_p95'])
    for name in names:
      rows=data(name)
      vals=[score(rows,c) for c in ['raw','estimate','checked']]
      de=[abs(float(r['delta'])-r['real_delta']) for r in rows if r['state']=='CHECKED']
      d=round(float(np.percentile(de,95)),4) if de else ''
      print(name,*vals,d)
      w.writerow([name,len(rows),*sum(vals,[]),d])
      if name.endswith('fault'):
       assert all(r['state']!='CHECKED' for r in rows if any(l<=r['time']<h for l,h in [(3,9),(11,13),(15,16),(18,23),(24,28)]))
      if name in ('ref_aligned','ref_covered'):assert all(math.isnan(float(r['guarded'])) for r in rows)
