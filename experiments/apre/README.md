# APRE 仿真实验

这是“解析比例主补编码（APRE）”的可运行证伪原型，不把 `2/3` 当作预设最优常数。

## 文件

| 文件 | 作用 |
|---|---|
| `apre_sim.py` | 零第三方依赖：数学核验、合成数据、α/集中度估计、量化与率失真实验 |
| `run_report.py` | 跑完整实验并生成 `results.json` 和 `apre_report.html` |
| `report.py` | HTML/SVG 报告渲染 |
| `APRE仿真.ipynb` | 逐格演示，可改参数；需要 Jupyter/IPython |
| `apre_report.html` | 已生成的静态报告，双击即可打开 |
| `results.json` | 全部聚合结果，便于复查或自行画图 |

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
- 重构误差不能替代模型准确率、控制偏差等下游任务指标。
