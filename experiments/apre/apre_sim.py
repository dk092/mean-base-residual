"""APRE 块级主补编码的可证伪仿真原型。

这个模块不证明“2/3 是最优常数”，而是把 APRE 文档里几个能落地的口径变成
可运行实验：

1. 2/3 极限、互补积分、指数权重 Λ、均值函数 L 的数值核验；
2. 合成块的能量集中度、一阶矩 α 估计、达到目标能量所需的元素比例；
3. 统一量化 / 两级精度 APRE 的率失真对比；
4. 块头、共享 scale、位置位图等元数据开销；
5. 跨块取整累积器的无偏性。

设计口径（必须和理论文档分开看）：
- 本文件中的“主部”是一个具体工程解释：按幅度排序后，强元素给高位宽，
  弱元素给低位宽或丢弃。它不是 APRE 的唯一实现，只是可被实验推翻的参考实现。
- 若数据本身没有按重要性排列，解码端必须知道哪些位置是主部；本仿真把这笔
  成本显式计为每块 M bit 位图，不能假装它不存在。
- 仅使用 Python 标准库，方便在没有 numpy 的机器上直接运行。
"""

from __future__ import annotations

import csv
import math
import random
from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

Number = float

# ---------------------------------------------------------------------------
# 1. 数学层：只核验文档中已经声称的恒等式，不把工程映射混进来
# ---------------------------------------------------------------------------


def sqrt_riemann_sum(n: int) -> float:
    """(1/n) Σ sqrt(k/n)，应趋近 2/3。"""
    if n <= 0:
        raise ValueError("n 必须为正整数")
    return sum(math.sqrt(k / n) for k in range(1, n + 1)) / n


def complementary_areas() -> Dict[str, float]:
    """∫sqrt(x)dx=2/3，∫x²dx=1/3。"""
    return {"sqrt_area": 2.0 / 3.0, "square_area": 1.0 / 3.0, "sum": 1.0}


def weight_lambda(alpha: float, x0: float) -> float:
    """指数权重在 [0, x0] 上的累积份额。

    α→0 时退化为 x0。x0 必须在 [0, 1]。
    """
    if not 0.0 <= x0 <= 1.0:
        raise ValueError("x0 必须在 [0, 1]")
    if abs(alpha) < 1e-10:
        return x0
    return (math.exp(alpha * x0) - 1.0) / (math.exp(alpha) - 1.0)


def weight_mean(alpha: float) -> float:
    """W(x; α)=αe^{αx}/(e^α-1) 的均值 L(α)。"""
    if abs(alpha) < 1e-2:
        # α=0 附近直接用级数，避免 exp 公式分子分母相消。
        # L(α)=1/2+α/12-α³/720+O(α⁵)；|α|<1e-2 时截断误差远小于绘图/实验精度。
        return 0.5 + alpha / 12.0 - alpha**3 / 720.0
    ea = math.exp(alpha)
    return (ea * (alpha - 1.0) + 1.0) / (alpha * (ea - 1.0))


def fit_alpha_from_mu(mu: float) -> float:
    """由一阶矩 μ=L(α) 二分反解 α。

    μ 必须严格在 (0, 1)。L 单调递增，因此二分稳定。
    """
    mu = min(max(mu, 1e-9), 1.0 - 1e-9)
    lo, hi = -60.0, 60.0
    for _ in range(120):
        mid = (lo + hi) / 2.0
        if weight_mean(mid) < mu:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def accumulator_allocate(ratios: Sequence[float], block_size: int) -> Tuple[List[int], float]:
    """跨块累积取整。

    acc += M*ρ；k=floor(acc)；acc-=k。
    返回每块主部元素数和最后剩余误差。长期平均无偏，单块误差位于 [0,1)。
    """
    if block_size <= 0:
        raise ValueError("block_size 必须为正")
    acc = 0.0
    out: List[int] = []
    for rho in ratios:
        if not 0.0 <= rho <= 1.0:
            raise ValueError("rho 必须在 [0,1]")
        acc += block_size * rho
        k = math.floor(acc + 1e-12)
        acc -= k
        out.append(int(k))
    return out, acc


def verify_math() -> Dict[str, object]:
    """跑一组数学自检，返回可直接写进报告的数值。"""
    riemann = {str(n): sqrt_riemann_sum(n) for n in (10, 100, 1000, 10000)}

    lambda_checks = [
        {"alpha": 0.0, "x0": 0.5, "value": weight_lambda(0.0, 0.5), "expected": 0.5},
        {"alpha": 1.0, "x0": 0.0, "value": weight_lambda(1.0, 0.0), "expected": 0.0},
        {"alpha": 1.0, "x0": 1.0, "value": weight_lambda(1.0, 1.0), "expected": 1.0},
        {"alpha": -2.0, "x0": 1.0, "value": weight_lambda(-2.0, 1.0), "expected": 1.0},
    ]

    inverse_errors = []
    for alpha in (-5.0, -2.0, -0.5, 0.0, 0.5, 2.0, 5.0):
        mu = weight_mean(alpha)
        alpha_hat = fit_alpha_from_mu(mu)
        inverse_errors.append(abs(alpha_hat - alpha))

    # 固定 2/3 比例、M=64、20000 块的累积器偏差。
    ks, residual = accumulator_allocate([2.0 / 3.0] * 20000, 64)
    avg_k = sum(ks) / len(ks)

    return {
        "riemann": riemann,
        "riemann_limit_error": abs(riemann["10000"] - 2.0 / 3.0),
        "areas": complementary_areas(),
        "lambda_checks": lambda_checks,
        "max_alpha_inverse_error": max(inverse_errors),
        "accumulator": {
            "block_size": 64,
            "blocks": 20000,
            "target_k": 64 * 2.0 / 3.0,
            "average_k": avg_k,
            "average_error": avg_k - 64 * 2.0 / 3.0,
            "final_residual": residual,
            "min_k": min(ks),
            "max_k": max(ks),
        },
    }


# ---------------------------------------------------------------------------
# 2. 合成数据：所有块归一化到 max(|x|)=1，scale 由块浮点单独承载
# ---------------------------------------------------------------------------

DISTRIBUTION_NAMES = {
    "uniform": "均匀幅度（排序后仍递增）",
    "exponential": "指数幅度",
    "powerlaw": "幂律重尾",
    "bimodal": "双峰（少量大值）",
    "outlier": "异常尖峰",
    "signed_normal": "有符号正态",
}


def _normalize(values: List[float]) -> List[float]:
    m = max((abs(v) for v in values), default=0.0)
    if m < 1e-15:
        return [0.0 for _ in values]
    return [v / m for v in values]


def generate_block(distribution: str, size: int, rng: random.Random) -> List[float]:
    """生成一个归一化合成块。

    注意：除 special 说明外，元素顺序是随机的，不假设自然顺序已经按重要性排列。
    """
    if size <= 0:
        raise ValueError("size 必须为正")

    vals: List[float] = []
    if distribution == "uniform":
        vals = [rng.random() for _ in range(size)]

    elif distribution == "exponential":
        vals = [-math.log(max(1e-12, 1.0 - rng.random())) for _ in range(size)]

    elif distribution == "powerlaw":
        # Pareto 型重尾，形状参数 1.6：少量大幅值主导。
        shape = 1.6
        vals = [(1.0 - rng.random()) ** (-1.0 / shape) for _ in range(size)]

    elif distribution == "bimodal":
        for _ in range(size):
            if rng.random() < 0.12:
                vals.append(rng.expovariate(1.0 / 8.0) + 2.0)
            else:
                vals.append(rng.expovariate(1.0 / 0.7))

    elif distribution == "outlier":
        vals = [rng.uniform(0.2, 1.0) for _ in range(size)]
        for _ in range(max(1, size // 64)):
            vals[rng.randrange(size)] *= rng.uniform(8.0, 20.0)

    elif distribution == "signed_normal":
        vals = [rng.gauss(0.0, 1.0) for _ in range(size)]

    else:
        raise ValueError(f"未知分布: {distribution}")

    return _normalize(vals)


def chunk_values(values: Sequence[float], block_size: int) -> List[List[float]]:
    """把一维序列切成等长块；最后不足一块的尾部丢弃并在报告中说明。"""
    if block_size <= 0:
        raise ValueError("block_size 必须为正")
    n_full = len(values) // block_size
    return [list(values[i * block_size : (i + 1) * block_size]) for i in range(n_full)]


def load_csv_values(
    path: str,
    column: Optional[str] = None,
    delimiter: str = ",",
) -> List[float]:
    """从 CSV 读取数值。

    - 指定 column：按表头列名读取；
    - 不指定：扫描所有单元格，能解析成 float 的都收进来。
    不依赖 pandas。
    """
    out: List[float] = []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        if column is not None:
            reader = csv.DictReader(f, delimiter=delimiter)
            if reader.fieldnames is None or column not in reader.fieldnames:
                raise ValueError(f"CSV 中找不到列: {column}；现有列: {reader.fieldnames}")
            for row in reader:
                try:
                    out.append(float(row[column]))
                except (TypeError, ValueError):
                    continue
        else:
            reader = csv.reader(f, delimiter=delimiter)
            for row in reader:
                for cell in row:
                    try:
                        out.append(float(cell.strip()))
                    except (AttributeError, ValueError):
                        continue
    if not out:
        raise ValueError("没有从 CSV 中读到任何数值")
    return out


def load_npy_values(path: str) -> List[float]:
    """可选的 NPY 导入；只有安装了 numpy 时可用。"""
    try:
        import numpy as np  # type: ignore
    except ImportError as exc:
        raise RuntimeError("读取 .npy 需要 numpy；也可以先导出为 CSV。") from exc
    arr = np.load(path, allow_pickle=False)
    return [float(x) for x in arr.reshape(-1)]


# ---------------------------------------------------------------------------
# 3. 集中度、α、能量份额
# ---------------------------------------------------------------------------


def descending_order(values: Sequence[float]) -> List[int]:
    """按绝对值从大到小返回下标。"""
    return sorted(range(len(values)), key=lambda i: abs(values[i]), reverse=True)


def amplitude_mu(values: Sequence[float]) -> float:
    """文档 4.2 的一阶矩：x 为“弱→强”排名，权重为 |a_i|。

    若全为 0，返回 0.5（等价平坦）。
    """
    m = len(values)
    if m <= 1:
        return 0.5
    order_weak_to_strong = sorted(range(m), key=lambda i: abs(values[i]))
    total = sum(abs(v) for v in values)
    if total < 1e-15:
        return 0.5
    acc = 0.0
    for rank, idx in enumerate(order_weak_to_strong):
        x = rank / (m - 1)
        acc += x * abs(values[idx])
    return acc / total


def physical_amplitude_mu(values: Sequence[float]) -> float:
    """不排序，按元素在块内的物理位置 x=i/(M-1) 计算幅度加权中心。

    这与 amplitude_mu 的“排名坐标”是两个不同指标：
    - 排名 μ 回答“大幅值是否集中在排名高端”；
    - 物理 μ 回答“能量在时间/频率/空间位置上偏左还是偏右”。
    """
    m = len(values)
    if m <= 1:
        return 0.5
    total = sum(abs(v) for v in values)
    if total < 1e-15:
        return 0.5
    return sum((i / (m - 1)) * abs(v) for i, v in enumerate(values)) / total


def gini_coefficient(values: Sequence[float]) -> float:
    """幅度的基尼系数：0 表示完全平均，越接近 1 越集中。"""
    xs = sorted(abs(v) for v in values)
    n = len(xs)
    total = sum(xs)
    if n == 0 or total < 1e-15:
        return 0.0
    weighted = sum((i + 1) * x for i, x in enumerate(xs))
    return 2.0 * weighted / (n * total) - (n + 1.0) / n


def effective_energy_ratio(values: Sequence[float]) -> float:
    """有效能量元素比例（参与比 / M）。

    1 表示能量均匀摊在所有元素上；越小表示越少元素主导。
    """
    powers = [v * v for v in values]
    s1 = sum(powers)
    s2 = sum(p * p for p in powers)
    n = len(values)
    if n == 0 or s2 < 1e-18:
        return 0.0
    return (s1 * s1 / s2) / n


def energy_curve_desc(values: Sequence[float]) -> List[float]:
    """返回长度 M+1 的累计平方能量比例，第 k 项是 top-k 能量份额。"""
    powers = sorted((v * v for v in values), reverse=True)
    total = sum(powers)
    if total < 1e-15:
        return [0.0] * (len(values) + 1)
    curve = [0.0]
    s = 0.0
    for p in powers:
        s += p
        curve.append(s / total)
    return curve


def min_k_for_energy(values: Sequence[float], target: float = 2.0 / 3.0) -> int:
    """达到 target 平方能量所需的最少 top-k 元素数。"""
    curve = energy_curve_desc(values)
    for k, e in enumerate(curve):
        if e >= target:
            return k
    return len(values)


def energy_captured_by_topk(values: Sequence[float], k: int) -> float:
    """top-k 元素承载的平方能量比例。"""
    k = max(0, min(k, len(values)))
    powers = sorted((v * v for v in values), reverse=True)
    total = sum(powers)
    if total < 1e-15:
        return 0.0
    return sum(powers[:k]) / total


def energy_captured_by_prefix(values: Sequence[float], k: int) -> float:
    """原始顺序前 k 个位置承载的能量比例，用来检验“数据是否天然有序”。"""
    k = max(0, min(k, len(values)))
    total = sum(v * v for v in values)
    if total < 1e-15:
        return 0.0
    return sum(v * v for v in values[:k]) / total


@dataclass
class ConcentrationResult:
    rank_mu: float
    rank_alpha: float
    physical_mu: float
    physical_alpha: float
    gini: float
    effective_energy_ratio: float
    rho_strong_model: float
    k_model: int
    k_energy_23: int
    energy_fixed_23: float
    energy_natural_23: float


def analyze_concentration(
    values: Sequence[float],
    x0: float = 0.5,
    energy_target: float = 2.0 / 3.0,
) -> ConcentrationResult:
    """把一阶矩模型、固定 2/3 元素比例、能量阈值三种口径放在一起。

    排序方向钉定为“弱→强”。文档中的 Λ(α,x0) 是弱区 [0,x0] 的权重份额，
    所以强区主部的模型元素比例是 1-Λ。若反向定义主部区间，公式等价，
    但必须在实现和块头格式里保持同一方向。
    """
    m = len(values)
    rank_mu = amplitude_mu(values)
    rank_alpha = fit_alpha_from_mu(rank_mu)
    phys_mu = physical_amplitude_mu(values)
    phys_alpha = fit_alpha_from_mu(phys_mu)
    rho_strong = 1.0 - weight_lambda(rank_alpha, x0)
    k_model = int(round(m * rho_strong))
    k_fixed = int(round(m * 2.0 / 3.0))
    return ConcentrationResult(
        rank_mu=rank_mu,
        rank_alpha=rank_alpha,
        physical_mu=phys_mu,
        physical_alpha=phys_alpha,
        gini=gini_coefficient(values),
        effective_energy_ratio=effective_energy_ratio(values),
        rho_strong_model=rho_strong,
        k_model=k_model,
        k_energy_23=min_k_for_energy(values, energy_target),
        energy_fixed_23=energy_captured_by_topk(values, k_fixed),
        energy_natural_23=energy_captured_by_prefix(values, k_fixed),
    )


# ---------------------------------------------------------------------------
# 4. 量化与率失真
# ---------------------------------------------------------------------------


@dataclass
class Distortion:
    mse: float
    rel_rmse: float
    snr_db: float
    max_abs_err: float


def distortion(original: Sequence[float], reconstructed: Sequence[float]) -> Distortion:
    m = len(original)
    if m != len(reconstructed):
        raise ValueError("长度不一致")
    err_sq = 0.0
    sig_sq = 0.0
    max_err = 0.0
    for a, b in zip(original, reconstructed):
        d = a - b
        err_sq += d * d
        sig_sq += a * a
        max_err = max(max_err, abs(d))
    mse = err_sq / m
    power = sig_sq / m
    rel = math.sqrt(mse / power) if power > 1e-15 else 0.0
    if mse < 1e-18:
        snr = 90.0
    else:
        snr = 10.0 * math.log10(power / mse) if power > 1e-15 else 0.0
    return Distortion(mse=mse, rel_rmse=rel, snr_db=snr, max_abs_err=max_err)


def _quantize_one(v: float, bits: int, scale: float) -> float:
    if bits <= 0 or scale < 1e-15:
        return 0.0
    qmax = (1 << (bits - 1)) - 1
    z = v / scale
    q = int(math.floor(z * qmax + 0.5))
    q = max(-qmax - 1, min(qmax, q))
    return q / qmax * scale


def quantize_uniform(
    values: Sequence[float],
    bits: int,
    scale_bits: int = 32,
    header_bits: int = 8,
) -> Tuple[List[float], float, int]:
    """整块统一 b bit 有符号量化，共享一个 max-abs scale。"""
    m = len(values)
    scale = max((abs(v) for v in values), default=0.0)
    recon = [_quantize_one(v, bits, scale) for v in values]
    total_bits = m * bits + scale_bits + header_bits
    return recon, scale, total_bits


def quantize_split(
    values: Sequence[float],
    k_main: int,
    main_bits: int,
    residual_bits: int,
    *,
    has_position_bitmap: bool,
    scale_bits_per_group: int = 32,
    header_bits: int = 16,
) -> Tuple[List[float], int]:
    """两级精度参考 codec。

    k_main 个强元素使用 main_bits，其余使用 residual_bits（0 表示直接丢弃）。
    主部和补部各自使用组内 max-abs scale；否则全局 scale 会让小动态范围的补部
    在低 bit 下全部量化为 0。每个实际启用的组各计一个 scale 字段。

    - has_position_bitmap=True：额外计 M bit 位置位图，适用于原始顺序未排序；
    - False：假设块本身已按重要性排列，前 k_main 个就是主部，无索引成本。

    返回重构值和整块总 bit 数。
    """
    m = len(values)
    k_main = max(0, min(k_main, m))
    order = descending_order(values)

    main_indices = [order[r] for r in range(k_main)]
    low_indices = [order[r] for r in range(k_main, m)]
    main_scale = max((abs(values[i]) for i in main_indices), default=0.0)
    low_scale = max((abs(values[i]) for i in low_indices), default=0.0)

    recon = [0.0] * m
    for rank, idx in enumerate(order):
        if rank < k_main:
            recon[idx] = _quantize_one(values[idx], main_bits, main_scale)
        elif residual_bits > 0:
            recon[idx] = _quantize_one(values[idx], residual_bits, low_scale)

    data_bits = k_main * main_bits + (m - k_main) * residual_bits
    metadata_bits = header_bits
    if k_main > 0 and main_bits > 0:
        metadata_bits += scale_bits_per_group
    if residual_bits > 0 and k_main < m:
        metadata_bits += scale_bits_per_group
    if has_position_bitmap:
        metadata_bits += m
    total_bits = data_bits + metadata_bits
    return recon, total_bits


def bits_per_value(total_bits: int, m: int) -> float:
    return total_bits / m if m else 0.0


# ---------------------------------------------------------------------------
# 5. 批量实验
# ---------------------------------------------------------------------------


def _average_dicts(rows: List[Dict[str, float]]) -> Dict[str, float]:
    if not rows:
        return {}
    keys = rows[0].keys()
    return {k: sum(r[k] for r in rows) / len(rows) for k in keys}


def energy_experiment(
    block_size: int = 256,
    n_blocks: int = 120,
    seed: int = 42,
) -> Dict[str, Dict[str, object]]:
    """每种分布的集中度与 2/3 口径对比。"""
    rng = random.Random(seed)
    result: Dict[str, Dict[str, object]] = {}
    grid_x = [i / 40 for i in range(41)]

    for dist in DISTRIBUTION_NAMES:
        curves: List[List[float]] = []
        rows: List[Dict[str, float]] = []
        for _ in range(n_blocks):
            vals = generate_block(dist, block_size, rng)
            curves.append(energy_curve_desc(vals))
            c = analyze_concentration(vals)
            rows.append(
                {
                    "rank_mu": c.rank_mu,
                    "rank_alpha": c.rank_alpha,
                    "physical_mu": c.physical_mu,
                    "physical_alpha": c.physical_alpha,
                    "gini": c.gini,
                    "effective_energy_ratio": c.effective_energy_ratio,
                    "rho_model": c.rho_strong_model,
                    "k_model_ratio": c.k_model / block_size,
                    "k_energy_23_ratio": c.k_energy_23 / block_size,
                    "energy_fixed_23": c.energy_fixed_23,
                    "energy_natural_23": c.energy_natural_23,
                }
            )

        avg_curve = [sum(c[k] for c in curves) / len(curves) for k in range(block_size + 1)]
        avg = _average_dicts(rows)
        result[dist] = {
            "name": DISTRIBUTION_NAMES[dist],
            "avg": avg,
            "curve_x": grid_x,
            # 40 段抽样，避免 JSON 过大；曲线仅用于画图。
            "curve_y": [avg_curve[round(x * block_size)] for x in grid_x],
        }
    return result


def rate_distortion_experiment(
    block_size: int = 256,
    n_blocks: int = 80,
    seed: int = 7,
) -> Dict[str, object]:
    """率失真扫描。

    为控制纯 Python 运行时间，APRE 网格只扫少量代表性位宽和比例。
    """
    rng = random.Random(seed)
    uniform_bits_list = [2, 3, 4, 5, 6, 8]
    main_bits_list = [6, 8]
    low_bits_list = [0, 2, 4]
    rho_list = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 2.0 / 3.0, 0.8, 0.9]

    out: Dict[str, object] = {}

    for dist in DISTRIBUTION_NAMES:
        uniform_rows: List[Dict[str, float]] = []
        apre_bitmap_rows: List[Dict[str, float]] = []
        apre_ordered_rows: List[Dict[str, float]] = []

        # 每个参数组合跨块累计。
        uni_acc: Dict[int, List[Distortion]] = {b: [] for b in uniform_bits_list}
        bm_acc: Dict[Tuple[int, int, float], List[Tuple[Distortion, int]]] = {}
        ord_acc: Dict[Tuple[int, int, float], List[Tuple[Distortion, int]]] = {}

        for _ in range(n_blocks):
            vals = generate_block(dist, block_size, rng)

            for b in uniform_bits_list:
                recon, _, total_bits = quantize_uniform(vals, b)
                d = distortion(vals, recon)
                uni_acc[b].append(d)

            for hi in main_bits_list:
                for lo in low_bits_list:
                    for rho in rho_list:
                        k = int(round(block_size * rho))
                        key = (hi, lo, rho)

                        recon_bm, bits_bm = quantize_split(
                            vals, k, hi, lo, has_position_bitmap=True
                        )
                        bm_acc.setdefault(key, []).append(
                            (distortion(vals, recon_bm), bits_bm)
                        )

                        recon_ord, bits_ord = quantize_split(
                            vals, k, hi, lo, has_position_bitmap=False
                        )
                        ord_acc.setdefault(key, []).append(
                            (distortion(vals, recon_ord), bits_ord)
                        )

        for b in uniform_bits_list:
            ds = uni_acc[b]
            uniform_rows.append(
                {
                    "bits_per_value": b + (32 + 8) / block_size,
                    "rel_rmse": sum(d.rel_rmse for d in ds) / len(ds),
                    "snr_db": sum(d.snr_db for d in ds) / len(ds),
                    "max_abs_err": sum(d.max_abs_err for d in ds) / len(ds),
                    "quant_bits": b,
                }
            )

        for key, items in bm_acc.items():
            hi, lo, rho = key
            apre_bitmap_rows.append(_rd_row(items, hi, lo, rho, True, block_size))
        for key, items in ord_acc.items():
            hi, lo, rho = key
            apre_ordered_rows.append(_rd_row(items, hi, lo, rho, False, block_size))

        out[dist] = {
            "name": DISTRIBUTION_NAMES[dist],
            "uniform": uniform_rows,
            "apre_bitmap": apre_bitmap_rows,
            "apre_ordered": apre_ordered_rows,
            "frontier_bitmap": pareto_frontier(apre_bitmap_rows),
            "frontier_ordered": pareto_frontier(apre_ordered_rows),
            # lo=0 本质是 top-k 截断/稀疏化；lo>0 才是两级非零位宽。
            "frontier_truncate_bitmap": pareto_frontier(
                [r for r in apre_bitmap_rows if r["low_bits"] == 0]
            ),
            "frontier_multilevel_bitmap": pareto_frontier(
                [r for r in apre_bitmap_rows if r["low_bits"] > 0]
            ),
            "frontier_multilevel_ordered": pareto_frontier(
                [r for r in apre_ordered_rows if r["low_bits"] > 0]
            ),
        }

    out["meta"] = {
        "block_size": block_size,
        "n_blocks": n_blocks,
        "scale_bits_per_group": 32,
        "scale_groups_max": 2,
        "header_bits_uniform": 8,
        "header_bits_apre": 16,
        "bitmap_bits_per_block": block_size,
    }
    return out


def _rd_row(
    items: List[Tuple[Distortion, int]],
    hi: int,
    lo: int,
    rho: float,
    bitmap: bool,
    block_size: int,
) -> Dict[str, float]:
    n = len(items)
    return {
        "bits_per_value": sum(bits for _, bits in items) / n / block_size,
        "rel_rmse": sum(d.rel_rmse for d, _ in items) / n,
        "snr_db": sum(d.snr_db for d, _ in items) / n,
        "max_abs_err": sum(d.max_abs_err for d, _ in items) / n,
        "main_bits": hi,
        "low_bits": lo,
        "rho_main": rho,
        "bitmap": 1 if bitmap else 0,
    }


def pareto_frontier(rows: Sequence[Dict[str, float]]) -> List[Dict[str, float]]:
    """在 (bits/value 越小越好, rel_rmse 越小越好) 上找非支配点。"""
    frontier: List[Dict[str, float]] = []
    for i, r in enumerate(rows):
        dominated = False
        for j, q in enumerate(rows):
            if i == j:
                continue
            no_worse_bits = q["bits_per_value"] <= r["bits_per_value"] + 1e-12
            no_worse_err = q["rel_rmse"] <= r["rel_rmse"] + 1e-12
            strictly_better = (
                q["bits_per_value"] < r["bits_per_value"] - 1e-12
                or q["rel_rmse"] < r["rel_rmse"] - 1e-12
            )
            if no_worse_bits and no_worse_err and strictly_better:
                dominated = True
                break
        if not dominated:
            frontier.append(r)
    frontier.sort(key=lambda x: x["bits_per_value"])
    return frontier


def position_semantics_experiment(
    block_size: int = 256,
    n_blocks: int = 80,
    seed: int = 99,
) -> List[Dict[str, object]]:
    """展示 α 估计依赖 x 的坐标定义：排名坐标 vs 物理坐标。"""
    rng = random.Random(seed)
    rows: List[Dict[str, object]] = []

    def summarize(name: str, description: str, blocks: List[List[float]]) -> None:
        rank_mu = sum(amplitude_mu(v) for v in blocks) / len(blocks)
        phys_mu = sum(physical_amplitude_mu(v) for v in blocks) / len(blocks)
        gini = sum(gini_coefficient(v) for v in blocks) / len(blocks)
        rows.append(
            {
                "case": name,
                "description": description,
                "rank_mu": rank_mu,
                "rank_alpha": fit_alpha_from_mu(rank_mu),
                "physical_mu": phys_mu,
                "physical_alpha": fit_alpha_from_mu(phys_mu),
                "gini": gini,
            }
        )

    rank_sorted = []
    decay_left = []
    pulse = []
    shuffled = []
    for _ in range(n_blocks):
        u = generate_block("uniform", block_size, rng)
        rank_sorted.append(sorted(u))

        # 能量集中在物理块开头，随后指数衰减，加少量噪声避免全零尾部。
        decay_left.append(
            _normalize(
                [
                    math.exp(-4.0 * i / (block_size - 1)) + 0.02 * rng.random()
                    for i in range(block_size)
                ]
            )
        )

        center = rng.uniform(0.2, 0.8)
        width = rng.uniform(0.03, 0.12)
        pulse.append(
            _normalize(
                [
                    math.exp(-((i / (block_size - 1) - center) ** 2) / (2 * width**2))
                    + 0.01 * rng.random()
                    for i in range(block_size)
                ]
            )
        )

        shuffled.append(generate_block("powerlaw", block_size, rng))

    summarize(
        "排序后的均匀幅度",
        "x 是弱→强排名；排序后幅度天然递增，rank α 为正，但这不代表异常重尾。",
        rank_sorted,
    )
    summarize(
        "物理位置衰减",
        "x 是时间/频率位置；physical α<0 正确表示能量偏在块前端，rank α 仍只反映排名形状。",
        decay_left,
    )
    summarize(
        "随机位置脉冲",
        "脉冲中心随机，平均 physical μ≈0.5，但块内仍然高度集中；一阶矩无法描述峰宽和尾部。",
        pulse,
    )
    summarize(
        "随机顺序重尾",
        "大幅值位置被打乱，physical μ≈0.5；若需要位置位图，集中度仍可由 rank 指标测量。",
        shuffled,
    )
    return rows


def block_size_experiment(
    sizes: Sequence[int] = (64, 128, 256, 512, 1024, 2048),
    n_blocks: int = 60,
    seed: int = 11,
) -> Dict[str, List[Dict[str, float]]]:
    """块大小对元数据摊薄和能量集中度的影响。"""
    rng = random.Random(seed)
    rows: List[Dict[str, float]] = []
    for m in sizes:
        energy_23: List[float] = []
        for _ in range(n_blocks):
            vals = generate_block("powerlaw", m, rng)
            k = int(round(m * 2.0 / 3.0))
            energy_23.append(energy_captured_by_topk(vals, k))
        rows.append(
            {
                "block_size": m,
                # 上限：主/补两个 scale + APRE 头 + 位置位图；丢弃补部时实际更少。
                "metadata_per_value": (64 + 16 + m) / m,
                "bitmap_per_value": m / m,
                "fixed23_energy": sum(energy_23) / len(energy_23),
            }
        )
    return {"powerlaw": rows}


def run_all(
    block_size: int = 256,
    rd_blocks: int = 80,
    energy_blocks: int = 120,
) -> Dict[str, object]:
    """跑完整实验，返回可 JSON 序列化的结果。"""
    return {
        "meta": {
            "block_size": block_size,
            "rd_blocks": rd_blocks,
            "energy_blocks": energy_blocks,
            "note": "合成数据仅用于证伪实现假设，不代表真实传感器/模型分布。",
        },
        "math": verify_math(),
        "energy": energy_experiment(block_size, energy_blocks),
        "position_semantics": position_semantics_experiment(block_size, min(energy_blocks, 80)),
        "rate_distortion": rate_distortion_experiment(block_size, rd_blocks),
        "block_size": block_size_experiment(),
    }


if __name__ == "__main__":
    # 最简单的冒烟运行：python apre_sim.py
    import json

    results = run_all(block_size=128, rd_blocks=20, energy_blocks=30)
    print(json.dumps(results["math"], ensure_ascii=False, indent=2))
    print("冒烟运行完成。完整报告请运行 run_report.py。")
