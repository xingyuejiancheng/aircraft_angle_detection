"""Offline evidence viewer. Uses actual saved ROS frames without interpolation."""

from pathlib import Path
import json
import sys

root = Path(sys.argv[1])
report = json.loads((root / "frames.json").read_text())
overview = next(root.glob("overview-*.png"), None)
images = {int(f.stem.split("-")[1]) for f in root.glob("recognition-*.png")}
for row in report["rows"]:
    row["snapshot"] = row["ns"] in images
html = """<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>机坪联合仿真记录</title>
<style>
body{max-width:1280px;margin:2% auto;padding:0 3%;background:#091421;color:#d8e8f4;font:16px/1.65 sans-serif}
h1{font-size:28px}b,a{color:#69dacc}img{width:100%}section{display:grid;grid-template-columns:1fr 1fr;gap:14px}
canvas{width:100%;height:210px;background:#12263a}input{width:100%}button{background:#235270;color:white;padding:7px;border:none;margin:4px}
table{width:100%;text-align:left}td,th{padding:5px;border-bottom:1px solid #274561}
</style><h1>机坪联合仿真　<span id="status"></span></h1>
<div id="summary"></div>
<section><div>Gazebo 场景总览 · 单张参考帧<img src="OVERVIEW"></div><div>车载相机 · 机轮候选确认<img id="cam"></div></section>
<div id="values"></div><input type="range" id="slider" min="0" value="0">
<button id="play">播放 / 暂停</button><button id="raw">切换原图 / 识别</button>
<b>青色 · Gazebo 位姿真值</b>　<span style="color:#ffb655">橙色 · 相机确认的雷达角度</span>　灰带为干扰窗口，未确认帧留空
<canvas width="1200" height="230"></canvas>
<table><thead><tr><th>场景</th><th>总帧</th><th>雷达有效</th><th>相机确认</th><th>最大误差 °</th></tr></thead><tbody></tbody></table>
<p>按仿真时间戳抽取相机帧，拖动滑块查看。曲线保留所有被审查的点云帧。误差仅在真值配对偏差不超过 30 ms 且输出有效时计算。夹持舱遮挡需有实测隔板回波，且雷达与相机融合均明确拒绝。旧版车辆遮挡试验仍按原场景显示。</p>
<a href="frames.json">逐帧记录</a>　<a href="apron.sdf">场景几何</a>　<a href="SHA256SUMS">校验清单</a><pre id="details"></pre>
<script>
const data=DATA,rows=data.rows,shots=rows.filter(r=>r.snapshot),el=id=>document.getElementById(id);
const fmt=x=>x==null?'无效':x.toFixed(3),slider=el('slider'),canvas=document.querySelector('canvas'),g=canvas.getContext('2d');
el('status').textContent=data.passed?'内部检查通过':'内部检查未通过';
el('summary').textContent=(data.tow_config==='towbarless'?'无杆夹持　':data.tow_config==='towbar'?'有杆　':'')+'种子 '+data.seed+'　'+rows.length+' 帧　无遮挡 P95 '+fmt(data.clear_p95_deg)+'°　全场最大 '+fmt(data.max_error_deg)+'°　超过 1.5° 共 '+data.over_limit+' 帧';
el('details').textContent=JSON.stringify(data.checks,null,2);
for(const [k,v] of Object.entries({clear:'有杆测角',capture_bay:'无杆夹持',worker:'人员经过',van_edge:'车辆边缘',van_center:'车辆中央'})){
 const a=rows.filter(r=>r.scenario===k),err=a.map(r=>r.error).filter(x=>x!=null);
 const tr=document.querySelector('tbody').insertRow();
 for(const x of [v,a.length,a.filter(r=>r.raw!=null).length,a.filter(r=>r.fused!=null).length,err.length?fmt(Math.max(...err)):'—'])tr.insertCell().textContent=x
}
let original=false,timer;
slider.max=shots.length-1;
function show(){
 const r=shots[+slider.value];if(!r)return;
 el('cam').src=(original?'front-':'recognition-')+r.ns+'.png';
 el('values').textContent=(r.ns/1e9).toFixed(2)+' s　'+r.scenario+'　真值 '+fmt(r.truth)+'°　雷达 '+fmt(r.raw)+'°　确认 '+fmt(r.fused)+'°　绝对误差 '+fmt(r.error)+'°　时间差 '+r.dt_ms+' ms';
 g.clearRect(0,0,1200,230);
 rows.forEach((q,i)=>{const x=1190*i/rows.length+4;
 if(q.scenario!='clear'){g.fillStyle='#36445a';g.fillRect(x,0,5,230)}
 if(q===r){g.fillStyle='#ffffff';g.fillRect(x,0,1,230)}
 g.fillStyle='#69dacc';g.fillRect(x,112-q.truth*2.6,5,6);
 if(q.fused!=null){g.fillStyle='#ffb655';g.fillRect(x,114-q.fused*2.6,4,3)}
 })
}
slider.oninput=show;el('raw').onclick=()=>{original=!original;show()};
el('play').onclick=()=>{if(timer){clearInterval(timer);timer=null}else timer=setInterval(()=>{slider.value=(+slider.value+1)%shots.length;show()},500)};show();
</script></html>"""
(root / "index.html").write_text(
    html.replace("OVERVIEW", overview.name if overview else "").replace(
        "DATA", json.dumps(report)
    )
)
