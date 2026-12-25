#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
core.py — 基准残差均值（Base-Residual Mean）核心实现
=====================================================

核心恒等式（精确）：

    x̄ = A + (Σe_i) / n ,      e_i = x_i - A

把 Σe_i 按 n 除开，就得到它在整数机上的形态：

    x̄ = A + q + r / n         q = ⌊Σe_i / n⌋ ,  r = Σe_i - q·n ∈ [0, n)

注意三件事（都是原文档没说清、踩过坑的地方）：

1. **不能写成三项相加。**  Σe_i/n 已经包含 r/n，再加一次 r/n 就是重复计入。
   正确做法是「基准 + 整数商 + 余数分数」三者取其二，见 theory/01、theory/02。
2. **选基准不能读答案。**  用 int(mean(values)) 当基准＝先用答案算答案。
   这里改用**中位数**定数量级（中位数不是被求的那个量），见 pick_base()。
3. **"余数补偿"只在整数机里成立。**  精确算术下 r/n 本来就没丢，没有补偿一说；
   定点机里商被截断，r 是真实的误差，要寄存、攒够 n 份进位。见 reveal_mean_fixed()。
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass

DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


# ---------------------------------------------------------------- 进制显示
def to_base(x: int, base: int = 10) -> str:
    """把整数按 base 进制写成字符串（base=16 时用大写 A-F）。"""
    if not 2 <= base <= len(DIGITS):
        raise ValueError(f"base 需在 2..{len(DIGITS)} 之间，收到 {base}")
    if x == 0:
        return "0"
    sign = "-" if x < 0 else ""
    x, out = abs(int(x)), ""
    while x:
        out = DIGITS[x % base] + out
        x //= base
    return sign + out


# ---------------------------------------------------------------- 选基准
def pick_base(values, step=None):
    """
    不看答案地选一个"整位"基准：

        base = round(median(values) / step) × step

    - 用**中位数**定数量级，不用均值——均值就是待求的量，用它选基准等于循环论证。
    - step 缺省按数据量级取：把最大数的十位以上保留，个位抹平
      （163..178 → step=10 → base=170；1..7 → step=1 → base=4）。
    - 取"最近"而不是"向下"：凑整是人眼动作，往两头都可以凑；十六进制算例
      A3 B1 9F C2 的中位数 170 距 B0(176) 6、距 A0(160) 10，故取 B0。

    这正是人工"看数位、凑整"的机器版：人眼一扫前两位就定了，不需要先做除法。
    """
    vals = list(values)
    if not vals:
        raise ValueError("values 不能为空")
    if step is None:
        digits = len(str(abs(int(max(vals, key=abs)))))
        step = 10 ** max(0, digits - 2)
    med = statistics.median(vals)
    q = med / step
    k = int(q + 0.5) if q >= 0 else int(q - 0.5)
    return int(k * step)


# ---------------------------------------------------------------- 精确版
@dataclass
class Reveal:
    """一次"显影"的全过程留痕。"""

    values: list
    n: int
    base: int
    residuals: list
    sum_e: int
    q: int          # ⌊Σe/n⌋
    r: int          # Σe - q·n，∈[0, n)
    mean: float     # A + Σe/n（精确）
    exact: float    # Σx/n（直接算，用来校验恒等）

    @property
    def residual_mean(self) -> float:
        """残差平均 ē = Σe/n —— 它就是"平均"这件事的全部工作量。"""
        return self.sum_e / self.n

    @property
    def remainder_part(self) -> float:
        """r/n：注意它**已经在** Σe/n 里面，是拆解出来的，不是另加的。"""
        return self.r / self.n

    @property
    def is_exact(self) -> bool:
        return abs(self.mean - self.exact) < 1e-9


def reveal_mean(values, base=None, step=None, division="floor") -> Reveal:
    """
    精确算术下的基准残差均值。

    division="floor"  → q、r 按向下取整（数学上 r ∈ [0,n)，q 可能为负）
    division="trunc"  → q 向零截断（r 可正可负，接近手算"商余"习惯）

    返回的 mean 恒等于 sum(values)/n —— 这不是巧合，是恒等变形：
        A + Σ(x_i-A)/n = A + (Σx_i - nA)/n = Σx_i/n
    """
    vals = list(values)
    n = len(vals)
    if n == 0:
        raise ValueError("values 不能为空")
    if base is None:
        base = pick_base(vals, step)

    e = [v - base for v in vals]
    s = sum(e)

    if division == "floor":
        q, r = divmod(s, n)
    elif division == "trunc":
        q = int(s / n)
        r = s - q * n
    else:
        raise ValueError('division 只能是 "floor" 或 "trunc"')

    return Reveal(
        values=vals, n=n, base=base, residuals=e, sum_e=s, q=q, r=r,
        mean=base + s / n, exact=sum(vals) / n,
    )


# ---------------------------------------------------------------- 定点版
def reveal_mean_fixed(values, base=None, step=None):
    """
    整数机（定点、不能存分数）版本：这一步才是"余数补偿"真正出场的地方。

    机器里只有整数商，x̄ 做不到精确，只能：
        先取 x̄_int = A + q            （丢弃 r）
        把 r 寄存起来，跨批次累加，攒满 n 份就进位 +1。

    所以补偿不是"算式里加一项"，而是"把丢掉的余数记账、下次还"。
    返回值里的 stored / need 就是这个账本。
    """
    res = reveal_mean(values, base, step, division="floor")
    return {
        "int_mean": res.base + res.q,
        "stored": res.r,          # 寄存的余数
        "need": res.n,            # 攒够 need 份进位 +1
        "lost_frac": res.r / res.n,   # 当前这一批的截断误差（≤ 1）
        "true_mean": res.exact,
        "error": (res.base + res.q) - res.exact,
    }


# ---------------------------------------------------------------- 差商（案例用）
def difference_quotient(f, a, b):
    """区间 [a,b] 上的平均变化率 = 差商。案例一、二用的就是它。"""
    return (f(b) - f(a)) / (b - a)


def quotient_table(f, x, deltas):
    """
    在 x 处逐步缩小步长，看差商怎么贴向真值（有真值时给出差值）。

    这张表演示的是**差商逼近导数**，与"求平均"是两件事，别混为一谈：
    平均是有限步的精确运算，没有"切细"这个自由度。
    """
    rows = []
    for h in deltas:
        dq = difference_quotient(f, x - h, x + h)
        rows.append({"h": h, "quotient": dq})
    return rows


if __name__ == "__main__":
    vals = [163, 177, 159, 178, 170]
    r = reveal_mean(vals)
    print(f"数据 {vals}  n={r.n}")
    print(f"基准 A={r.base}  残差 {r.residuals}  和={r.sum_e}")
    print(f"q={r.q}  r={r.r}   r/n={r.remainder_part}")
    print(f"x̄ = A + q + r/n = {r.base} + {r.q} + {r.remainder_part} = {r.mean}")
    print(f"直接算 Σx/n = {r.exact}   恒等: {r.is_exact}")
