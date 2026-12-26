const {scan,obj}=require('./model'),fs=require('fs');
fs.writeFileSync('assembly.obj',obj())
for(let mode of ['one','dual','loss','turn','block','bias']){
 for(let angle of [-60,-40,-20,0,20,40,60])for(let rep=0;rep<3;rep++){
  let seed=1000+angle*5+rep
  let xyz=scan(angle,mode,seed,true)
  let p=xyz.filter(p=>p[2]>1.22&&p[2]<2.48&&Math.hypot(p[0],p[1])>5)
  console.log(JSON.stringify([mode,angle,seed,xyz.length,p.map(p=>p.slice(0,3))]))
 }
}
