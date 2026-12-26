#!/bin/bash
set -euo pipefail
root=$PWD
for kind in aligned moved covered; do
 stage=$(mktemp -d)
 ln -s "$root/poses.txt" "$stage/poses.txt"
 python3 - "$kind" "$stage" <<'PY'
import sys,numpy as np
d=np.loadtxt('mesh.txt')
v=d[:,1:10].reshape(-1,3,3)
sel=(d[:,0]==1)&(v[:,:,0].max(1)<-3.5)&(v[:,:,0].min(1)>-6.22)
if sys.argv[1]=='moved':
 a=np.radians(-2.)
 v[sel,:,:2]=v[sel,:,:2]@np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])
if sys.argv[1]=='covered':
 d=d[~sel]
np.savetxt(sys.argv[2]+'/mesh.txt',d,fmt=['%d']+['%.9g']*9+['%d','%.5g'])
PY
 (cd "$stage" && "$root/sim" shared 0 45 21) | ./edge "ref_$kind.csv"
done
