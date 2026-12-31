"""运行 APRE 全部仿真并生成单文件 HTML 报告。

用法：
    python run_report.py
可选：
    python run_report.py --block-size 128 --rd-blocks 40 --energy-blocks 60
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from apre_sim import run_all
from report import render_html


def main() -> None:
    parser = argparse.ArgumentParser(description="APRE 仿真报告生成器")
    parser.add_argument("--block-size", type=int, default=256)
    parser.add_argument("--rd-blocks", type=int, default=80)
    parser.add_argument("--energy-blocks", type=int, default=120)
    args = parser.parse_args()

    here = Path(__file__).resolve().parent
    results = run_all(
        block_size=args.block_size,
        rd_blocks=args.rd_blocks,
        energy_blocks=args.energy_blocks,
    )

    json_path = here / "results.json"
    html_path = here / "apre_report.html"

    json_path.write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    html_path.write_text(render_html(results), encoding="utf-8")

    print(f"已写入: {json_path}")
    print(f"已写入: {html_path}")


if __name__ == "__main__":
    main()
