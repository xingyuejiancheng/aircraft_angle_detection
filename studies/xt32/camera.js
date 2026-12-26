// Pinhole screening of two reference points, not a vision estimator.
const {air,truck,tree,ray}=require('./model')
const A=tree(air.slice()),T=tree(truck.slice()),deg=Math.PI/180
function rot([x,y,z],a){return [x*Math.cos(a)-y*Math.sin(a),x*Math.sin(a)+y*Math.cos(a),z]}
console.log('angle,side,camera_yaw,u,v,in_frame,visible')
for(let a=-60;a<=60;a+=5)for(let side of [-1,1])for(let yaw of [-56,-54,-18,-14,14,18,54,56]){
 const o=[.99,Math.sign(yaw)*1.47,Math.abs(yaw)<=18?1.54:1.66]
 const d=rot([12.64,3.795*side,1.9],a*deg).map((x,i)=>x-o[i])
 const [x,y,z]=rot(d,-yaw*deg),f=6/.00345,u=720-f*y/x,v=540-f*z/x
 const inFrame=x>0&&u>=0&&u<1440&&v>=0&&v<1080
 const D=Math.hypot(...d),dir=d.map(q=>q/D)
 function cast(n,p,r){return ray(n,p,r,r.map(q=>1/(q||1e-15)),D)}
 const t=Math.min(cast(T,o,dir),cast(A,rot(o,-a*deg),rot(dir,-a*deg)))
 console.log([a,side,yaw,u.toFixed(1),v.toFixed(1),+inFrame,+(inFrame&&t>=D-.17)].join(','))
}
