<!doctype html><html lang=zh><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>机坪观测站 · 双雷达与双相机</title>
<style>
*{box-sizing:border-box}body{background:#091625;color:#e3eff9;font:14px/1.5 system-ui;max-width:1480px;margin:auto;padding:16px 2.2vw}
h1{font-size:25px;margin:3px 0 8px}header,nav,.space,.cards,.row{display:flex;align-items:center;gap:10px;flex-wrap:wrap}header,.space{justify-content:space-between}
small{color:#77d9d3;letter-spacing:2px}button,select{color:#e8f1fa;background:#1b344b;font:inherit;padding:6px 12px;border-radius:6px;border:1px solid #355169;cursor:pointer}button:hover{background:#236470}section,article{border-radius:12px;background:#11263b;padding:12px;min-width:0}
.grid{display:grid;grid-template-columns:1.72fr 1fr;gap:12px;margin:10px 0}
canvas,img{width:100%;display:block;border-radius:6px}#c{cursor:grab;touch-action:none}#right{display:flex;flex-direction:column;gap:8px;justify-content:space-between}
.cards{margin:6px 0}.cards article{flex:1 0 140px;font-size:13px;color:#9bb1c5}.cards strong{display:block;font-size:21px;color:white;font-variant-numeric:tabular-nums}
input{flex:1;accent-color:#1ed3bf}#timeline{width:100%;cursor:pointer}p{color:#9db2c6;margin:6px 0}em{font-style:normal;color:#ffc070}#ruler{min-width:85px}a{color:#60dbd1}
@media(max-width:780px){.grid{grid-template-columns:1fr}body{padding:10px}h1{font-size:20px}}
</style>
<header><div><small>APRON　05　 /　 离线试验回放</small><h1>双雷达与双相机 · 连续牵引</h1></div><nav><select id=sc></select><button id=fail>下一个拒绝或超差</button></nav></header>
<div class=cards id=cards></div>
<div class=grid><section>
<div class=space><nav><button id=overview>整机</button><button id=up>俯视</button><button id=closeup>轮架</button><button id=tog>叠加回波</button></nav><small id=optic></small></div>
<p></p><canvas id=c width=1140 height=590></canvas>
<div class=space><span>拖动旋转 · 滚轮缩放</span><span id=pos></span></div>
</section><section id=right>
<div class=space><span>左右相机 · 灰度投影</span><small id=sample></small></div>
<img id=stereo>
<div class=space><span>俯视点云 · 车体系</span><span style="color:#57e1d4">左机　<em>右机</em></span></div>
<canvas id=map width=670 height=260></canvas>
</section></div>
<section>
<div class=space><strong>β　机身相对车体 / °</strong><span style="color:#a7bcdc">白线 真值　<span style="color:#34dcc5">青点 双侧复核</span>　<em>橙条 拒绝</em>　<span style="color:#ff757c">红条 超差</span></span></div>
<canvas id=timeline width=1330 height=115></canvas>
<div class=row><button id=play>▶ 播放</button><button id=back>−</button><input id=slider min=0 value=0 type=range><button id=next>＋</button><b id=ruler></b></div>
</section>
<p id=desc></p><p>主画面按 10 Hz 位姿显示，图像和稀疏点云取最近的前一帧 2 Hz 样本，标记采样时间。车体视图省略小幅俯仰与结构扰动。数据为几何仿真，双侧复核不等于安全放行。</p>
<script>
/*SIM_DATA*/
const $=x=>document.getElementById(x),canvas=$('c'),ctx=canvas.getContext('2d'),W=1140,H=590
let yaw=.83,el=.52,scale=23,focus=[12,0,2],cloud=[],style=0,index=0,rows=[],set,run=null,frame,prevSample=-1
const legend={CHECKED:'双侧复核',DISAGREE:'图像冲突',NO_PAIR:'配对失败',UNVERIFIED:'复核不足',NO_CAMERA:'相机离线',UNLOCKED:'锁止异常',FROZEN:'时间冻结',UNSYNCED:'不同步',ONE_LIDAR:'单机降级',NO_LIDAR:'雷达掉线'}
function offset(v,cart=false){let p=rot(v,frame[7]);return [p[0]+frame[5],p[1]+frame[6],p[2]]}
function draw(){
 let a=frame[0]*rad,mode=set.cross&&index>=80&&index<140?'block':'clear'
 let [X,Y,Z]=offset(rot(focus,a))
/*PROJECT*/
 const faces=groups.flatMap((g,id)=>g.map(([u,v,w,k])=>[...[u,v,w].map(p=>offset(rot(p,id===0?a:id===2?frame[8]*rad:0))),k]))
 if(mode==='block')for(let [u,v,w,k] of cart)faces.push([...[u,v,w].map(([x,y,z])=>offset([x,y-1.8+1.6*(index*.1+.05-11),z])),k])
/*RENDER*/
}
function chart(){
 let c=$('timeline').getContext('2d'),x=i=>42+1275*i/(rows.length-1),y=a=>56-.86*a
 c.clearRect(0,0,1330,115);c.font='14px system-ui'
 for(let t of [-50,0,50]){line(c,[39,y(t)],[1329,y(t)],'#355169');c.fillStyle='#aec1d4';c.fillText(t+'°',1,y(t)+4)}
 rows.forEach(([a,b,v],i)=>{
  if(i)line(c,[x(i-1),y(rows[i-1][0])],[x(i),y(a)],'#d6e1ef',2)
  let bad=v!=null&&abs(v-a)>1.5
  if(v!=null){c.fillStyle=bad?'#ff5959':'#26e6c7';c.fillRect(x(i)-1,y(v)-2,3,4)}
  if(v==null||bad){c.fillStyle=bad?'#ff535b':'#efae55';c.fillRect(x(i)-1,105,1280/(rows.length-1),7)}
 })
 line(c,[x(index),1],[x(index),114],'white',2)
}
function line(c,a,b,col,w=1){c.beginPath();c.moveTo(...a);c.lineTo(...b);c.strokeStyle=col;c.lineWidth=w;c.stroke()}
function sample(){
 let i=Math.floor(index/5)
 if(i===prevSample)return
 prevSample=i;let [pic,buf]=set.media[i]
 $('stereo').src='data:image/webp;base64,'+pic
 $('sample').textContent=(i*.5+.05).toFixed(2)+' s'
 let arr=new Int16Array(Uint8Array.from(atob(buf),v=>v.charCodeAt(0)).buffer)
 cloud=[];let c=$('map').getContext('2d')
 c.fillStyle='#081724';c.fillRect(0,0,670,260)
 for(let k=-15;k<=15;k+=5)line(c,[335+k*15,0],[335+k*15,260],'#20394e')
 for(let k=0;k<=20;k+=5){line(c,[0,248-k*12],[670,248-k*12],'#20394e');c.fillStyle='#a7bbd1';c.fillText(k+' m',5,246-k*12)}
 for(let j=0;j<arr.length;j+=4){
  let x=arr[j]/1000,y=arr[j+1]/1000,z=arr[j+2]/1000,s=arr[j+3]
  cloud.push([...offset([x,y,z]),s]);c.fillStyle=s>0?'#35e8d6':'#ffa848';c.fillRect(335-y*15,248-x*12,2,2)
 }
 let b=rows[i*5][1]
 if(b!=null)for(let y of [-3.795,3.795]){let [u,v]=rot([12.64,y,0],b*rad);c.beginPath();c.arc(335-v*15,248-u*12,9,0,7);c.strokeStyle='white';c.lineWidth=1.25;c.stroke()}
}
function show(i){
 index=min(rows.length-1,max(0,i));frame=rows[index];let [a,b,v,state,n,x,y,psi,g,speed,delta]=frame,bad=v!=null&&abs(v-a)>1.5
 $('cards').innerHTML=[['仿真真值',a.toFixed(2)+'°'],['雷达 β',b==null?'—':b.toFixed(2)+'°'],['双侧复核 β',v==null?'—':v.toFixed(2)+'°'],['估算轮架 δ',delta==null?'—':delta.toFixed(2)+'°'],['状态',bad?'超差仍通过':legend[state]],['回波数',n.toLocaleString()]].map(([k,w],j)=>'<article>'+k+'<strong style="color:'+(j==4?(bad?'#ff777d':v==null?'#f9b864':'#35d9c4'):'white')+'">'+w+'</strong></article>').join('')
 $('slider').value=i;$('ruler').textContent=(index/10+.05).toFixed(2)+' s / '+rows.length/10+' s'
 $('pos').textContent='车速 '+speed.toFixed(2)+' m/s　轴心 ('+x.toFixed(1)+', '+y.toFixed(1)+') m'
 sample();draw();chart()
}
function stop(){clearInterval(run);run=null;$('play').textContent='▶ 播放'}
function choose(k){stop();$('sc').value=k;set=sets[k];rows=set.rows;prevSample=-1;$('slider').max=rows.length-1;$('desc').textContent=set.notes;$('optic').textContent=set.optic;show(0)}
for(let [k,v] of Object.entries(sets))$('sc').add(new Option(v.label,k))
$('sc').onchange=e=>choose(e.target.value)
$('play').onclick=()=>{if(run){stop();return}if(index==rows.length-1)show(0);$('play').textContent='暂停';run=setInterval(()=>{if(index==rows.length-1)stop();else show(index+1)},100)}
$('slider').oninput=e=>{stop();show(+e.target.value)}
$('timeline').onclick=e=>{stop();show(Math.round((e.offsetX/$('timeline').clientWidth*1330-42)/1275*(rows.length-1)))}
$('next').onclick=()=>show(index+1);$('back').onclick=()=>show(index-1)
$('fail').onclick=()=>{stop();for(let j=1;j<=rows.length;j++){let i=(index+j)%rows.length,t=rows[i];if(t[2]==null||abs(t[2]-t[0])>1.5){show(i);return}}$('desc').textContent='这段没有拒绝或超差帧。'}
$('overview').onclick=()=>{yaw=.83;el=.52;scale=23;focus=[12,0,2];draw()}
$('up').onclick=()=>{yaw=PI/2;el=PI/2;scale=14;focus=[12,0,0];draw()}
$('closeup').onclick=()=>{yaw=.24;el=.14;scale=69;focus=[12.6,0,1.5];draw()}
$('tog').onclick=()=>{style=1-style;draw()}
canvas.onpointerdown=e=>canvas.setPointerCapture(e.pointerId)
canvas.onpointermove=e=>{if(e.buttons){yaw+=e.movementX*.009;el=min(PI/2,max(.05,el+e.movementY*.008));draw()}}
canvas.onwheel=e=>{e.preventDefault();scale=max(10,min(120,scale*Math.exp(-e.deltaY*.001)));draw()}
choose('holdout');show(85)
</script></html>
