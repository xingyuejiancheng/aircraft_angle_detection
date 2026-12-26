"""Attach independent cross-check results to the pre-guard visualizations."""
from pathlib import Path
import csv
import json
s=Path('replay.html').read_text()
mapping={}
for name in ['challenge','extra','alt_night','alt_wet','alt_shared','alt_fault','normal','stress']:
 g=list(csv.DictReader(open('ref_'+name+'.csv' if name in ('normal','stress') and Path('ref_'+name+'.csv').exists() else name+'.csv')))
 mapping[name]=[r['guard'] for r in g]
s=s.replace('const legend=', 'const reference='+json.dumps(mapping)+';const legend=').replace(" $('slider').value=i;", """ const ref=reference[$('sc').value]?.[i]
 let label=ref=='DRIFT'?'基准偏移 · 拒绝':ref=='NO_REF'?'无基准 · 拒绝':ref=='PASS'?(v==null?'拒绝':'通过'):'未单列'
 $('cards').innerHTML+='<article>基准检查后<strong style="font-size:16px;color:#ffcb87">'+label+'</strong></article>'
 $('slider').value=i;""")
s=s.replace("这里展示加车身基准检查之前的结果。","曲线与角度栏为基准检查前的结果，最终状态看最右栏。")
Path('replay.html').write_text(s)
