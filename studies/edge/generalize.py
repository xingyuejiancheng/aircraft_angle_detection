"""Independent path, strut and mount perturbations. Generate a separate experiment directory."""
from pathlib import Path
import numpy as np,math,sys
from path import pulse
d=Path('challenge')
d.mkdir(exist_ok=True)
x=y=psi=theta=0.
poses=[]
for i in range(30001):
 t=i/1000
 v=-1.78*pulse(t,.15,16.,1.35)+1.24*pulse(t,17.,29.,1.)
 steer=math.radians(-24*pulse(t,1,7)+23*pulse(t,8,15)+23*pulse(t,18,25)-10*pulse(t,25.5,27))
 w=-v*math.tan(steer)/3.65
 nx=v*math.cos(psi)-1.42*w*math.sin(psi)
 ny=v*math.sin(psi)+1.42*w*math.cos(psi)
 wa=(nx*math.sin(theta)-ny*math.cos(theta))/12.68
 poses.append([t,x,y,psi,theta,theta-psi,v,w,wa,steer])
 x+=nx*.001;y+=ny*.001;psi+=w*.001;theta+=wa*.001
np.savetxt(d/'poses.txt',poses,fmt='%.10g')
print('beta',np.degrees(np.array(poses)[::1000,5]).round(1))
# Offset both main assemblies 4 cm aft, change track 6 cm, strut radius -12%.
m=np.loadtxt('mesh.txt')
v=m[:,1:10].reshape(-1,3,3)
for s in [-1,1]:
 sel=(m[:,0]==0)&(abs(v[:,:,0]-12.64).max(1)<1.1)&(abs(v[:,:,1]-3.795*s).max(1)<1.7)&(v[:,:,2].min(1)<2.9)
 strut=sel&(abs(v[:,:,0]-12.64).max(1)<.18)&(abs(v[:,:,1]-3.795*s).max(1)<.18)
 v[strut,:,:2]=(v[strut,:,:2]-[12.64,3.795*s])*.88+[12.64,3.795*s]
 v[sel,:,:2]+=[.04,.03*s]
np.savetxt(d/'mesh.txt',m,fmt=['%d']+['%.9g']*9+['%d','%.5g'])
