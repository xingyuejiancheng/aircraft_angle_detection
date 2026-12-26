import csv,json
from pathlib import Path
rows=list(csv.reader(open('results.csv')))[1:]
assert len(rows)==126
for key in dict.fromkeys(r[0] for r in rows):
    e=[float(r[-1]) for r in rows if r[0]==key and r[-1]]
    print(key,len(e),sum(x>1.5 for x in e),max(e,default=None))
Path('preview.html').write_text(Path('view.tpl').read_text().replace('/*MODEL*/',Path('model.js').read_text()).replace('/*RESULTS*/',json.dumps(rows)))
