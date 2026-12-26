"""Paired ablation on identical returns. Rate is an assumed independent input."""
import sys,subprocess,numpy as np,csv,json
sys.path.insert(0,'../rig3d')
from study import estimate
from collections import defaultdict
totals=defaultdict(list)
js="""
const {scan}=require('./model')
for(let mode of ['turn','block'])for(let a of [-60,-40,-20,0,20,40,60])for(let rep=0;rep<3;rep++){
 let seed=1000+a*5+rep
 let q=scan(a,mode,seed,true).filter(p=>p[2]>1.22&&p[2]<2.48&&Math.hypot(p[0],p[1])>5)
 console.log(JSON.stringify([mode,a,seed,q]))
}
"""
p=subprocess.Popen(['node','-e',js],text=True,stdout=subprocess.PIPE)
with open('paired.csv','w') as out:
 w=csv.writer(out)
 w.writerow('case angle seed side rate state estimate error'.split())
 for line in p.stdout:
    mode,a,seed,q=json.loads(line)
    pts=np.array(q)
    for side,rate in ([(1,0),(-1,0),(0,0)] if mode=='block' else [(0,0),(0,10),(0,12)]):
        sel=pts[pts[:,3]==side] if side else pts
        b=np.radians(rate*(.05-sel[:,4]))
        x,y,z=sel[:,:3].T
        obs=np.column_stack((x*np.cos(b)-y*np.sin(b),x*np.sin(b)+y*np.cos(b),z))
        val,_,state=estimate(obs)
        err=abs(val-a) if val is not None else None
        w.writerow([mode,a,seed,side,rate,state,val,err])
        totals[(mode,side,rate)].append(err)
assert p.wait()==0
for k,g in totals.items():
 e=[v for v in g if v is not None]
 print(k,len(e),sum(x>1.5 for x in e),max(e,default=None))
