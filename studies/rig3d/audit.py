"""Independent fixture sensitivity only. Never drives the vehicle."""
import csv
import numpy as np
rows=list(csv.DictReader(open('frames.csv')))
assert len(rows)==1400
assert all(not r['estimate'] for r in rows if r['case'] in ('lost','wrong','block'))
for r in rows:
    if r['estimate']:
        assert abs(float(r['error'])-abs(float(r['truth'])-float(r['estimate'])))<1e-9
rng=np.random.default_rng(6621)
print('baseline_m,center_sigma_mm,imposed_yaw_deg,fixture_yaw_deg,passed_of_10000')
for baseline in (1.,2.):
    for sigma in (.003,.01):
        for yaw,fixture in [(0,0),(2,0),(2,-2)]:
            # Two independent scanners each observe a pair of surveyed target centres.
            a=np.radians(yaw+fixture)
            delta=rng.normal(0,sigma*np.sqrt(2),(10000,2,2))
            delta+=baseline*np.array([np.cos(a),np.sin(a)])
            residual=np.degrees(np.arctan2(delta[:,:,1],delta[:,:,0]))
            passed=(np.abs(residual).max(axis=1)<=.6).sum()
            print(baseline,int(sigma*1000),yaw,fixture,passed,sep=',')
