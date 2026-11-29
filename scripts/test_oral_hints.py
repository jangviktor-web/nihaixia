#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""真实患者口语回归：用 formula_oral_hints 的短句锁住已通的入口。

本文件是独立诊断脚本，不被 nishi_retrieve.py 导入，不参与运行时。
- STRICT：当前应通过的硬断言；失败则退出 1。
- KNOWN_GAPS：真实口语但暂未打通；只报告，不阻塞，作为下一轮补词清单。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nishi_retrieve as n


STRICT = [
    {
        "q": "手脚冰冷到手肘和膝盖。",
        "terms": ["四肢厥逆"],
        "formula": "四逆汤",
    },
    {
        "q": "心里烦躁，翻来覆去睡不着。",
        "terms": ["虚烦不得眠"],
        "formula": "栀子豉汤",
    },
    {
        "q": "躺下就憋醒，只能坐着。",
        "terms": ["但坐不得眠"],
        "formula": "皂荚丸",
    },
    {
        "q": "咳得气往上冲。",
        "terms": ["咳逆上气"],
        "formula": "皂荚丸",
    },
    {
        "q": "吃东西就想吐。",
        "terms": ["食谷欲呕"],
        "formula": "吴茱萸汤",
    },
    {
        "q": "憋气喘不过来。",
        "terms": ["不得息"],
        "formula": "葶苈大枣泻肺汤",
    },
    {
        "q": "水一喝就吐。",
        "terms": ["水入则吐"],
        "formula": "五苓散",
    },
    {
        "q": "发高烧，胡言乱语。",
        "terms": ["谵语"],
        "formula": None,
    },
    {
        "q": "突然怕冷，盖几层被子也冷。",
        "terms": ["恶寒"],
        "formula": None,
    },
    {
        "q": "饿但不想吃。",
        "terms": ["饥而不欲食"],
        "formula": None,
    },
    {
        "q": "气往喉咙冲。",
        "terms": ["气上冲咽喉"],
        "formula": None,
    },
    {
        "q": "长期失眠怎么办？",
        "terms": ["虚劳虚烦不得眠"],
        "formula": "酸枣仁汤",
    },
    {
        "q": "脖子后面僵硬。",
        "terms": ["项背强几几"],
        "formula": None,
    },
    {
        "q": "整个后背僵硬。",
        "terms": ["项背强几几"],
        "formula": None,
    },
    {
        "q": "一滴汗都发不出来。",
        "terms": ["无汗"],
        "formula": None,
    },
]

KNOWN_GAPS = [
    "脖子后面和整个后背僵硬得不得了，转头都困难，肩膀好沉。身上一直冒虚汗，一吹风就觉得冷。",
    "感觉脖子后面和整个后背僵硬得转不开，皮肤干巴巴的没汗。",
    "一滴汗都发不出来，怕冷。",
    "拉肚子拉个不停，大便奇臭无比，一边喘气一边出汗。",
    "大便很硬，好几天没通了。",
    "肚子胀满得厉害。",
    "胸口闷得慌，像压了一块大石头。",
    "小便解不畅。",
    "身上发黄像橘子皮。",
    "皮肤干得像蛇皮。",
    "喉咙里像水鸡叫。",
    "身上发烫，但特别怕冷。",
]


def check(case):
    q = case["q"]
    r = n.prepare(q)
    terms = n.symptom_terms(q)
    missing = [t for t in case["terms"] if t not in terms]
    if missing:
        return "缺术语 {}；实际 {}".format(missing, terms), r
    if case["formula"] and case["formula"] not in r["formulas"]:
        return "缺方 {}；实际 {}".format(case["formula"], r["formulas"]), r
    return None, r


def main():
    failed = 0
    print("=== 患者口语 strict ===")
    for case in STRICT:
        err, r = check(case)
        if err:
            failed += 1
            print("FAIL", case["q"], "|", err)
        else:
            print("OK  ", case["q"], "| terms=", n.symptom_terms(case["q"]), "| formulas=", r["formulas"][:4])

    print("\n=== 已知缺口（不阻塞） ===")
    for q in KNOWN_GAPS:
        r = n.prepare(q)
        print("GAP ", q)
        print("     terms=", n.symptom_terms(q), "| top3=", [h["title"][:30] for h in r["classics"][:3]])

    print("\n结果：strict {}/{} 通过，known gaps {}".format(
        len(STRICT) - failed, len(STRICT), len(KNOWN_GAPS)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
