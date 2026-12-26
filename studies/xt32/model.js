// metres. x aft, y left looking aft. Each mesh is in its own rigid frame.
const {sin,cos,PI,sqrt,min,max,abs}=Math, rad=PI/180;
let air=[],truck=[],cart=[],mesh=air;
function tri(a,b,c,color){mesh.push([a,b,c,color])}
function quad(a,b,c,d,k){tri(a,b,c,k);tri(a,c,d,k)}
function loft(rings,k){
 for(let j=1;j<rings.length;j++){
  let a=rings[j-1],b=rings[j];
  for(let i=0;i<a.length;i++){let l=(i+1)%a.length;quad(a[i],a[l],b[l],b[i],k)}
 }
 for(let a of [rings[0],rings.at(-1)])for(let j=2;j<a.length;j++)tri(a[0],a[j-1],a[j],k)
}
function tube(axis,x,y,z,r,len,k,n=16){
 loft([-1,1].map(s=>Array.from({length:n},(_,i)=>{
 let p=[x,y,z],a=i*2*PI/n;p[axis]+=s*len/2;p[(axis+1)%3]+=r*cos(a);p[(axis+2)%3]+=r*sin(a);return p})),k)
}
function box(x,y,z,l,w,h,k){
 loft([-1,1].map(s=>[[-1,-1],[-1,1],[1,1],[1,-1]].map(([u,v])=>[x+u*l/2,y+v*w/2,z+s*h/2])),k)
}
const white='#e0edf5',blue='#1767ae',navy='#153558',glass='#163b50',metal='#8ea3b5',tyre='#202834',gold='#ffa91d';
const sections=[[-5.07,.08,3.58],[-4.7,.72,3.62],[-3.7,1.32,3.8],[-2.3,1.77,4],[-.5,1.975,4.16],[21,1.975,4.16],[24,1.84,4.25],[27,1.37,4.57],[30,.65,5.05],[32.5,.18,5.4]];
loft(sections.map(([x,r,z])=>Array.from({length:32},(_,i)=>[x,r*cos(i*PI/16),z+r*sin(i*PI/16)])),white);
for(let s of [-1,1]){
 for(let x=.5;x<21;x+=.55)box(x,s*1.956,4.44,.26,.035,.32,glass)
 box(10.7,s*1.81,3.37,21,.09,.26,blue);
 quad([-4.14,s*.10,4.69],[-3.7,s*1.01,4.61],[-2.66,s*1.46,4.94],[-3.37,s*.14,5.29],glass)
 function foil(x,y,z,l,h){return [[x,y*s,z],[x+.25*l,y*s,z+h],[x+l,y*s,z],[x+.25*l,y*s,z-h]]}
 loft([foil(7,1,3.05,8,.56),foil(11,6,3.36,5,.34),foil(17,17.9,4.65,1.6,.09)],'#bacbd8')
 loft([foil(17,17.9,4.65,1.6,.09),foil(18,17.89,6.5,.65,.05)],blue)
 loft([foil(25.7,.35,5.1,5,.28),foil(29.8,6.2,5.8,1.8,.1)],white)
 let y=s*5.84;
 box(10.2,y,2.96,2.95,.42,1.06,metal);
 tube(0,9.05,y,1.87,1.23,3.6,blue,28);
 tube(0,7.27,y,1.87,1.235,.15,white,28);
 tube(0,7.18,y,1.87,1.09,.07,tyre,28);
 tube(0,7.13,y,1.87,.21,.09,metal);
 tube(0,11.14,y,1.87,.71,.66,navy);
 let g=s*3.795;
 tube(2,12.64,g,1.78,.13,2.5,metal);
 tube(2,12.64,g,2.49,.17,.63,white);
 tube(1,12.64,g,.57,.135,1.16,metal);
 for(let v of [-1,1]){
  tube(1,12.64,g+v*.455,.57,.57,.39,tyre,24)
  tube(1,12.64,g+v*.455,.57,.29,.41,metal)
 }
 tube(1,0,s*.25,.62,.36,.23,tyre,24)
 tube(1,0,s*.25,.62,.18,.24,metal)
}
tube(2,0,0,1.68,.11,2.12,metal)
loft([-.13,.13].map(y=>[[22,y,5.45],[28.9,y,11.76],[31,y,11.76],[30,y,5.02]]),blue)
mesh=truck
box(-3.87,0,.66,5.46,3.5,.72,gold)
box(-4.88,0,1.42,2.48,2.85,1.28,gold)
box(-4.88,0,1.64,2.5,2.89,.7,glass)
box(-4.88,0,2.1,2.61,3,.13,gold)
box(-6.52,0,.58,.16,3.42,.33,navy)
box(0,0,.18,1.62,1.43,.16,metal)
for(let s of [-1,1]){
 box(-.05,s*1.24,.65,2.6,1.02,.86,gold)
 box(-.1,s*.77,.53,1.6,.17,.59,navy)
 for(let x of [-5.07,-1.42]){
  let y=s*(x<-3?1.4325:1.5475)
  tube(1,x,y,.56,.56,.415,tyre,22);tube(1,x,y,.56,.31,.44,metal)
 }
 box(-6.601,s*1.23,.71,.025,.32,.17,white)
 box(-4.9,s*1.45,1.66,.088,.045,.8,gold)
 box(.99,s*1.47,1.18,.15,.15,.2,navy)
 tube(2,.99,s*1.47,1.34,.06,.12,'#05bfc5')
}
mesh=cart;box(6,1.8,1.18,1.72,2.55,2.36,'#e96940')
function rot(p,a){return [cos(a)*p[0]-sin(a)*p[1],sin(a)*p[0]+cos(a)*p[1],p[2]]}
function sub(a,b){return a.map((x,i)=>x-b[i])}
function cross(a,b){return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]}
function dot(a,b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]}
function tree(f){
 let l=[Infinity,Infinity,Infinity],h=l.map(x=>-x);
 for(let t of f)for(let j=0;j<3;j++)for(let k=0;k<3;k++){l[k]=min(l[k],t[j][k]);h[k]=max(h[k],t[j][k])}
 if(f.length<=6)return {l,h,f:f.map(([a,b,c])=>[a,sub(b,a),sub(c,a)])}
 let d=sub(h,l),k=d.indexOf(max(...d)),m=f.length>>1;
 const key=t=>t[0][k]+t[1][k]+t[2][k];f.sort((a,b)=>key(a)-key(b));
 return {l,h,a:tree(f.slice(0,m)),b:tree(f.slice(m))}
}
function ray(node,o,v,id,t){
 let lo=.05,hi=t
 for(let j=0;j<3;j++){
  let a=(node.l[j]-o[j])*id[j],b=(node.h[j]-o[j])*id[j]
  lo=max(lo,min(a,b));hi=min(hi,max(a,b));if(hi<lo)return t
 }
 if(!node.f)return ray(node.b,o,v,id,ray(node.a,o,v,id,t))
 for(let [a,b,c] of node.f){
  let p=cross(v,c),d=dot(b,p);if(abs(d)<1e-10)continue;
  let s=sub(o,a),u=dot(s,p)/d;if(u<0||u>1)continue
  let q=cross(s,b),w=dot(v,q)/d;if(w<0||u+w>1)continue
  let z=dot(c,q)/d;if(z>.05&&z<t)t=z
 }
 return t
}
const A=tree(air.slice()),T=tree(truck.filter(t=>t[3]!='#05bfc5')),C=tree(cart.slice())
function hit(n,o,v,t){return ray(n,o,v,v.map(x=>1/(x||1e-15)),t)}
function scan(angle,mode='dual',seed=1,full=false){
 function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
 let out=[]
 for(let sign of (mode=='one'?[1]:[1,-1])){
  let o=[.99,1.47*sign,1.34],phase=rand()*2*PI
  for(let i=0;i<2000;i++)for(let n=0;n<32;n++){
   let t=(50*i+1.512*n+.368)*1e-6,a=phase-20*PI*t,e=(15-n)*rad
   let v=[cos(a)*cos(e),sin(a)*cos(e),sin(e)]
   if(!full&&(v[0]<-.45||abs(e)>.15))continue
   let beta=(angle+(mode=='turn'?12*(t-.05):0))*rad
   let d=hit(T,o,v,v[2]<0?min(32,-o[2]/v[2]):32)
   if(mode=='block')d=hit(C,o,v,d)
   d=hit(A,rot(o,-beta),rot(v,-beta),d)
   if(d>=32||rand()<(mode=='loss'?.65:.05))continue
   d+=.02*sqrt(-2*Math.log(1-rand()))*cos(2*PI*rand())
   let r=rot(v,mode=='bias'?2*rad:0)
   out.push([o[0]+r[0]*d,o[1]+r[1]*d,o[2]+r[2]*d,sign,t,n+1])
  }
 }
 return out
}
function obj(){
 let lines=[],j=1
 for(let [name,m] of [['aircraft',air],['tractor',truck]]){
  lines.push('o '+name)
  for(let [a,b,c] of m){
   for(let p of [a,b,c])lines.push('v '+p.map(x=>x.toFixed(5)).join(' '))
   lines.push('f '+j+' '+(j+1)+' '+(j+2));j+=3
  }
 }
 return lines.join('\n')
}
if(typeof module!='undefined')module.exports={scan,obj,air,truck,ray,tree}
