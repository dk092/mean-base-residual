#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
demo.py — 一次跑完全部演示
==========================

    python code/demo.py

输出六段：
    ① 恒等式校验（十进制）
    ② 十六进制算例（A3 B1 9F C2 → AD.4）
    ③ 定点整数机：余数寄存在干什么
    ④ 差商收敛（案例一/二真正演示的那件事）
    ⑤ 学时账本（虚拟估算，已标注）
    ⑥ 耗时对照（只报倍数）
"""

from __future__ import annotations

from bench import time_compare
from core import difference_quotient, quotient_table, reveal_mean, reveal_mean_fixed, to_base
from ledger import stage_ledger, topic_ledger


def line(t=""):
    print("\n" + "=" * 60 + (f"\n{t}" if t else ""))


def main():
    # ---------------------------------------------------------- ①
    line("① 恒等式：A + Σe/n == Σx/n")
    vals = [163, 177, 159, 178, 170]
    r = reveal_mean(vals)
    print(f"  数据      : {vals}   n={r.n}")
    print(f"  基准 A    : {r.base}   （由中位数取整得来，没有偷看均值）")
    print(f"  残差 e_i  : {r.residuals}   和={r.sum_e}")
    print(f"  拆成整数商: q={r.q}  r={r.r}   r/n={r.remainder_part}")
    print(f"  x̄ = A+q+r/n = {r.base}+{r.q}+{r.remainder_part} = {r.mean}")
    print(f"  直接 Σx/n = {r.exact}   恒等: {r.is_exact}")
    print("  ✗ 错误写法 A+Σe/n+r/n =", r.base + r.residual_mean + r.remainder_part,
          "—— r/n 被计了两次")

    # ---------------------------------------------------------- ②
    line("② 十六进制算例：A3 B1 9F C2（b=16, n=4）")
    hx = [0xA3, 0xB1, 0x9F, 0xC2]
    rh = reveal_mean(hx, base=0xB0)
    print(f"  残差      : {[to_base(x,16) for x in rh.residuals]}   和={to_base(rh.sum_e,16)}")
    print(f"  Σe/n      : {rh.sum_e}/4 = {rh.sum_e/4}")
    print(f"  x̄         = {to_base(rh.base,16)} + ({rh.sum_e}/4) = "
          f"{to_base(rh.base,16)}+(-2.75) = {to_base(int(rh.exact),16)}"
          f".{to_base(int(round((rh.exact%1)*16)),16)}₁₆ = {rh.exact}")
    print(f"  q,r       : q={rh.q}  r={rh.r}  → {to_base(rh.base+rh.q,16)} + {rh.r}/{rh.n}₁₆")
    print(f"  恒等      : {rh.is_exact}    （原文档写 AE₁₆≈174、真值 175，两处都不对）")

    # ---------------------------------------------------------- ③
    line("③ 定点整数机：商截断后，余数去哪了")
    f = reveal_mean_fixed(vals)
    print(f"  整数均值  : {f['int_mean']}   （真值 {f['true_mean']}）")
    print(f"  寄存余数  : {f['stored']} 份，攒满 {f['need']} 份进位 +1")
    print(f"  本批误差  : {round(f['error'], 10)}（= -r/n，小于 1 个最小单位）")
    print("  → 补偿不是算式的第三项，是这张寄存账本。")

    # ---------------------------------------------------------- ④
    line("④ 差商收敛：h=s²（中心差商，恰好精确）")
    sq = lambda s: s * s
    for row in quotient_table(sq, 3, [1.0, 0.5, 0.1, 0.01]):
        print(f"  h={row['h']:<5} 差商={row['quotient']:>8.3f}   与 2s=6 差 {row['quotient']-6:+.3f}")
    print("  三行都等于 6：抛物线的中心差商恒等于中点导数，所以 s² 演不出'越缩越准'。")

    line("④' 换 h=s³，收敛才看得出来（真值 3s²=27）")
    cu = lambda s: s * s * s
    for row in quotient_table(cu, 3, [1.0, 0.5, 0.1, 0.01]):
        print(f"  h={row['h']:<5} 差商={row['quotient']:>9.4f}   与 27 差 {row['quotient']-27:+.4f}")

    # ---------------------------------------------------------- ⑤
    line("⑤ 学时账本（虚拟估算，不是实测）")
    L = topic_ledger()
    for t in L["rows"]:
        print(f"  {t.name:<20}{t.raw_hours:>6}{t.err_rate:>7.0%}{t.saving:>6}  {t.hook}")
    print(f"  投入 {L['cost']} → 理想 {L['ideal']} → 折实(×0.6) {L['real']:.1f}"
          f" → 净 +{L['net']:.1f}（1:{L['roi']:.0f}）")
    S = stage_ledger("high")
    print(f"  贯穿（上限）{S['ideal']} → 折实 {S['real']} → 净 +{S['net']:.1f}")
    print("  ⚠ 全部为估算，真实数字只能由 teaching/03 的对照实验产出。")

    # ---------------------------------------------------------- ⑥
    line("⑥ 耗时对照（本机 CPython，只报倍数）")
    tc = time_compare(vals)
    for k in ("direct", "reveal_fast", "reveal_full"):
        print(f"  {k:<12}{tc[k]['seconds']*1e3:>9.3f} ms  {tc[k]['x']:>6.1f}x")
    print(f"  答案一致: {tc['same_answer']}")


if __name__ == "__main__":
    main()
