#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""模型 × 思考强度 矩阵评测（串行，避免限流）。

4 模型 × 3 档 × 20 题 = 240 次调用，单并发。

用法：EVAL_KEY=... python -B scripts/eval_matrix.py
结果：runs/ 下 12 个 run 目录 + runs/MATRIX.md 汇总
"""
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS = ["deepseek-v4.1-flash", "glm-5.3-flash", "glm-5.4", "space-bunny"]
EFFORTS = ["low", "high", "max"]


def run_one(model, effort):
    env = os.environ.copy()
    env.update(EVAL_MODEL=model, EVAL_EFFORT=effort, EVAL_WORKERS="1")
    t0 = time.time()
    p = subprocess.run([sys.executable, "-B", "scripts/eval_runner.py"],
                       cwd=str(ROOT), env=env, capture_output=True)
    out = p.stdout.decode("utf-8", "replace")
    m = re.search(r"通过率 \*\*(\d+)%", out)
    f = re.search(r"方证命中 \*\*(\d+/\d+)", out)
    run_dir = None
    mm = re.search(r"输出目录：(.+)", out)
    if mm:
        run_dir = mm.group(1).strip()
    return {"model": model, "effort": effort,
            "pass_rate": int(m.group(1)) if m else None,
            "formula": f.group(1) if f else "-",
            "sec": round(time.time() - t0, 1),
            "run_dir": run_dir,
            "stderr": p.stderr.decode("utf-8", "replace")[-200:] if p.returncode else ""}


def main():
    print(f"开始 {datetime.now():%Y-%m-%d %H:%M} · {len(MODELS)}×{len(EFFORTS)} 组 × 20 题 = {len(MODELS)*len(EFFORTS)*20} 次", flush=True)
    rows = []
    t_all = time.time()
    for i, model in enumerate(MODELS, 1):
        for j, effort in enumerate(EFFORTS, 1):
            print(f"[{i}/{len(MODELS)}-{j}/{len(EFFORTS)}] {model} / {effort} ...", flush=True)
            r = run_one(model, effort)
            rows.append(r)
            print(f"    → 通过率 {r['pass_rate']}% · 方证 {r['formula']} · {r['sec']}s", flush=True)
            if r["stderr"]:
                print("    stderr:", r["stderr"], flush=True)

    lines = ["# 模型 × 思考强度 矩阵", "",
             f"生成于 {datetime.now():%Y-%m-%d %H:%M} · 20 题/组 · 单并发 · 总耗时 {(time.time()-t_all)/60:.0f} 分钟", "",
             "| 模型 | low | high | max | 极差 |", "|---|---|---|---|---|"]
    for model in MODELS:
        cells = []
        vals = []
        for effort in EFFORTS:
            r = next((x for x in rows if x["model"] == model and x["effort"] == effort), None)
            if r and r["pass_rate"] is not None:
                cells.append(f"{r['pass_rate']}%")
                vals.append(r["pass_rate"])
            else:
                cells.append("—")
        spread = f"{max(vals)-min(vals)}pp" if len(vals) >= 2 else "—"
        lines.append(f"| {model} | " + " | ".join(cells) + f" | {spread} |")

    lines += ["", "## 明细", "",
              "| 模型 | 档位 | 通过率 | 方证命中 | 耗时 | run_id |", "|---|---|---|---|---|---|"]
    for r in rows:
        rid = Path(r["run_dir"]).name if r["run_dir"] else "-"
        lines.append(f"| {r['model']} | {r['effort']} | {r['pass_rate']}% | {r['formula']} | {r['sec']}s | {rid} |")

    (ROOT / "runs" / "MATRIX.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
