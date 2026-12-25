#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
experiment.py — 课堂对照实验的数据处理
======================================

只做一件事：把老师测出来的"达标课时"变成"真实省时"。数字由老师填，脚本不算结论。

   单知识点真实省时 = 对照组达标课时 − 实验组达标课时 − 显影投入课时

三个必须自己守住的口径（脚本管不了，只能写在文档里）：

1. **判定规则先写死。** "达到掌握标准"必须在开测前定义（如"连续两次小测 ≥ 80%"），
   事后调整判定线可以让任何结果变好看。
2. **对照组的练习量要补平。** 实验组多花了 0.5 课时讲显影，若总课时相同，
   对照组就多练了 0.5 课时——这部分必须从对照组课时里扣掉，否则省时是假的。
3. **老师知道自己在做实验。** 期望效应无法消除，只能承认，并在报告里写明。
"""

from __future__ import annotations


def experiment_saving(b_hours, a_hours, reveal_cost=0.5, ctrl_extra_practice=0.0):
    """
    单知识点真实省时。

    b_hours : 对照组达到掌握标准所用课时
    a_hours : 实验组达到掌握标准所用课时（不含显影投入）
    reveal_cost : 实验组多花的显影课时
    ctrl_extra_practice : 因为实验组占了课时，对照组多出来的练习课时（要扣掉）
    """
    adjusted_b = b_hours - ctrl_extra_practice
    real = adjusted_b - a_hours - reveal_cost
    return {
        "b_hours": b_hours,
        "b_adjusted": adjusted_b,
        "a_hours": a_hours,
        "reveal_cost": reveal_cost,
        "real_saving": real,
        "worthwhile": real > 0,
    }


def semester_saving(points):
    """一学期真实省时 = Σ 各知识点真实省时。"""
    rows, total = [], 0.0
    for p in points:
        r = experiment_saving(
            p["b"], p["a"],
            reveal_cost=p.get("cost", 0.5),
            ctrl_extra_practice=p.get("ctrl_extra", 0.0),
        )
        total += r["real_saving"]
        rows.append({"name": p["name"], **r})
    return {"rows": rows, "total": total}


def longitudinal(stages):
    """
    跨学段复利：同一批学生纵向追踪，累计返工课时之差。

    stages: [{"stage":..., "control_rework":..., "reveal_rework":...}, ...]
    这是全篇最容易被质疑的主张，也最需要真数据。
    """
    ctrl = sum(s["control_rework"] for s in stages)
    rev = sum(s["reveal_rework"] for s in stages)
    return {
        "control_total": ctrl,
        "reveal_total": rev,
        "compound_gain": ctrl - rev,
        "is_real_data": False,   # 调用方填入实测值后自行改口，别默认当真
    }


if __name__ == "__main__":
    demo = [
        {"name": "方差(忘平方)", "b": 3.0, "a": 1.5, "cost": 0.5, "ctrl_extra": 0.0},
        {"name": "极限(ε-δ)", "b": 4.0, "a": 2.5, "cost": 0.5, "ctrl_extra": 0.5},
        {"name": "级数(换序)", "b": 5.0, "a": 3.0, "cost": 0.5, "ctrl_extra": 0.5},
    ]
    s = semester_saving(demo)
    print(f"{'知识点':<14}{'对照':>6}{'补平后':>8}{'实验':>6}{'显影':>6}{'省时':>7}")
    for r in s["rows"]:
        print(f"{r['name']:<14}{r['b_hours']:>6}{r['b_adjusted']:>8}"
              f"{r['a_hours']:>6}{r['reveal_cost']:>6}{r['real_saving']:>7.1f}"
              f"  {'值' if r['worthwhile'] else '不值'}")
    print(f"合计 {s['total']:.1f} 课时（示例数据）")
