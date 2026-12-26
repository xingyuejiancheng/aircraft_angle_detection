// Reuse precisely the XT study's triangle geometry. Separate the wheel fork and cradle.
const {air,truck}=require('../xt32/model'),fs=require('fs')
let data=[]
function emit(id,[a,b,c,color]){
 const rgb=parseInt(color.slice(1),16), refl=({'#202834':.09,'#163b50':.12,'#8ea3b5':.35,'#1767ae':.26})[color]||.6
 data.push([id,...a,...b,...c,rgb,refl].join(' '))
}
for(let t of air)emit(t.slice(0,3).every(([x,y,z])=>Math.abs(x)<.5&&Math.abs(y)<.6&&z<1.05)?2:0,t)
for(let t of truck){
 if(t[3]=='#05bfc5')continue
 emit(t.slice(0,3).every(([x,y,z])=>Math.abs(x)<1&&Math.abs(y)<.9&&z<1)?2:1,t)
}
function rod(a,b,r,k){
 const sub=(a,b)=>a.map((v,i)=>v-b[i]),unit=a=>a.map(x=>x/Math.hypot(...a))
 const v=unit(sub(a,b)),e=unit([v[1],-v[0],0]),h=[-v[2]*e[1],v[2]*e[0],v[0]*e[1]-v[1]*e[0]]
 function p(c,t){return c.map((v,j)=>v+r*(e[j]*Math.cos(t)+h[j]*Math.sin(t)))}
 for(let i=0;i<10;i++){
  const t=i*Math.PI/5,u=t+Math.PI/5
  emit(0,[p(a,t),p(b,t),p(b,u),k]);emit(0,[p(a,t),p(a,u),p(b,u),k])
 }
}
for(let s of [-1,1]){
 const y=3.795*s
 rod([12.64,y,1.98],[12.2,2.2*s,2.99],.072,'#8ea3b5')
 rod([12.73,y+.123*s,1.15],[12.73,y+.132*s,2.68],.022,'#202834')
 rod([12.64,y,1.83],[11.65,3.29*s,2.93],.046,'#8ea3b5')
}
fs.writeFileSync('mesh.txt',data.join('\n'))
