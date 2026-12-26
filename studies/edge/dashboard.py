from pathlib import Path
from score import data
import numpy as np,io,base64,json,math
from PIL import Image
def get(path):return Path(path).read_text()
def enc(b):return base64.b64encode(b).decode()
names={'holdout':'04  移动车辆遮挡 · 4 mm','normal':'01  参考安装 · 6 mm','wide':'02  外偏 22° · 4 mm','revised':'03  调整机位 · 4 mm','stress':'05  移动车辆遮挡 · 6 mm','challenge':'06  换轨迹与支柱尺寸','fault':'07  故障注入','night':'08  低照度和眩光','wet':'09  回波衰减与杂点','shared':'10  共模偏航 2°','low_night':'11  降低视觉阈值'}
for m in ['shared','fault','night','wet']:
 if Path('alt_'+m+'.csv').exists() and len(get('alt_'+m+'.csv').splitlines())==len(get(m+'.csv').splitlines()):
    names['alt_'+m]='4 mm · '+names[m][4:]
names['extra']='12  2.8 mm 探索对照'
sets={}
for name,label in names.items():
 rows=data(name)
 lens=4 if name in ['holdout','challenge','wide','revised'] or name.startswith('alt_') else 6
 mount=14 if lens==6 else (22 if name=='wide' else 23)
 if name=='extra':lens,mount=2.8,32
 media=[];logs=[]
 def fmt(x):return round(float(x),5) if math.isfinite(float(x)) else None
 for i,r in enumerate(rows):
    logs.append([fmt(r['truth']),fmt(r['estimate']),fmt(r['checked']),r['state'],int(r['pts']),fmt(r['x']),fmt(r['y']),fmt(r['psi']),fmt(r['encoder'])+(6 if r['state']=='UNLOCKED' else 0),fmt(r['v']),fmt(r['delta'])])
    if i%5:continue
    path=Path('samples')/name/str(i)
    im=Image.open(path.with_suffix('.pgm'))
    if r['cams']=='0':im=Image.new('L',im.size)
    buf=io.BytesIO()
    im.resize((560,210)).save(buf,format='WEBP',quality=57)
    pts=np.fromfile(path.with_suffix('.pts'),'<i2').reshape(-1,4)
    media.append([enc(buf.getvalue()),enc(pts.tobytes())])
 n=sum(z[2] is not None for z in logs)
 bad=sum(z[2] is not None and abs(z[2]-z[0])>1.5 for z in logs)
 sets[name]=dict(label=label,rows=logs,media=media,cross=name in ['stress','challenge','holdout','extra'],optic=f'{lens} mm · ±{mount}°',notes=f'{n}/{len(rows)} 帧通过双侧图像复核，其中 {bad} 帧误差超过 1.5°。这里展示加车身基准检查之前的结果。')
groups=[[],[],[]]
for line in get('mesh.txt').splitlines():
 a=list(map(float,line.split()))
 groups[int(a[0])].append([a[1:4],a[4:7],a[7:10],'#%06x'%int(a[10])])
js=get('../xt32/model.js').split('function tree(')[0]
s=get('../xt32/view.tpl')
proj=s[s.index(' function project'):s.index(' const faces=')]
paint=s[s.index('  for(let [u,v,w] of faces)'):s.index(" ctx.fillStyle='#122a42'")]
payload=js+'\nconst groups='+json.dumps(groups,separators=(',',':'))+',sets='+json.dumps(sets,separators=(',',':'),ensure_ascii=False)
Path('replay.html').write_text(get('display.tpl').replace('/*PROJECT*/',proj).replace('/*RENDER*/',paint).replace('/*SIM_DATA*/',payload))
