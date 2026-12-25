#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_core.py — 把文档里的每个断言变成一条测试
==============================================

    python -m unittest discover -s code/tests -v

原则：文档说"恒等""精确""确实收敛"的地方，这里都要有可执行的证据。
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import (  # noqa: E402
    difference_quotient,
    pick_base,
    quotient_table,
    reveal_mean,
    reveal_mean_fixed,
    to_base,
)

VALS = [163, 177, 159, 178, 170]


class TestIdentity(unittest.TestCase):
    """恒等式：任何基准、任何数据，A + Σe/n 都等于 Σx/n。"""

    def test_any_base(self):
        for base in (0, 100, 160, 170, 176, 200, -50):
            r = reveal_mean(VALS, base=base)
            self.assertTrue(r.is_exact, f"base={base} 不恒等")

    def test_random_shapes(self):
        cases = [[1], [1, 2], [0, 0, 0], [-3, -1, 4], [10, 20, 30, 41], list(range(100))]
        for c in cases:
            self.assertTrue(reveal_mean(c).is_exact, c)

    def test_three_term_is_wrong(self):
        """把 r/n 再当成第三项加上去，就必须算错——这是原文档的硬伤。"""
        r = reveal_mean(VALS, base=170)
        wrong = r.base + r.residual_mean + r.remainder_part
        self.assertNotAlmostEqual(wrong, r.exact, places=9)
        self.assertAlmostEqual(wrong, 169.8, places=9)


class TestBase(unittest.TestCase):
    """基准必须由数据本身定，不能先算均值。"""

    def test_pick_base_matches_human_rounding(self):
        self.assertEqual(pick_base(VALS), 170)
        self.assertEqual(pick_base([1, 3, 5, 7]), 4)

    def test_pick_base_is_not_the_mean(self):
        # 故意构造：中位数凑整 ≠ 均值，证明 pick_base 没在偷看答案
        data = [100, 100, 100, 199]
        self.assertNotEqual(pick_base(data), int(sum(data) / len(data)))
        self.assertEqual(pick_base(data), 100)

    def test_pick_base_hex_step(self):
        self.assertEqual(pick_base([0xA3, 0xB1, 0x9F, 0xC2], step=0x10), 0xB0)


class TestHexCase(unittest.TestCase):
    """十六进制算例：真值 173.25 = AD.4₁₆。"""

    def test_true_mean(self):
        r = reveal_mean([0xA3, 0xB1, 0x9F, 0xC2], base=0xB0)
        self.assertAlmostEqual(r.exact, 173.25)
        self.assertEqual(to_base(173, 16), "AD")
        self.assertEqual(to_base(4, 16), "4")

    def test_residuals_in_hex(self):
        r = reveal_mean([0xA3, 0xB1, 0x9F, 0xC2], base=0xB0)
        self.assertEqual([to_base(x, 16) for x in r.residuals], ["-D", "1", "-11", "12"])
        self.assertEqual(r.sum_e, -11)
        self.assertEqual(r.q, -3)   # floor 语义：-11 // 4
        self.assertEqual(r.r, 1)


class TestFixedPoint(unittest.TestCase):
    """定点机：商截断后的误差必须 ≤ 1 个最小单位，余数可寄存。"""

    def test_error_bounded(self):
        for data in ([163, 177, 159, 178, 170], [1, 2], [5, 6, 7], [0, 1]):
            f = reveal_mean_fixed(data)
            self.assertLess(abs(f["error"]), 1.0, data)
            self.assertEqual(f["stored"], f["stored"] % f["need"] or 0)

    def test_compensation_accumulates(self):
        """连跑 n 批同一组数据，寄存的余数正好凑出 r 个整单位进位。"""
        f = reveal_mean_fixed(VALS)
        acc = 0
        for _ in range(f["need"]):
            acc += reveal_mean_fixed(VALS)["stored"]
        self.assertEqual(acc // f["need"], f["stored"])
        # 等价说法：n 批丢掉的总误差 r，正好被寄存的进位补回
        self.assertAlmostEqual(f["lost_frac"] * f["need"], f["stored"])


class TestQuotient(unittest.TestCase):
    """差商：抛物线中心差商恒等于中点导数；三次函数才真收敛。"""

    def test_parabola_is_exact_not_converging(self):
        rows = quotient_table(lambda s: s * s, 3, [1.0, 0.5, 0.1])
        for row in rows:
            self.assertAlmostEqual(row["quotient"], 6.0)

    def test_cubic_converges(self):
        rows = quotient_table(lambda s: s ** 3, 3, [1.0, 0.5, 0.1, 0.01])
        errs = [abs(row["quotient"] - 27) for row in rows]
        self.assertEqual(errs, sorted(errs, reverse=True))   # 误差单调缩小
        self.assertAlmostEqual(rows[-1]["quotient"], 27, places=3)

    def test_difference_quotient_symmetric(self):
        self.assertAlmostEqual(difference_quotient(lambda s: s ** 3, 2, 4), 28.0)


class TestBase32(unittest.TestCase):
    def test_to_base(self):
        self.assertEqual(to_base(255, 16), "FF")
        self.assertEqual(to_base(-13, 16), "-D")
        self.assertEqual(to_base(5, 2), "101")
        self.assertEqual(to_base(0, 8), "0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
