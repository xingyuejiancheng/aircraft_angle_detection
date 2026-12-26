import csv
s=list(csv.DictReader(open('summary.csv')))
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 990 500" font-family="sans-serif" font-size="17"><rect width="990" height="500" fill="#102638"/>']
def txt(x,y,t,size=17,col='#eff9ff'):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{col}">{t}</text>')
txt(32,43,'主起落架定位  /  留出角度复测',26)
txt(32,79,'每格 45 帧      青色 误差 ≤ 1.5°      橙色 超差      灰色 拒绝输出',16,'#a1cadc')
txt(225,121,'低点率 · 中位');txt(610,121,'高密度 · 低位')
for i,(case,name) in enumerate(zip('clear thin drop outage block bias bar'.split(),'清晰 细支柱 丢点65% 单雷达失效 单侧遮挡 共同偏装2° 有杆简化'.split())):
    y=148+i*45
    txt(32,y+17,name)
    for j,r in enumerate([r for r in s if r['case']==case and r['phase']=='test']):
        x=225+j*385
        n,b=map(int,(r['outputs'],r['bad']))
        for k,col in enumerate(['#26c5b1']*(n-b)+['#ff835a']*b+['#526475']*(45-n)):
            svg.append(f'<rect x="{x+k*6}" y="{y}" width="5" height="22" fill="{col}"/>')
        txt(x+278,y+17,f'{n-b}/{b}/{45-n}',15)
txt(32,480,'数值依次为 合格 / 超差 / 拒绝。仿真使用均匀角采样，不能推断实车通过率。',15,'#a1cadc')
open('results.svg','w').write(''.join(svg)+'</svg>')
