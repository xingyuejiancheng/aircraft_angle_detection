"""No lateral slip at tractor rear axle and main gear midpoint. Distances in m."""
import numpy as np
from math import *
from pathlib import Path
def ramp(t,a,b):
    u=min(1,max(0,(t-a)/(b-a)))
    return u*u*(3-2*u)
def pulse(t,a,b,edge=.55):
    return ramp(t,a,a+edge)-ramp(t,b-edge,b)
def generate():
    x,y,psi,theta=0.,0.,0.,0.
    out=[]
    dt=.001
    for i in range(30001):
        t=i*dt
        speed=1.65*pulse(t,.2,14,1.6)-1.45*pulse(t,15,29.8,1.8)
        steer=radians(15.8*pulse(t,2,6)-22*pulse(t,6,12)-18*pulse(t,17,24)+22*pulse(t,24,28))
        yaw=-speed*tan(steer)/3.65
        nx=speed*cos(psi)-1.42*yaw*sin(psi)
        ny=speed*sin(psi)+1.42*yaw*cos(psi)
        omega=(nx*sin(theta)-ny*cos(theta))/12.64
        out.append([t,x,y,psi,theta,theta-psi,speed,yaw,omega,steer])
        x+=nx*dt
        y+=ny*dt
        psi+=yaw*dt
        theta+=omega*dt
    return np.array(out)
if __name__=='__main__':
    p=generate()
    np.savetxt('poses.txt',p,fmt='%.10g')
    print(np.round(np.degrees(p[::1000,5]),2))
    mx=p[:,1:3]+12.64*np.c_[np.cos(p[:,4]),np.sin(p[:,4])]
    err=np.diff(mx,axis=0)*1000
    assert np.max(abs((err*np.c_[-np.sin(p[:-1,4]),np.cos(p[:-1,4])]).sum(1)))<.001
