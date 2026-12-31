# APRE 仿真实验

这是“解析比例主补编码（Analytic Principal-Residual Encoding, APRE）”的可运行证伪原型，不把 `2/3` 当作预设最优常数。

> **仓库定位：独立实验，不是 BRM 主干。**  
> BRM（基准残差均值法）解决的是“平均值怎么拆成基准和残差来算”；APRE 探索的是“一个数据块里的主部/补部如何分配位宽和元数据”。两者只共享“残差”这个词和中心化直觉，不是同一个恒等式，也不共用 `brm/` 代码。

## 文件

| 文件 | 作用 |
|---|---|
| [`source/apre-final.html`](source/apre-final.html) | APRE 原始方法文档导出件（2026-12-31 版），原样存档 |
| `apre_sim.py` | 零第三方依赖：数学核验、合成数据、α/集中度估计、量化与率失真实验 |
| `run_report.py` | 跑完整实验并生成 `results.json` 和 `apre_report.html` |
| `report.py` | HTML/SVG 报告渲染 |
| [`apre_report.html`](apre_report.html) | 已生成的静态报告，双击即可打开 |
| [`APRE仿真.ipynb`](APRE仿真.ipynb) | 逐格演示，可改参数；需要 Jupyter/IPython |
| `results.json` | 全部聚合结果，便于复查或自行画图 |

## 与 BRM 数学文档的边界

- APRE 引用的

  \[
  \lim_{n\to\infty}\frac{1}{n}\sum_{k=1}^{n}\sqrt{k/n}=\int_0^1\sqrt{x}\,dx=\frac23
  \]

  是**黎曼和/积分极限**。它不是“平均数切细后收敛”：有限个数据的平均值没有可缩的步长，这一点 BRM 在 [`theory/06`](../../theory/06-与微积分的关系.md) 已明确修正。
- `2/3 + 1/3 = 1` 来自 \(y=\sqrt{x}\) 与 \(y=x^2\) 互为反函数的面积互补，是**跨幂次的比例借用**，不是同一个 BRM 残差公式推出的主补分配。
- `apre_sim.verify_math()` 只核验 APRE 自己引用的极限、指数权重 \(\Lambda\)、均值函数 \(L(\alpha)\) 和跨块取整累积器；BRM 的恒等式与定点余数测试仍在 [`brm/tests`](../../brm/tests/)，两套测试不互相替代。
- APRE 的“主部/补部”“块头”“位图”“量化误差”属于编码工程口径；BRM 的 \(A,q,r\) 是均值算术里的基准、商和余数，不能直接对号入座。

## 运行

```powershell
python run_report.py
```

快速冒烟：

```powershell
python run_report.py --block-size 128 --rd-blocks 30 --energy-blocks 40
```

Notebook：

```powershell
jupyter notebook "APRE仿真.ipynb"
```

## 真实数据

```python
from apre_sim import load_csv_values, chunk_values

values = load_csv_values("data.csv", column="voltage")
blocks = chunk_values(values, 256)
```

`.npy` 文件使用 `load_npy_values()`，该函数需要本机安装 `numpy`。

## 口径提醒

- 位置位图、共享 scale、块头都计入 bit/值。
- `b_lo=0` 是 top-k 截断，不等同于保留低精度补部。
- 排名坐标的 α 与物理位置坐标的 α 不是同一个指标。
- 基尼系数、能量累积曲线和有效能量元素数，比单一 α 更适合判断块内集中度。
- 重构误差不能替代模型准确率、控制偏差等下游任务指标。
- 本实验不构成专利 FTO 结论，也不是硬件算力/延迟实测。
