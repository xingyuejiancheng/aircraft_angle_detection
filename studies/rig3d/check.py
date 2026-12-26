import numpy as np
from study import cast, estimate, rot, L, W, scan, world, mounts

def test():
    rays=np.array([[1.,0,0],[0,1,0],[0,0,1]])
    origin=np.zeros(3)
    d=np.empty(3)
    for shape in range(4):
        scene=np.array([[8,0,0,2,2,2,0,0],[4,0,0,2,2,2,0,shape]],float)
        cast(3,rays,origin,2,scene,d)
        assert np.allclose(d,[3,32,32])
    for a in (-75,0,55):
        pts=[]
        for y in (-W/2,W/2):
            for t in np.linspace(2,4,10):
                xy=rot(a)@[L+.13*np.cos(t),y+.13*np.sin(t)]
                pts.append([*xy,1.3+(t-2)*.5])
        pts=np.array(pts)
        assert abs(estimate(pts[::-1])[0]-a)<.05
        assert estimate(pts[:10])[0] is None
    assert estimate(np.empty((0,3)))[0] is None
    cloud=scan(world(20,'clear',0),mounts['mid'],'dense',np.random.default_rng(17),'clear')
    assert abs(estimate(cloud)[0]-20)<.15
    print('geometry checks OK')
if __name__=='__main__':test()
