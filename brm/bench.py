#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bench.py — 耗时对照（诚实版）
=============================

测三件事，不预设结论：

    ① 直接 sum/n
    ② 完整显影路径（含留痕对象构造）—— 这是"看得见过程"的代价
    ③ 极简显影路径（不建对象，只算 A + Σe/n）—— 这才是公平的同题比较

原文档只在 ③ 的位置贴过两个写死的毫秒数（~2.7ms / ~89ms），换台机器就失效，
而且同一份输出的注释里还写着"耗时相当"——实测差几十倍，自相矛盾。
这里一律只报**倍数**，并标明它是本机、本语言、本实现的结果。
"""

from __future__ import annotations

import time

from core import reveal_mean


def _direct(values):
    return sum(values) / len(values)


def _reveal_fast(values, base):
    n = len(values)
    s = 0
    for v in values:
        s += v - base
    return base + s / n


def _reveal_full(values, base):
    return reveal_mean(values, base).mean


def time_compare(values, base=None, repeat=20000, warmup=1000):
    """返回三条路径的耗时与倍数（相对最慢归一到直接算法）。"""
    n = len(values)
    if base is None:
        from core import pick_base
        base = pick_base(values)

    fns = {
        "direct": lambda: _direct(values),
        "reveal_full": lambda: _reveal_full(values, base),
        "reveal_fast": lambda: _reveal_fast(values, base),
    }

    for _ in range(warmup):
        for f in fns.values():
            f()

    out = {}
    for name, f in fns.items():
        t0 = time.perf_counter()
        for _ in range(repeat):
            f()
        out[name] = time.perf_counter() - t0

    base_t = out["direct"]
    out = {k: {"seconds": v, "x": v / base_t} for k, v in out.items()}
    out["same_answer"] = (
        abs(_direct(values) - _reveal_fast(values, base)) < 1e-9
        and abs(_direct(values) - _reveal_full(values, base)) < 1e-9
    )
    out["repeat"] = repeat
    out["n"] = n
    return out


if __name__ == "__main__":
    vals = [163, 177, 159, 178, 170]
    r = time_compare(vals)
    print(f"同一组数据 {r['n']} 个，各跑 {r['repeat']} 次（本机、CPython）\n")
    for k in ("direct", "reveal_fast", "reveal_full"):
        print(f"  {k:<12}{r[k]['seconds']*1e3:>9.3f} ms   {r[k]['x']:>6.1f}x")
    print(f"\n  三种写法答案一致：{r['same_answer']}")
    print("  读法：显影比直接算慢，且留痕越多越慢——它的价值不在算得快，在看得懂。")
    print("  但注意 ③ 的倍数才是同题公平比较；② 的倍数还含对象构造开销。")
