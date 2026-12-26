"""Board-side replay benchmark. Python standard library, native edge process, no SDK required."""
import csv,subprocess,tempfile,statistics,sys,time,platform,pathlib,os
src=sys.argv[1]
reps=int(sys.argv[2]) if len(sys.argv)>2 else 1
def perc(d,p):return sorted(d)[round(p*(len(d)-1))]
def temps():
 a=[]
 for f in pathlib.Path('/sys/class/thermal').glob('thermal_zone*/temp'):
  try:a.append(int(f.read_text())/1000)
  except (OSError,ValueError):pass
 return max(a,default='NA')
print(platform.machine(),platform.release(),os.path.getsize(src),'bytes')
with tempfile.TemporaryDirectory() as d:
 p=d+'/out.csv'
 for i in range(reps):
    start=time.perf_counter()
    with open(src,'rb') as f:
        subprocess.run(['./edge',p,'-']+sys.argv[3:5],check=True,stdin=f)
    elapsed=time.perf_counter()-start
    rows=list(csv.DictReader(open(p)))
    ms=[float(r['ms']) for r in rows]
    if not rows:raise SystemExit('empty input')
    print('rep',i,'frames',len(ms),'wall_s',round(elapsed,4),'fps',round(len(ms)/elapsed,2),
          'core_ms P50/P95/P99/max',*(round(perc(ms,q),4) for q in (.5,.95,.99,1)),
          'over_20ms',sum(x>20 for x in ms),'max_zone_C',temps(),flush=True)
