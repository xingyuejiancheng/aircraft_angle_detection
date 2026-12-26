"""Run from this directory. Estimator sees unlabelled XYZ only."""
import ctypes as ct, csv, json, math, itertools
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components

cast = ct.CDLL('./trace.so').cast
ptr = np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')
cast.argtypes = [ct.c_int,ptr,ptr,ct.c_int,ptr,ptr]
cast.restype = None
L,W = 12.64,7.59
mounts = {'low':(.68,.92,.68),'mid':(.84,1.22,1.13),'high':(.40,1.12,1.87)}
def rot(a):
    a=np.radians(a)
    return np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])

def world(angle,case,step):
    # x,y,z,dx,dy,dz,yaw_rad,shape,material
    items=[]
    bar=case=='bar'
    def add(x,y,z,w,d,h,t,name,air=True):
        if air:
            x,y=rot(angle)@[x,y]+[4 if bar else 0,0]
        items.append([x,y,z,w,d,h,math.radians(angle if air else 0),t,name])
    add(-2,0,.45,3,2.7,.9,0,'tug',False)
    add(-2.4,0,1.35,1.65,2.3,1.05,0,'cab',False)
    if bar:
        add(2,0,.32,4,.13,.13,3,'tug',False)
    else:
        add(0,0,.13,1.3,1.4,.26,0,'tug',False)
        for side in (-1,1):
            add(0,.72*side,.45,1.22,.18,.9,0,'tug',False)
    add(14,0,4,34,3.8,3.8,3,'body')
    add(13,0,3.16,4,34,.46,0,'wing')
    add(0,0,1.56,.2,.2,2.1,1,'leg')
    for y in ([0] if case=='single' else [-.25,.25]):
        add(0,y,.36 if bar else .62,.72,.2,.72,2,'wheel')
    for side in (-1,1):
        add(9,side*5.9,1.82,3.5,2.36,2.36,3,'engine')
        y=side*(W/2+(.5 if case=='wrong' else 0))
        dia=.26 if case!='thin' else .16
        add(L,y,1.75,dia,dia,2.5,1,'leg')
        for x in ([-.65,.65] if case=='bogie' else [0]):
            for off in (-.44,.44):
                add(L+x,y+off,.58,1.16,.36,1.16,2,'wheel')
        if case=='clutter':
            add(10,side*3,1.3,.27,.27,2.6,1,'cart',False)
    if case in ['block','motion']:
        add(6,1.8 if case=='block' else step*.19-5,1.3,1.6,2.5,2.6,0,'cart',case=='block')
    add(0,0,-.1,90,90,.2,0,'ground',False)
    return items

def scan(items,pose,mode,rng,case):
    scene=np.array([s[:8] for s in items])
    clouds=[]
    for sign in [-1,1]:
        if case=='lost' or (sign==1 and case=='outage'):continue
        o=np.array(pose)*[1,sign,1]
        if mode=='dense':
            az,el=np.meshgrid((np.arange(-683,684)+rng.random())*360/2048,
                              np.linspace(-22.5,22.5,128))
        else:
            az,el=rng.uniform(-180,180,20000),rng.uniform(-7,52,20000)
        keep=(el>=-7)&(el<=11)&(abs(az)<=120)
        a,b=np.radians(az[keep]),np.radians(el[keep])
        v=np.column_stack([np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),np.sin(b)])
        dist=np.empty(len(a))
        cast(len(a),v,o,len(scene),scene,dist)
        mask=(dist>.2)&(dist<31.99)&(rng.random(len(a))>(.65 if case=='drop' else .05))
        xyz=v[mask]*(dist[mask]+rng.normal(0,.02,mask.sum()))[:,None]
        if case=='bias':xyz[:,:2]=xyz[:,:2]@rot(2).T
        clouds.append(xyz+o)
    return np.vstack(clouds) if clouds else np.empty((0,3))

def estimate(xyz,bar=False):
    # height slice above tires. Disconnected partial cylinders -> centre estimates.
    p=xyz[(xyz[:,2]>1.22)&(xyz[:,2]<2.48)&(np.linalg.norm(xyz[:,:2],axis=1)>5)]
    if len(p)<8:return None,[], 'few'
    tree=cKDTree(p[:,:2])
    graph=tree.sparse_distance_matrix(tree,.105,output_type='coo_matrix')
    n,labels=connected_components(graph,directed=False)
    centers=[]
    for i in np.flatnonzero(np.bincount(labels)>=4):
        q=p[labels==i]
        if np.ptp(q[:,2])<.38 or np.ptp(q[:,:2],axis=0).max()>.36:continue
        m=q[:,:2].mean(0)
        c=m+.10*m/np.linalg.norm(m)
        for _ in range(4):
            delta=c-q[:,:2]
            d=np.maximum(1e-6,np.linalg.norm(delta,axis=1))
            c-=np.linalg.lstsq(delta/d[:,None],d-.13,rcond=None)[0]
        if np.linalg.norm(c-m)<.17 and np.sqrt(np.mean((np.linalg.norm(c-q[:,:2],axis=1)-.13)**2))<.045:
            centers.append(c)
    fits=[]
    for a,b in itertools.permutations(centers,2):
        dx,dy=b-a
        if abs(np.hypot(dx,dy)-W)>.22:continue
        yaw=math.degrees(math.atan2(-dx,dy))
        if abs(yaw)>85:continue
        mid=(a+b)/2
        if not bar:
            if np.linalg.norm(mid-rot(yaw)[:,0]*L)>.32:continue
            yaw=math.degrees(math.atan2(mid[1],mid[0]))
        fits.append(yaw)
    if not fits:return None,centers,'geometry'
    if np.ptp(fits)>1:return None,centers,'ambiguous'
    return float(np.median(fits)),centers,'accepted'

def run():
    rows=[]
    def trial(phase,mode,mount,case,angle,seed,step=0):
        items=world(angle,case,step)
        cloud=scan(items,mounts[mount],mode,np.random.default_rng(seed),case)
        value,centers,state=estimate(cloud,case=='bar')
        err=None if value is None else abs(value-angle)
        rows.append([phase,mode,mount,case,angle,seed,step,len(cloud),len(centers),state,value,err])
    def rank(group):
        e=[r[-1] for r in group if r[-1] is not None]
        return sum(x>1.5 for x in e),-sum(x<=1.5 for x in e),float(np.percentile(e,95)) if e else 999
    for mode in ['budget','dense']:
        scores={}
        for mount in mounts:
            for a in range(-75,76,15):
                for rep in range(3):trial('screen',mode,mount,'clear',a,3000+a*3+rep)
            scores[mount]=rank(rows[-33:])
        print(mode,scores,flush=True)
        best=min(scores,key=scores.get)
        for case in 'clear single bogie clutter block wrong thin drop bias outage lost bar'.split():
            for a in range(-70,71,10):
                for rep in range(3):trial('test',mode,best,case,a,8000+a*3+rep)
        for i in range(61):
            trial('series',mode,best,'motion',round(48*math.sin(i*math.pi/30),4),9100+i,i)
    with open('frames.csv','w') as f:
        writer=csv.writer(f)
        writer.writerow('phase mode mount case truth seed step points candidates status estimate error'.split())
        writer.writerows(rows)
if __name__=='__main__':run()
