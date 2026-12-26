import subprocess,sys,json,csv
import numpy as np
sys.path.insert(0,'../rig3d')
from study import estimate
with open('results.csv','w') as f:
    w=csv.writer(f)
    w.writerow('mode truth seed points cropped candidates status estimate error'.split())
    proc=subprocess.Popen(['node','batch.js'],stdout=subprocess.PIPE,text=True)
    for line in proc.stdout:
        mode,a,seed,n,p=json.loads(line)
        value,centers,state=estimate(np.array(p).reshape(-1,3))
        w.writerow([mode,a,seed,n,len(p),len(centers),state,value,None if value is None else abs(value-a)])
        f.flush()
    assert proc.wait()==0
