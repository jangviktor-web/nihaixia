#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""112 方数据完整性回归（五要素）。

对应 references/audit/fangji_112.txt 的审计口径：
方名 + 组成（含剂量） + 条文出处 + 主治 + 倪师解读。

用法：python -B scripts/test_formula_coverage.py
退出码：0 = 全合格；1 = 有缺失
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
LIST = ROOT / "references" / "audit" / "fangji_112.txt"

# 清单用名 → 库内实际名（词序/简称差异，非真缺失）
ALIAS = {
    "桂枝加厚朴杏子汤": "桂枝加厚朴杏仁汤",
    "茯苓桂枝白术甘草汤": "苓桂术甘汤",
    "麻黄杏仁甘草石膏汤": "麻杏甘石汤",
    "蜜煎导方": "蜜煎方",
    "去桂加白术汤": "白术附子汤",
    "旋覆代赭汤": "旋覆代赭石汤",
    "理中丸": "理中汤",
    "桂枝去芍药加蜀漆牡蛎龙骨救逆汤": "桂枝去芍药加蜀漆龙骨牡蛎救逆汤",
}


def load_names():
    lines = [l for l in LIST.read_text(encoding="utf-8").splitlines() if l.strip()]
    return [x.strip() for x in lines[4].split(",") if x.strip()]


def main():
    names = load_names()
    formulas = json.loads((DATA / "formulas.json").read_text(encoding="utf-8"))
    flist = formulas.get("formulas") if isinstance(formulas, dict) else formulas
    by_name = {f["name"]: f for f in flist}
    index = json.loads((DATA / "formula_index.json").read_text(encoding="utf-8"))

    bad = []
    for raw in names:
        name = ALIAS.get(raw, raw)
        f = by_name.get(name)
        if not f:
            bad.append((raw, "库内无此方"))
            continue
        miss = []
        if not f.get("components"):
            miss.append("组成")
        if not f.get("indication"):
            miss.append("主治")
        if not f.get("explanation"):
            miss.append("倪师解读")
        if not f.get("dosage"):
            miss.append("煎法")
        # 出处：formula_index 里要有该方（只算有经典条号的）
        if not index.get(name):
            miss.append("条文出处")
        if miss:
            bad.append((raw, "缺" + "/".join(miss)))

    total = len(names)
    ok = total - len(bad)
    print(f"112 方五要素：合格 {ok}/{total} = {ok / total:.0%}")
    if bad:
        print(f"不合格 {len(bad)} 首：")
        for n, why in bad:
            print(f"  ✗ {n} —— {why}")
        return 1
    print("全部合格（组成/主治/倪师解读/煎法/条文出处 五要素齐全）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
