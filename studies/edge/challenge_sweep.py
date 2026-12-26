from path import generate
import numpy as np,csv
angles=np.loadtxt('challenge/poses.txt')[50::100,5]
rows=[]
for lens in [6,4,3.6,3.2,2.8]:
 for mount in range(10,33):
    u=[]
    for g in [-1,1]:
        x=12.64*np.cos(angles)-3.795*g*np.sin(angles)-.99
        y=12.64*np.sin(angles)+3.795*g*np.cos(angles)
        u.append(np.min([np.abs(lens/.00345*np.tan(np.arctan2(y-c*1.47,x)-np.radians(mount*c))) for c in [-1,1]],axis=0))
    worst=np.max(u,axis=0)
    rows.append([lens,mount,int((worst<620).sum()),int((worst<680).sum()),round(720-worst.max(),2)])
with open('challenge_sweep.csv','w') as f:
    w=csv.writer(f);w.writerow('mm yaw both_margin100 both_margin40 min_margin'.split());w.writerows(rows)
for l in [4,3.6,3.2,2.8]:print(sorted([i for i in rows if i[0]==l],key=lambda r:(-r[3],-r[4]))[:4])
