"""Discrete-event, store-and-forward switch model. No resend or flow control."""
import heapq,csv,math
import numpy as np
def burst(uplink,cam_rate,buf_kb,stagger_ms=0):
    # Ether/IP/UDP, GVSP, FCS, preamble and gap in bytes. Common clock, phase swept.
    lost=np.zeros((4,),int);peak=0;delays=[];end=-1;buffer=[]
    for frame in range(50):
        start=frame*.1
        events=[]
        for j in range(2):
            for k in range(250):
                t=start+k*.0004+((frame*41+j*37)%400)*1e-6
                events.append((t,j,1146))
            t=start+.035+stagger_ms*j/1000
            remaining=1440*1080
            while remaining:
                b=min(1464,remaining)
                t+=(b+74)*8/(cam_rate*1e6)
                events.append((t,j+2,b+74))
                remaining-=b
        for t,j,b in sorted(events):
            avail=max(0.,end-t)*uplink*1e6/8
            if avail+b>buf_kb*1024:
                lost[j]+=1;continue
            peak=max(peak,avail+b);end=max(end,t)+8*b/(uplink*1e6)
            delays.append(1000*(end-t))
    return [uplink,cam_rate,buf_kb,stagger_ms,*lost,round(peak/1024,2),round(np.percentile(delays,99),3)]
with open('network.csv','w') as f:
 w=csv.writer(f)
 w.writerow('uplink_Mbps camera_Mbps buffer_KiB offset_ms lost_L lost_R lost_camL lost_camR peak_KiB p99_ms'.split())
 for p in [(1000,1000,256),(1000,1000,2048),(1000,400,256),(1000,1000,256,15),(2500,1000,256)]:
    row=burst(*p);print(row);w.writerow(row)
