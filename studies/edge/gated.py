from score import *
with open('guard_scores.csv','w') as f:
 w=csv.writer(f)
 w.writerow('scenario n checked wrong_checked guarded wrong_guarded guarded_p95 longest_gap_s'.split())
 for key in ('ref_aligned','ref_covered','ref_moved','alt_shared','alt_fault','alt_night','alt_wet','challenge','extra'):
    rows=data(key)
    a=score(rows,'checked');b=score(rows,'guarded')
    w.writerow([key,len(rows),*a[:2],*b[:3],b[-1]])
    for r in rows:
        if math.isfinite(float(r['guarded'])):
            assert r['state']=='CHECKED' and r['guard']=='PASS'
    if key=='alt_shared':assert a[1]==45 and b[0]==0
    if key=='ref_moved':assert b[1]>0
for keys in [('normal','wide','revised'),('stress','wideStress','holdout'),('challenge','extra')]:
    raw=[data(key) for key in keys]
    for frames in zip(*raw):
        assert all(len(set(r[k] for r in frames))==1 for k in ('pts','raw','estimate','ts'))
print('pairing, checks and negative control OK')
