#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ledger.py — 学时账本
====================

⚠️ 全部数字都是**教学演示用的虚拟估算**（基于真实错误率的量级，不是实测统计）。
   真实收益只能靠 teaching/03-课堂对照实验.md 的对照实验测出来。
   脚本里每个返回都带 is_estimate=True，就是为了让人没法不知不觉把它当结论。

账本逻辑：
    投入  = 老师学会/讲清"基准+残差"这套动作的一次性课时
    产出  = Σ(各挂点省下的理解性返工课时) × 内化率
    内化率 = 理想省时的兑现比例（0.6 是诚实的折扣，不是精确值）

省的是"同一章重复讲第 2、3 遍"的时间，不是学生的操作熟练度。
"""

from __future__ import annotations

from dataclasses import dataclass

REVEAL_COST = 1.0      # 显影动作一次性投入（学时）
INTERNALIZE = 0.6      # 内化率折扣
IS_ESTIMATE = True     # 永久标记：以下全部为虚拟估算


@dataclass(frozen=True)
class Topic:
    """一个"减中心量+累积"结构的重灾区。"""

    name: str
    raw_hours: float      # 裸学原学时
    err_rate: float       # 裸学错误率（0~1）
    saving: float         # 挂上显影后省下的理解性返工学时（估算）
    hook: str             # 挂点：这个公式哪里在"减中心量"


@dataclass(frozen=True)
class Stage:
    """一个学段的挂点与省时区间。"""

    stage: str
    hook: str
    per_low: float
    per_high: float
    total_low: float
    total_high: float


TOPICS = [
    Topic("极限(ε-δ/充要条件)", 8.0, 0.95, 2.0, "残差缩到 0 → 极限直觉"),
    Topic("不定积分", 9.0, 0.40, 1.5, "减基准高 → 残差面积"),
    Topic("定积分", 12.0, 0.50, 2.0, "去趋势 + 残差累积"),
    Topic("级数/幂级数", 30.0, 0.52, 4.0, "逐层残差 + 截断补偿"),
    Topic("泰勒公式", 3.0, 0.45, 1.5, "基准点 a + 偏差幂"),
    Topic("方差/标准化", 4.0, 0.40, 1.0, "减均值 = 减基准"),
]

STAGES = [
    Stage("小学", "平均数/凑整/余数", 0.3, 0.5, 1.0, 2.0),
    Stage("初中", "正负抵消/基准可变", 0.3, 0.5, 1.0, 2.0),
    Stage("高中", "数列/极限/方差/导数", 0.5, 1.5, 2.0, 4.0),
    Stage("大学", "微积分/级数/泰勒", 1.5, 4.0, 6.0, 12.0),
]


def topic_ledger(topics=TOPICS, cost=REVEAL_COST, internalize=INTERNALIZE):
    """大学段（单学期·重灾区）账本。"""
    ideal = sum(t.saving for t in topics)
    real = ideal * internalize
    return {
        "rows": topics,
        "cost": cost,
        "ideal": ideal,
        "real": real,
        "net": real - cost,
        "roi": real / cost,
        "is_estimate": IS_ESTIMATE,
    }


def stage_ledger(which="high", cost=REVEAL_COST, internalize=INTERNALIZE):
    """
    分学段账本：小学埋点 → 各段复用同一动作。

    which="low" 取区间下限，which="high" 取上限（原文档的"理想"即上限）。
    """
    if which not in ("low", "high"):
        raise ValueError('which 只能是 "low" 或 "high"')
    idx = 0 if which == "low" else 1
    rows, total = [], 0.0
    for s in STAGES:
        t = (s.total_low, s.total_high)[idx]
        total += t
        rows.append({
            "stage": s.stage,
            "hook": s.hook,
            "per": (s.per_low, s.per_high)[idx],
            "total": t,
        })
    real = total * internalize
    return {
        "rows": rows,
        "ideal": total,
        "real": real,
        "net": real - cost,
        "roi": real / cost,
        "cost": cost,
        "is_estimate": IS_ESTIMATE,
    }


if __name__ == "__main__":
    print("虚拟估算——真实数字必须自己测（见 teaching/03）\n")
    L = topic_ledger()
    print(f"{'知识点':<20}{'原学时':>7}{'错误率':>8}{'省时':>6}  挂点")
    for t in L["rows"]:
        print(f"{t.name:<20}{t.raw_hours:>7}{t.err_rate:>7.0%}{t.saving:>6}  {t.hook}")
    print(f"\n投入 {L['cost']} → 理想 {L['ideal']} → 折实 {L['real']:.1f}"
          f" → 净收益 +{L['net']:.1f}（1:{L['roi']:.0f}）")

    S = stage_ledger("high")
    print("\n分学段（上限）")
    for r in S["rows"]:
        print(f"{r['stage']:<5}{r['hook']:<20}{r['per']:>6}{r['total']:>6}")
    print(f"贯穿 {S['ideal']} → 折实 {S['real']} → 净 +{S['net']:.1f}")
