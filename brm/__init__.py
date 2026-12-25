# -*- coding: utf-8 -*-
"""基准残差均值法（Base–Residual Mean, BRM）。

    x̄ = A + Σe/n          （精确）
    x̄ = A + q + r/n        （拆成商与余数）
    x̄ ≈ A + q，r 寄存        （定点整数机）

对外三个最常用的入口：
    reveal_mean        求一次显影均值（含留痕）
    reveal_mean_fixed  定点整数机版本（余数寄存）
    pick_base          不看答案地选基准
"""

from .core import (
    Reveal,
    difference_quotient,
    pick_base,
    quotient_table,
    reveal_mean,
    reveal_mean_fixed,
    to_base,
)

__all__ = [
    "Reveal",
    "reveal_mean",
    "reveal_mean_fixed",
    "pick_base",
    "to_base",
    "difference_quotient",
    "quotient_table",
]
