"""把 APRE 仿真结果渲染成零外部依赖的单文件 HTML。"""

from __future__ import annotations

import html
import math
from typing import Dict, List, Optional, Sequence

from apre_sim import DISTRIBUTION_NAMES


COLORS = {
    "blue": "#2563eb",
    "red": "#dc2626",
    "green": "#16a34a",
    "amber": "#d97706",
    "gray": "#64748b",
    "purple": "#7c3aed",
}


def pct(x: float, digits: int = 1) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    return f"{100 * x:.{digits}f}%"


def num(x: float, digits: int = 3) -> str:
    if x is None:
        return "—"
    if abs(x) >= 1000:
        return f"{x:.0f}"
    return f"{x:.{digits}f}"


def _nice_ticks(lo: float, hi: float, count: int = 5) -> List[float]:
    if hi <= lo:
        hi = lo + 1.0
    step = (hi - lo) / count
    mag = 10 ** math.floor(math.log10(step))
    norm = step / mag
    if norm < 1.5:
        step = 1 * mag
    elif norm < 3:
        step = 2 * mag
    elif norm < 7:
        step = 5 * mag
    else:
        step = 10 * mag
    start = math.ceil(lo / step) * step
    ticks = []
    v = start
    while v <= hi + step * 0.01:
        ticks.append(v)
        v += step
    return ticks


def line_chart(
    title: str,
    series: Sequence[Dict[str, object]],
    xlabel: str,
    ylabel: str,
    *,
    width: int = 760,
    height: int = 410,
    y_log: bool = False,
    x_limit: Optional[float] = None,
    y_limit: Optional[float] = None,
    vlines: Optional[Sequence[TupleFloat]] = None,
) -> str:
    """生成内联 SVG 折线图。

    series: [{"name","xs","ys","color","dash","dots"}]
    """
    ml, mr, mt, mb = 70, 24, 42, 54
    pw, ph = width - ml - mr, height - mt - mb

    all_x: List[float] = []
    all_y: List[float] = []
    for s in series:
        all_x.extend(float(x) for x in s["xs"])  # type: ignore[index]
        ys = [float(y) for y in s["ys"]]  # type: ignore[index]
        if y_log:
            ys = [math.log10(max(y, 1e-6)) for y in ys]
        all_y.extend(ys)

    if not all_x:
        return ""
    xmin, xmax = min(all_x), max(all_x)
    if x_limit is not None:
        xmax = x_limit
    if xmax <= xmin:
        xmax = xmin + 1
    ymin, ymax = min(all_y), max(all_y)
    if y_limit is not None:
        ymax = y_limit if not y_log else math.log10(max(y_limit, 1e-6))
    if ymax <= ymin:
        ymax = ymin + 1

    # y 轴留一点头。
    ypad = (ymax - ymin) * 0.08
    ymin -= ypad
    ymax += ypad

    def px(x: float) -> float:
        return ml + (x - xmin) / (xmax - xmin) * pw

    def py(y: float) -> float:
        if y_log:
            y = math.log10(max(y, 1e-6))
        return mt + ph - (y - ymin) / (ymax - ymin) * ph

    parts = [
        f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}" '
        f'class="chart-svg" xmlns="http://www.w3.org/2000/svg">'
    ]
    parts.append(
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="14" fill="#ffffff"/>'
    )
    parts.append(
        f'<text x="{width/2}" y="24" text-anchor="middle" class="chart-title">{html.escape(title)}</text>'
    )

    # 网格与 y 刻度
    if y_log:
        # 对数轴按 10 的幂显示。
        lo_pow = math.floor(ymin)
        hi_pow = math.ceil(ymax)
        yticks = [float(p) for p in range(lo_pow, hi_pow + 1)]
        for p in yticks:
            if p < ymin or p > ymax:
                continue
            yy = mt + ph - (p - ymin) / (ymax - ymin) * ph
            parts.append(f'<line x1="{ml}" y1="{yy:.2f}" x2="{ml+pw}" y2="{yy:.2f}" stroke="#e2e8f0"/>')
            label = f"1e{p:.0f}"
            parts.append(
                f'<text x="{ml-8}" y="{yy+4:.2f}" text-anchor="end" class="axis-label">{label}</text>'
            )
    else:
        for t in _nice_ticks(ymin, ymax, 5):
            yy = mt + ph - (t - ymin) / (ymax - ymin) * ph
            parts.append(f'<line x1="{ml}" y1="{yy:.2f}" x2="{ml+pw}" y2="{yy:.2f}" stroke="#e2e8f0"/>')
            parts.append(
                f'<text x="{ml-8}" y="{yy+4:.2f}" text-anchor="end" class="axis-label">{t:.2f}</text>'
            )

    for t in _nice_ticks(xmin, xmax, 6):
        if t < xmin or t > xmax:
            continue
        xx = px(t)
        parts.append(f'<line x1="{xx:.2f}" y1="{mt}" x2="{xx:.2f}" y2="{mt+ph}" stroke="#f1f5f9"/>')
        parts.append(
            f'<text x="{xx:.2f}" y="{mt+ph+20}" text-anchor="middle" class="axis-label">{t:.2f}</text>'
        )

    # 参考竖线
    if vlines:
        for vx, label, color in vlines:
            if vx < xmin or vx > xmax:
                continue
            xx = px(vx)
            parts.append(
                f'<line x1="{xx:.2f}" y1="{mt}" x2="{xx:.2f}" y2="{mt+ph}" '
                f'stroke="{color}" stroke-width="1.5" stroke-dasharray="5 5"/>'
            )
            parts.append(
                f'<text x="{xx+5:.2f}" y="{mt+14}" class="vline-label" fill="{color}">{html.escape(label)}</text>'
            )

    # 轴线
    parts.append(f'<line x1="{ml}" y1="{mt+ph}" x2="{ml+pw}" y2="{mt+ph}" stroke="#94a3b8"/>')
    parts.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="#94a3b8"/>')
    parts.append(
        f'<text x="{ml+pw/2}" y="{height-12}" text-anchor="middle" class="axis-title">{html.escape(xlabel)}</text>'
    )
    parts.append(
        f'<text transform="translate(18,{mt+ph/2}) rotate(-90)" text-anchor="middle" class="axis-title">{html.escape(ylabel)}</text>'
    )

    # 曲线
    legend_x = ml + 12
    legend_y = mt + 18
    for i, s in enumerate(series):
        xs = [float(x) for x in s["xs"]]  # type: ignore[index]
        ys_raw = [float(y) for y in s["ys"]]  # type: ignore[index]
        ys = [math.log10(max(y, 1e-6)) if y_log else y for y in ys_raw]
        pts = []
        for x, y in zip(xs, ys):
            if x < xmin or x > xmax:
                continue
            pts.append(f"{px(x):.2f},{mt+ph-(y-ymin)/(ymax-ymin)*ph:.2f}")
        if len(pts) >= 2:
            dash = s.get("dash", "")
            dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
            parts.append(
                f'<polyline points="{" ".join(pts)}" fill="none" stroke="{s["color"]}" '
                f'stroke-width="2.4"{dash_attr}/>'
            )
        if s.get("dots", True):
            for x, y in zip(xs, ys):
                if x < xmin or x > xmax:
                    continue
                yy = mt + ph - (y - ymin) / (ymax - ymin) * ph
                parts.append(f'<circle cx="{px(x):.2f}" cy="{yy:.2f}" r="3.2" fill="{s["color"]}"/>')

        # 图例
        ly = legend_y + i * 18
        parts.append(f'<line x1="{legend_x}" y1="{ly}" x2="{legend_x+24}" y2="{ly}" stroke="{s["color"]}" stroke-width="2.4"/>')
        parts.append(
            f'<text x="{legend_x+30}" y="{ly+4}" class="legend-label">{html.escape(str(s["name"]))}</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


# 类型别名放在使用后也无妨；为了兼容简单 Python，用字符串注解。
TupleFloat = tuple


def _math_rows(math_result: Dict[str, object]) -> str:
    ri = math_result["riemann"]  # type: ignore[index]
    acc = math_result["accumulator"]  # type: ignore[index]
    return f"""
    <tr><td>黎曼和 n=10000</td><td>{num(float(ri['10000']), 6)}</td><td>与 2/3 误差 {num(float(math_result['riemann_limit_error']), 6)}</td></tr>
    <tr><td>互补面积</td><td>∫√x=2/3，∫x²=1/3</td><td>和={num(float(math_result['areas']['sum']), 6)}</td></tr>
    <tr><td>α 反解最大误差</td><td>{num(float(math_result['max_alpha_inverse_error']), 6)}</td><td>二分 + α=0 级数展开</td></tr>
    <tr><td>累积器平均主部数</td><td>{num(float(acc['average_k']), 4)}</td><td>目标 {num(float(acc['target_k']), 4)}，平均偏差 {num(float(acc['average_error']), 5)}</td></tr>
    <tr><td>单块 k 范围</td><td>{acc['min_k']}–{acc['max_k']}</td><td>长期无偏，单块只在相邻整数间摆动</td></tr>
    """


def _energy_table(energy: Dict[str, Dict[str, object]]) -> str:
    rows = []
    for key, item in energy.items():
        a = item["avg"]  # type: ignore[index]
        rows.append(
            "<tr>"
            f"<td>{html.escape(str(item['name']))}</td>"
            f"<td>{num(float(a['rank_mu']), 3)} / {num(float(a['rank_alpha']), 2)}</td>"
            f"<td>{num(float(a['physical_mu']), 3)} / {num(float(a['physical_alpha']), 2)}</td>"
            f"<td>{num(float(a['gini']), 3)}</td>"
            f"<td>{pct(float(a['effective_energy_ratio']))}</td>"
            f"<td>{pct(float(a['k_energy_23_ratio']))}</td>"
            f"<td><b>{pct(float(a['energy_fixed_23']))}</b></td>"
            f"<td>{pct(float(a['energy_natural_23']))}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _position_table(rows: List[Dict[str, object]]) -> str:
    out = []
    for r in rows:
        out.append(
            "<tr>"
            f"<td><b>{html.escape(str(r['case']))}</b><br>"
            f"<span class='small'>{html.escape(str(r['description']))}</span></td>"
            f"<td>{num(float(r['rank_mu']), 3)} / {num(float(r['rank_alpha']), 2)}</td>"
            f"<td>{num(float(r['physical_mu']), 3)} / {num(float(r['physical_alpha']), 2)}</td>"
            f"<td>{num(float(r['gini']), 3)}</td>"
            "</tr>"
        )
    return "\n".join(out)


def _block_table(block_size: Dict[str, List[Dict[str, float]]]) -> str:
    rows = []
    for r in block_size["powerlaw"]:
        rows.append(
            "<tr>"
            f"<td>{int(r['block_size'])}</td>"
            f"<td>{num(r['metadata_per_value'], 3)}</td>"
            f"<td>{pct(r['fixed23_energy'])}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _rd_interp_uniform(uniform: List[Dict[str, float]], bits: float) -> Optional[float]:
    pts = sorted((float(r["bits_per_value"]), float(r["rel_rmse"])) for r in uniform)
    if bits < pts[0][0] or bits > pts[-1][0]:
        return None
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= bits <= x1:
            if abs(x1 - x0) < 1e-12:
                return y0
            t = (bits - x0) / (x1 - x0)
            # 误差按对数线性插值。
            ly0, ly1 = math.log(max(y0, 1e-9)), math.log(max(y1, 1e-9))
            return math.exp(ly0 * (1 - t) + ly1 * t)
    return pts[-1][1]


def _best_comparison(
    uniform: List[Dict[str, float]],
    frontier: List[Dict[str, float]],
) -> Optional[Dict[str, float]]:
    """在同一码率范围内找 RMSE 比值最大的点。

    ratio = 统一量化 RMSE / 候选 RMSE。
    ratio>1 表示候选更好；<1 表示更差。
    """
    best: Optional[Dict[str, float]] = None
    for p in frontier:
        bits = float(p["bits_per_value"])
        err = float(p["rel_rmse"])
        base = _rd_interp_uniform(uniform, bits)
        if base is None or err <= 1e-9:
            continue
        ratio = base / err
        row = {
            "ratio": ratio,
            "bits": bits,
            "err": err,
            "base_err": base,
            "main_bits": float(p.get("main_bits", 0)),
            "low_bits": float(p.get("low_bits", 0)),
            "rho": float(p.get("rho_main", 0)),
        }
        if best is None or ratio > best["ratio"]:
            best = row
    return best


def _comparison_phrase(best: Optional[Dict[str, float]], label: str) -> str:
    if best is None:
        return f"{label}：码率范围无可比点。"
    ratio = best["ratio"]
    bits = best["bits"]
    if ratio >= 1.15:
        gain = (1.0 - 1.0 / ratio) * 100.0
        return (
            f"{label}在 {bits:.2f} bit/值处最佳，RMSE 比统一量化低约 {gain:.0f}%"
            f"（{ratio:.2f}×）。"
        )
    if ratio <= 0.87:
        loss = (1.0 / ratio - 1.0) * 100.0
        return (
            f"{label}未打平额外成本；最佳点仍比统一量化高约 {loss:.0f}% RMSE"
            f"（{1/ratio:.2f}×）。"
        )
    return f"{label}与统一量化基本持平（最佳比值 {ratio:.2f}×，{bits:.2f} bit/值）。"


def _find_rd_wins(rd: Dict[str, object]) -> Dict[str, Dict[str, str]]:
    """生成每个分布、每类编码的简短结论。"""
    out: Dict[str, Dict[str, str]] = {}
    for key in DISTRIBUTION_NAMES:
        item = rd[key]  # type: ignore[index]
        uni = item["uniform"]  # type: ignore[index]
        out[key] = {
            "truncate": _comparison_phrase(
                _best_comparison(uni, item["frontier_truncate_bitmap"]),  # type: ignore[arg-type]
                "top-k 截断（计位图）",
            ),
            "multi_bm": _comparison_phrase(
                _best_comparison(uni, item["frontier_multilevel_bitmap"]),  # type: ignore[arg-type]
                "两级非零位宽（计位图）",
            ),
            "multi_ordered": _comparison_phrase(
                _best_comparison(uni, item["frontier_multilevel_ordered"]),  # type: ignore[arg-type]
                "两级非零位宽（天然有序）",
            ),
        }
    return out


def _rd_table(wins: Dict[str, Dict[str, str]]) -> str:
    rows = []
    for key, cols in wins.items():
        rows.append(
            "<tr>"
            f"<td><b>{html.escape(DISTRIBUTION_NAMES[key])}</b></td>"
            f"<td>{html.escape(cols['truncate'])}</td>"
            f"<td>{html.escape(cols['multi_bm'])}</td>"
            f"<td>{html.escape(cols['multi_ordered'])}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _energy_findings(energy: Dict[str, Dict[str, object]]) -> List[str]:
    bullets = []
    for key, item in energy.items():
        a = item["avg"]  # type: ignore[index]
        name = item["name"]
        e23 = float(a["energy_fixed_23"])
        natural = float(a["energy_natural_23"])
        k_energy = float(a["k_energy_23_ratio"])
        if e23 >= 0.9:
            judge = "按平方能量口径高度集中；但平方会放大高值，这不等于幅度本身是幂律分布。固定 2/3 元素名额通常明显多于达到 2/3 能量所需位置。"
        elif e23 >= 0.75:
            judge = "按平方能量有较明显集中，但固定 2/3 元素比例仍需率失真实验判断是否最优。"
        else:
            judge = "按平方能量不够集中，固定 2/3 主部比例缺乏能量依据，应退化为均匀/块浮点。"
        bullets.append(
            f"<b>{html.escape(str(name))}</b>：top 2/3 元素承载 {pct(e23)} 能量，"
            f"而原始顺序前 2/3 只承载 {pct(natural)}；达到 2/3 能量平均只需 "
            f"{pct(k_energy)} 的元素。{judge}"
        )
    return bullets


def render_html(results: Dict[str, object]) -> str:
    meta = results["meta"]  # type: ignore[index]
    math_r = results["math"]  # type: ignore[index]
    energy = results["energy"]  # type: ignore[index]
    position = results["position_semantics"]  # type: ignore[index]
    rd = results["rate_distortion"]  # type: ignore[index]
    blocks = results["block_size"]  # type: ignore[index]

    energy_charts = []
    rd_charts = []
    for key, item in energy.items():
        chart = line_chart(
            f"{item['name']}：排序后累计能量曲线",  # type: ignore[index]
            [
                {
                    "name": "累计平方能量",
                    "xs": item["curve_x"],
                    "ys": item["curve_y"],
                    "color": COLORS["blue"],
                }
            ],
            "元素累计比例（按能量降序）",
            "能量比例",
            y_limit=1.05,
            vlines=[(2 / 3, "2/3 元素", COLORS["amber"])],
        )
        energy_charts.append(f'<figure class="chart-card">{chart}</figure>')

    wins = _find_rd_wins(rd)  # type: ignore[arg-type]
    for key in DISTRIBUTION_NAMES:
        item = rd[key]  # type: ignore[index]
        uni = item["uniform"]  # type: ignore[index]
        truncate = item["frontier_truncate_bitmap"]  # type: ignore[index]
        multi_bm = item["frontier_multilevel_bitmap"]  # type: ignore[index]
        multi_ordered = item["frontier_multilevel_ordered"]  # type: ignore[index]
        chart = line_chart(
            f"{item['name']}：率失真对比",  # type: ignore[index]
            [
                {
                    "name": "统一块量化",
                    "xs": [r["bits_per_value"] for r in uni],
                    "ys": [r["rel_rmse"] for r in uni],
                    "color": COLORS["gray"],
                },
                {
                    "name": "top-k 截断（位图）",
                    "xs": [r["bits_per_value"] for r in truncate],
                    "ys": [r["rel_rmse"] for r in truncate],
                    "color": COLORS["red"],
                },
                {
                    "name": "两级位宽（位图）",
                    "xs": [r["bits_per_value"] for r in multi_bm],
                    "ys": [r["rel_rmse"] for r in multi_bm],
                    "color": COLORS["amber"],
                },
                {
                    "name": "两级位宽（天然有序）",
                    "xs": [r["bits_per_value"] for r in multi_ordered],
                    "ys": [r["rel_rmse"] for r in multi_ordered],
                    "color": COLORS["green"],
                    "dash": "6 4",
                },
            ],
            "bit / 值（含 scale、块头；位图模式另含 1 bit/值）",
            "相对 RMSE（越低越好，对数轴）",
            y_log=True,
            x_limit=8.5,
        )
        caption = (
            f"<div>{html.escape(wins[key]['truncate'])}</div>"
            f"<div>{html.escape(wins[key]['multi_bm'])}</div>"
            f"<div>{html.escape(wins[key]['multi_ordered'])}</div>"
        )
        rd_charts.append(
            f'<figure class="chart-card"><figcaption>{caption}</figcaption>{chart}</figure>'
        )

    block_chart = line_chart(
        "块大小对固定元数据的摊薄（含位图）",
        [
            {
                "name": "元数据 bit/值",
                "xs": [r["block_size"] for r in blocks["powerlaw"]],  # type: ignore[index]
                "ys": [r["metadata_per_value"] for r in blocks["powerlaw"]],  # type: ignore[index]
                "color": COLORS["purple"],
            }
        ],
        "块大小 M",
        "bit / 值",
    )

    energy_bullets = "\n".join(f"<li>{b}</li>" for b in _energy_findings(energy))
    rd_table_html = _rd_table(wins)
    position_table_html = _position_table(position)

    m = int(meta["block_size"])  # type: ignore[index]
    rd_n = int(meta["rd_blocks"])  # type: ignore[index]
    en_n = int(meta["energy_blocks"])  # type: ignore[index]

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>APRE 块级主补编码仿真报告</title>
<style>
:root {{
  --bg:#f6f8fb; --card:#fff; --ink:#0f172a; --muted:#475569; --line:#e2e8f0;
  --blue:#2563eb; --red:#dc2626; --green:#16a34a; --amber:#d97706;
}}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans SC","Microsoft YaHei",sans-serif;
  line-height:1.72; }}
.hero {{ background:linear-gradient(135deg,#0f172a,#1e3a8a); color:#fff; padding:44px 24px 36px; }}
.hero-inner {{ max-width:1080px; margin:0 auto; }}
.hero h1 {{ margin:0 0 10px; font-size:30px; line-height:1.25; }}
.hero p {{ margin:6px 0; color:#cbd5e1; max-width:820px; }}
main {{ max-width:1080px; margin:0 auto; padding:28px 20px 64px; }}
.card {{ background:var(--card); border:1px solid var(--line); border-radius:16px;
  padding:24px 26px; margin:18px 0; box-shadow:0 8px 24px rgba(15,23,42,.05); }}
h2 {{ font-size:23px; margin:8px 0 14px; }}
h3 {{ font-size:18px; margin:22px 0 10px; }}
p,li {{ color:var(--muted); }}
strong,b {{ color:var(--ink); }}
code {{ background:#eef2ff; color:#3730a3; padding:2px 6px; border-radius:6px;
  font-family:ui-monospace,SFMono-Regular,Consolas,monospace; font-size:.92em; }}
table {{ border-collapse:collapse; width:100%; margin:14px 0; font-size:14px; }}
th,td {{ border-bottom:1px solid var(--line); padding:10px 8px; text-align:left; vertical-align:top; }}
th {{ background:#f8fafc; color:#334155; font-weight:700; }}
.chart-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(430px,1fr)); gap:16px; }}
.chart-card {{ margin:14px 0; border:1px solid var(--line); border-radius:14px; padding:10px; background:#fff; }}
.chart-card figcaption {{ font-size:13px; color:#475569; padding:6px 8px 10px; }}
.chart-svg {{ width:100%; height:auto; display:block; }}
.chart-title {{ font-size:15px; font-weight:700; fill:#0f172a; }}
.axis-title {{ font-size:12px; fill:#475569; }}
.axis-label {{ font-size:11px; fill:#64748b; }}
.legend-label {{ font-size:12px; fill:#334155; }}
.vline-label {{ font-size:11px; font-weight:700; }}
.callout {{ border-left:4px solid var(--amber); background:#fffbeb; padding:14px 16px; border-radius:10px; margin:14px 0; }}
.danger {{ border-left-color:var(--red); background:#fef2f2; }}
.ok {{ border-left-color:var(--green); background:#f0fdf4; }}
.grid-two {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:16px; }}
.small {{ font-size:13px; }}
.formula {{ background:#0f172a; color:#e2e8f0; padding:14px 16px; border-radius:10px; overflow-x:auto;
  font-family:ui-monospace,Consolas,monospace; font-size:13px; }}
.tag {{ display:inline-block; font-size:12px; padding:2px 8px; border-radius:999px; margin-right:6px; }}
.tag.math {{ background:#dcfce7; color:#166534; }}
.tag.eng {{ background:#dbeafe; color:#1e40af; }}
.tag.vision {{ background:#fae8ff; color:#86198f; }}
</style>
</head>
<body>
<header class="hero">
  <div class="hero-inner">
    <h1>APRE 块级主补编码：可证伪仿真报告</h1>
    <p>块大小 M={m}，率失真实验 {rd_n} 块/分布，集中度实验 {en_n} 块/分布；固定随机种子，可由 <code>run_report.py</code> 复现。</p>
    <p>本报告只验证“参考实现”的数学口径、能量集中度、元数据成本和率失真趋势，不证明 2/3 是工业最优常数。</p>
  </div>
</header>
<main>

<section class="card">
  <h2>一、先看结论</h2>
  <div class="callout danger">
    <p><strong>最大的隐藏成本是“位置”。</strong>如果块内顺序不是天然按重要性排列，解码端必须知道哪些元素属于主部；
    M={m} 时一张位图就是 <strong>1 bit/值</strong>，还没算 scale 和块头。APRE 必须在压缩率或误差上先赚回这笔钱。</p>
  </div>
  <div class="callout danger">
    <p><strong>α 估计有一个坐标陷阱。</strong>如果 x 是“排序后的排名”，那么排序后幅度天然递增，
    μ 几乎必然大于 0.5、α 几乎必然为正；它不能单独识别“平坦块”。如果 x 是物理位置，
    α 表示能量偏前还是偏后，又不等价于集中程度。集中度应同时看能量曲线、基尼系数或有效能量元素数。</p>
  </div>
  <ul>{energy_bullets}</ul>
  <h3>率失真扫描</h3>
  <p class="small">“top-k 截断”是补部位宽为 0 的特例，本质是稀疏化；只有“两级非零位宽”才对应保留低精度补部。</p>
  <table>
    <thead><tr><th>分布</th><th>top-k 截断（位图）</th><th>两级位宽（位图）</th><th>两级位宽（天然有序）</th></tr></thead>
    <tbody>{rd_table_html}</tbody>
  </table>
  <div class="callout ok">
    <p><strong>数学层没有发现结构错误：</strong>2/3 极限、互补面积、Λ 退化、α 数值反解和跨块取整累积器均按预期工作。
    但这些成立只说明“公式和记账没错”，不说明真实数据一定存在 2/3 主补划分。</p>
  </div>
</section>

<section class="card">
  <h2>二、仿真方案与口径钉定</h2>
  <p><span class="tag math">数学</span><span class="tag eng">工程假设</span><span class="tag vision">不做愿景承诺</span></p>
  <h3>1. 被验证的三个命题</h3>
  <ol>
    <li><strong>比例命题：</strong>固定 2/3 元素作为主部时，是否真的承载足够能量？达到 2/3 能量实际需要多少元素？</li>
    <li><strong>编码命题：</strong>强元素高位宽、弱元素低位宽/丢弃，在含元数据后，率失真曲线是否优于统一块量化？</li>
    <li><strong>落地命题：</strong>α 估计、取整累积器、块大小和位置位图的成本是否会吃掉理论收益？</li>
  </ol>
  <h3>2. 必须区分的两个“主部比例”</h3>
  <p>原 APRE 文档中 Λ 是指数权重的累计份额，而 <code>M_main=round(MΛ)</code> 把它映射成元素个数。
  本仿真把排序方向钉为“弱→强”，因此强元素主部比例为：</p>
  <div class="formula">ρ_main = 1 − Λ(α, x₀),  Λ=(e^{{αx₀}}−1)/(e^α−1)</div>
  <p>这只是其中一种工程解释。若把主部定义在左侧，只需反转排序；但块头、编码和解码必须使用同一方向。</p>
  <h3>3. 参考 codec</h3>
  <ul>
    <li>统一量化基线每块一个 max-abs scale（32 bit）和块头（8 bit）；</li>
    <li>两级 codec 的主部、补部各用组内 scale（每组 32 bit，丢弃的补部不写 scale）和 16 bit 块头；</li>
    <li>主部 <code>b_hi∈{{6,8}}</code> bit，补部 <code>b_lo∈{{0,2,4}}</code> bit，<code>b_lo=0</code> 表示直接丢弃；</li>
    <li>位置成本分两种：<strong>位图模式</strong>每块额外 M bit；<strong>天然有序模式</strong>假设数据本身已按重要性排列，不计索引；</li>
    <li>基线为统一有符号块量化 <code>b∈{{2,3,4,5,6,8}}</code>，同样计 scale 和块头；</li>
    <li>误差指标为相对 RMSE、SNR 和最大绝对误差。</li>
  </ul>
  <div class="callout">
    <p><strong>没有实现的部分：</strong>熵编码、残差低位平面、GPU/NPU 分流、真实硬件算力和延迟。
    因此本报告的 bit/值是“未熵编码的显式字段上限”，不是最终压缩率；算力节省不能由存储比例直接推出。</p>
  </div>
</section>

<section class="card">
  <h2>三、数学自检</h2>
  <table>
    <thead><tr><th>项目</th><th>仿真值</th><th>说明</th></tr></thead>
    <tbody>{_math_rows(math_r)}</tbody>
  </table>
</section>

<section class="card">
  <h2>四、能量集中度：2/3 是元素比例，不是能量保证</h2>
  <p>下表“排名 μ/α”使用弱→强排名坐标；“物理 μ/α”使用元素在块内的原始位置。
  “top 2/3 能量”指按幅度排序后前 2/3 元素的平方能量占比；“原始顺序”指不排序时前 2/3 个位置。</p>
  <table>
    <thead><tr>
      <th>分布</th><th>排名 μ/α</th><th>物理 μ/α</th><th>基尼</th><th>有效能量元素</th>
      <th>达 2/3 能量所需元素</th><th>top 2/3 能量</th><th>原始前 2/3 能量</th>
    </tr></thead>
    <tbody>{_energy_table(energy)}</tbody>
  </table>

  <h3>4.1 α 到底在描述什么：排名坐标 vs 物理坐标</h3>
  <table>
    <thead><tr><th>场景</th><th>排名 μ/α</th><th>物理 μ/α</th><th>基尼</th></tr></thead>
    <tbody>{position_table_html}</tbody>
  </table>
  <div class="callout">
    <p>结论：<strong>α 是“坐标上的倾斜方向”参数，不是完整的集中度参数。</strong>
    若要在线决定主部位宽，建议直接使用能量累积阈值、基尼系数或有效能量元素数；
    α 更适合在坐标语义明确时描述“热点偏左/偏右”，并作为块头中的轻量分档特征。</p>
  </div>

  <div class="chart-grid">{''.join(energy_charts)}</div>
</section>

<section class="card">
  <h2>五、率失真：把元数据算进去再比较</h2>
  <p>灰线是统一块量化；红线是 <code>b_lo=0</code> 的 top-k 截断前沿；橙线是保留非零低精度补部的两级位宽前沿（均计位图）；
  绿虚线假设块天然按重要性排序、无需位置索引。曲线越靠左下方越好。
  若红/橙线高于灰线，说明动态划分在该分布和当前位宽网格下没有打平额外开销。</p>
  {''.join(rd_charts)}
</section>

<section class="card">
  <h2>六、块大小与累积器</h2>
  <div class="grid-two">
    <div>{block_chart}</div>
    <div>
      <h3>怎么读</h3>
      <ul>
        <li>位图成本恒为 <strong>1 bit/值</strong>，不会随 M 增大而下降；下降的只是 scale/块头。</li>
        <li>M 太小，块头和 scale 占比高；M 太大，局部统计变化被抹平，且一次异常值会抬高整块 scale。</li>
        <li>累积器只解决“位数分配的长期取整偏差”，不解决“主部是否选对元素”。</li>
      </ul>
      <table>
        <thead><tr><th>M</th><th>元数据 bit/值</th><th>top 2/3 能量</th></tr></thead>
        <tbody>{_block_table(blocks)}</tbody>
      </table>
    </div>
  </div>
</section>

<section class="card">
  <h2>七、接入你的真实数据</h2>
  <p>合成数据只能验证机制。真实数据建议至少分四类：模型权重/激活、传感器时序、图像或音频变换系数、含异常尖峰的日志型数值。</p>
  <div class="formula">from apre_sim import load_csv_values, chunk_values, run_all
values = load_csv_values("data.csv", column="voltage")
blocks = chunk_values(values, 256)</div>
  <p>若数据是 <code>.npy</code>，可使用 <code>load_npy_values()</code>（需要 numpy）。
  对每个真实块，应分别统计：原始顺序与排序顺序的能量曲线、位图成本、不同位宽下的相对 RMSE/SNR，以及下游任务指标（分类准确率、检测 mAP、控制偏差等）。</p>
  <div class="callout danger">
    <p><strong>不要只用重构误差代替任务误差。</strong>某些小幅度激活、梯度或控制残差在多层累加后可能很关键；
    必须做下游 A/B，而不能仅凭 MSE 判断补部可丢弃。</p>
  </div>
</section>

<section class="card">
  <h2>八、复现与文件</h2>
  <ul>
    <li><code>apre_sim.py</code>：零第三方依赖的数学、数据生成、量化和实验函数；</li>
    <li><code>run_report.py</code>：运行全部实验，生成 <code>results.json</code> 与本 HTML；</li>
    <li><code>APRE仿真.ipynb</code>：逐格演示和参数调整；</li>
    <li><code>results.json</code>：所有聚合数值，便于自己画图或复查。</li>
  </ul>
  <div class="formula">python run_report.py</div>
  <p class="small">本报告是工程仿真，不是专利 FTO 结论，也不是硬件性能实测。APRE 与块浮点、MX、非均匀量化、残差编码的新颖性边界仍需检索。</p>
</section>

</main>
</body>
</html>
"""
