"""Standalone HTML report, no CDN or browser server required."""
from html import escape
import json


def number(value):
    return "—" if value is None else f"{value:.3f}"


def chart(frames):
    points = []
    for i, f in enumerate(frames, 1):
        x = (i - 0.5) * 960 / len(frames)
        truth, estimate = f["truth"], f["estimate"]
        label = escape(f'{i} {f["scenario"]} 真值 {number(truth)}° 估计 {number(estimate)}°')
        if truth is not None:
            points.append(f'<circle cx="{x}" cy="{100-truth}" r="4" fill="#15569d"/>')
        if estimate is None:
            points.append(f'<rect x="{x-2}" width="4" height="200" fill="#d7dfe8"/>')
        else:
            points.append(f'<circle cx="{x}" cy="{100-estimate}" r="2.5" fill="#ff9524"/>')
        points.append(f'<rect x="{x-3}" width="6" height="200" fill="transparent"><title>{label}</title></rect>')
    return ('<svg viewBox="0 0 960 200"><path d="M0 100H960" stroke="#789"/>'
            + "".join(points) + "</svg>")


def render(results, name):
    parts = ['''<!doctype html><html lang="zh"><meta charset="utf-8"><title>牵引车仿真验收</title>
<style>body{max-width:1050px;margin:auto;padding:3%;font:16px/1.65 sans-serif;color:#17324d}
table,svg{width:100%;background:#f4f8fb}td,th{text-align:right;padding:5px}
td:first-child,th:first-child{text-align:left}tr:hover{background:#daeef9}
h2{border-top:2px solid;padding-top:18px}a{color:#15569d}pre{white-space:pre-wrap;overflow-wrap:anywhere}
.good{color:#05735d}.bad{color:#be3320}</style><h1>牵引车感知 · 仿真验收</h1>''',
             escape(name), "<p>横轴按帧序排列，中心线为 0°，上正下负。蓝点是真值，橙点是估计值，灰条表示无有效角。悬停查看帧值。误差与耗时分别以度和毫秒计。</p>"]
    for suite, title in zip(("dynamic", "stress", "gazebo"), ("动态与故障", "边界扫描", "Gazebo 静态 20°")):
        r = results[suite]
        status = '<span class="good">通过</span>' if r["passed"] else '<span class="bad">失败</span>'
        parts.append(f'<h2>{title} · {status}</h2><a href="{suite}.json">逐帧 JSON</a>　<a href="{suite}.log">ROS 日志</a>')
        if "error" in r:
            parts.append("<pre>" + escape(r["error"]) + "</pre>")
            continue
        frames = r["frames"]
        valid = sum(f["estimate"] is not None for f in frames)
        parts.append(f'<p>有效角 {valid} / {len(frames)} 帧</p>' + chart(frames))
        if "scenarios" in r:
            parts.append("<table><tr><th>场景</th><th>有效 / 总数</th><th>缺失</th><th>P95 误差</th><th>最大误差</th><th>P95 耗时</th><th>告警错误</th></tr>")
            for key, m in r["scenarios"].items():
                cells = [escape(key), f'{m["valid"]} / {m["frames"]}', str(m["missing"]),
                         number(m["p95_error_deg"]), number(m["max_error_deg"]),
                         number(m["p95_processing_ms"]), str(m["alarm_errors"])]
                parts.append("<tr><td>" + "</td><td>".join(cells) + "</td></tr>")
            parts.append("</table>")
        else:
            parts.append(f'<p>最大误差 {number(r["max_abs_error_deg"])}°</p>')
        for fault, info in r.get("faults", {}).items():
            if info:
                parts.append(f'<p>{escape(fault)} 距最后源时间 {info["last_source_to_stale_ms"]} ms 进入 STALE</p>')
        details = {k: v for k, v in r.items() if k not in ("frames", "scenarios")}
        parts.append("<details><summary>判定明细与镜像摘要</summary><pre>" +
                     escape(json.dumps(details, indent=2)) + "</pre></details>")
    return "".join(parts) + "</html>"
