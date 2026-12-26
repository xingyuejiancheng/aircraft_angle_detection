<!doctype html><html lang=zh><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>机坪实验室 · XT32</title>
<style>
*{box-sizing:border-box}body{margin:auto;background:#101c2c;color:#ecf5fc;font:15px/1.6 system-ui;max-width:1250px;padding:2vw}header,nav,footer{display:flex;align-items:center;gap:12px;flex-wrap:wrap}header{justify-content:space-between}small{letter-spacing:2px;color:#55d9d5}h1{font-size:clamp(20px,3vw,31px);margin:0 0 12px}button,select{background:#233952;color:white;border:1px solid #3d556f;border-radius:7px;padding:7px 12px;font:inherit;cursor:pointer}button:hover,.on{background:#09686e}canvas{display:block;width:100%;touch-action:none;cursor:grab;border-radius:12px;margin:14px 0}input{accent-color:#34c9ca;width:160px}b{color:#73e7da}p{color:#afc1d4}aside{padding:10px 15px;background:#20324a;border-radius:8px;margin:12px 0}footer{justify-content:space-between}table{border-collapse:collapse;width:100%;text-align:left}td,th{padding:9px;border-bottom:1px solid #35475b}
</style>
<header><div><small>APRON　/　04　　双雷达 · 几何仿真</small><h1>A320 量级客机 × 无杆牵引车</h1></div><div>禾赛 PandarXT-32　<b>10 Hz</b>　/　32 线</div></header>
<nav><button id=all>整机</button><button id=gear>起落架</button><button id=lift>抱轮机构</button><button id=above>俯视</button><select id=mode><option value=dual>双雷达</option><option value=one>单雷达</option><option value=loss>丢点 65%</option><option value=turn>转弯 12°/s</option><option value=block>障碍物</option><option value=bias>共同偏装 2°</option></select><button id=cloud>点云叠加</button><button id=only>仅点云</button><button id=solid>实体</button></nav>
<canvas width=1400 height=750 id=c></canvas>
<footer><nav>机身角 <input type=range min=-60 max=60 step=20 value=20 id=angle><b id=deg></b></nav>拖动旋转 · 滚轮缩放　<span id=info></span></footer>
<aside id=record></aside>
<nav><button id=save>导出 OBJ</button><button id=points>导出本帧 CSV</button><span>青色为左雷达，橙色为右雷达。点云叠加采用透视显示，可穿过实体。</span></nav>
<p>参考公开尺寸重建，非制造商 CAD。角度滑块为预设工况，不代表允许牵引范围。OBJ 为零角双对象，点云为所选角度第一组种子。转弯使用逐束相对旋转，不含整车动力学。</p>
<h2>每组 21 帧　/　绝对误差门槛 1.5°</h2><div id=stats></div>
<script>
/*MODEL*/
const data=/*RESULTS*/;
const $=s=>document.getElementById(s),canvas=$('c'),ctx=canvas.getContext('2d'),W=1400,H=750;
let yaw=.74,el=.43,scale=28,focus=[12,0,2],style=0,cloud=[],ticket=0;
function draw(){
 const a=+$('angle').value*rad,mode=$('mode').value,[X,Y,Z]=rot(focus,a)
 function project([x,y,z]){
  x-=X;y-=Y;z-=Z;let u=x*sin(yaw)+y*cos(yaw),v=x*cos(yaw)-y*sin(yaw);
  return [W*.5+u*scale,H*.5-scale*(v*sin(el)+z*cos(el)),z*sin(el)-v*cos(el)]
 }
 ctx.fillStyle=style==2?'#0d2236':'#bcc8d1';ctx.fillRect(0,0,W,H)
 function poly(p,col,stroke=0){
  ctx.beginPath();for(let q of p){let [x,y]=project(q);ctx.lineTo(x,y)}
  if(stroke){ctx.strokeStyle=col;ctx.lineWidth=stroke;ctx.stroke()}else{ctx.fillStyle=col;ctx.fill()}
 }
 for(let j=-60;j<=60;j+=5)for(let axis of [0,1])poly(axis?[[j,-70,0],[j,70,0]]:[[-70,j,0],[70,j,0]],style==2?'#254056':'#9dacb6',1)
 if(style!=2){
  for(let j of [-20,20])poly([[-55,j,0],[55,j,0]],'#f7f8ef',4)
  poly([[-60,0,0],[60,0,0]],'#f1bd3c',5)
  for(let x=-55;x<50;x+=3)poly([[x,-9,0],[x+1.5,-9,0]],'#f7f8ef',4)
  const faces=[...air.map(([u,v,w,k])=>[rot(u,a),rot(v,a),rot(w,a),k]),...truck,...(mode=='block'?cart:[])]
  for(let [u,v,w] of faces)poly([u,v,w].map(([x,y,z])=>[x+.4*z,y+.35*z,0]),'#8c9fae')
  let im=ctx.getImageData(0,0,W,H),pixels=im.data,depth=new Float32Array(W*H).fill(-Infinity)
  for(let [u,v,w,k] of faces){
   let n=cross(sub(v,u),sub(w,u)),b=.56+.51*abs(dot(n,[-.35,-.38,.85]))/(Math.hypot(...n)||1)
   let color=parseInt(k.slice(1),16),R=(color>>16)*b,G=((color>>8)&255)*b,B=(color&255)*b
   let [p,q,r]=[u,v,w].map(project).sort((a,b)=>a[1]-b[1])
   for(let j=max(0,Math.ceil(p[1]));j<min(H,r[1]);j++){
    let l=j<q[1]?p:q,h=j<q[1]?q:r,t=(j-l[1])/(h[1]-l[1]),s=(j-p[1])/(r[1]-p[1])
    let x=l[0]+(h[0]-l[0])*t,z=l[2]+(h[2]-l[2])*t,x2=p[0]+(r[0]-p[0])*s,z2=p[2]+(r[2]-p[2])*s
    for(let i=max(0,Math.ceil(min(x,x2)));i<min(W,max(x,x2));i++){
     let f=j*W+i,d=z+(i-x)/(x2-x)*(z2-z)
     if(d>depth[f]){depth[f]=d;pixels[4*f]=R;pixels[4*f+1]=G;pixels[4*f+2]=B}
    }
   }
  }
  ctx.putImageData(im,0,0)
 }
 if(style)for(let p of cloud){
  if(p[2]<.06&&style===1)continue
  let [x,y]=project(p);ctx.fillStyle=p[3]>0?'#06e6df':'#ff8944';ctx.fillRect(x,y,2,2)
 }
 ctx.fillStyle='#122a42';ctx.fillRect(22,21,320,48);ctx.fillStyle='white';ctx.font='bold 21px sans-serif';ctx.fillText('β  '+$('angle').value+'°     /     '+$('mode').selectedOptions[0].text,42,53)
}
function update(){
 let m=$('mode').value,a=+$('angle').value,row=data.find(r=>r[0]==m&&+r[1]==a)
 $('deg').textContent=a+'°';$('record').textContent='种子 '+row[2]+'　｜　首回波 '+row[3]+' 点　｜　候选 '+row[5]+'　｜　估计 '+(row[7]?Number(row[7]).toFixed(3)+'°　｜　误差 '+Number(row[8]).toFixed(3)+'°':'拒绝输出')
 let id=++ticket;cloud=[];draw();$('info').textContent='生成扫描…';$('points').disabled=true
 setTimeout(()=>{if(ticket!=id)return;cloud=scan(a,m,+row[2],true);$('info').textContent='扫描 '+cloud.length+' 点';$('points').disabled=false;draw()},60)
}
function view(y,e,s,p){yaw=y;el=e;scale=s;focus=p;draw()}
$('all').onclick=()=>view(.74,.43,28,[12,0,2]);$('gear').onclick=()=>view(.42,.09,83,[12.64,0,1.5]);$('above').onclick=()=>view(PI/2,PI/2,18,[12,0,0]);$('lift').onclick=()=>view(2.52,.21,133,[0,0,1.2])
$('mode').onchange=$('angle').oninput=update
for(let [id,n] of [['cloud',1],['only',2],['solid',0]])$(id).onclick=()=>{style=n;draw()}
canvas.onpointerdown=e=>canvas.setPointerCapture(e.pointerId)
canvas.onpointermove=e=>{if(e.buttons){yaw+=e.movementX*.008;el=min(PI/2,max(.02,el+.007*e.movementY));draw()}}
canvas.onwheel=e=>{e.preventDefault();scale=max(9,min(240,scale*Math.exp(-e.deltaY*.001)));draw()}
function download(name,text){let a=document.createElement('a');a.download=name;a.href=URL.createObjectURL(new Blob([text]));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)}
$('save').onclick=()=>download('assembly.obj',obj())
$('points').onclick=()=>download($('mode').value+'_'+$('angle').value+'.csv','x,y,z,side,t_s,channel\n'+cloud.map(p=>p.join(',')).join('\n'))
$('stats').innerHTML='<table><tr><th>工况</th><th>合格</th><th>超差</th><th>拒绝</th><th>最大有效误差</th></tr>'+[...$('mode').options].map(o=>{let g=data.filter(r=>r[0]==o.value),d=g.filter(r=>r[8]).map(r=>+r[8]),b=d.filter(v=>v>1.5).length;return '<tr>'+[o.text,d.length-b,b,g.length-d.length,d.length?max(...d).toFixed(3)+'°':'—'].map(x=>'<td>'+x+'</td>').join('')+'</tr>'}).join('')+'</table>'
update()
</script></html>
