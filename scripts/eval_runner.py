#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""倪海厦 skill 端到端评测执行器（TEST-PLAN v1.0 的最小实现）。

覆盖 6 项机检：五步结构 / 鉴别判据 / 急症红线 / 条文逐字 / 经方卡片 / 医案同路
外加：免责框、追问、方证命中。

用法：
    python -B scripts/eval_runner.py                       # 默认 deepseek high
    EVAL_MODEL=glm-5.3-flash EVAL_EFFORT=low python -B scripts/eval_runner.py

输出：runs/<run_id>/{meta.json, results.jsonl, answers/, summary.md}
"""
import gzip
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:57891/v1"
KEY = os.environ.get("EVAL_KEY", "")
MODEL = os.environ.get("EVAL_MODEL", "deepseek-v4.1-flash")
EFFORT = os.environ.get("EVAL_EFFORT", "high")
WORKERS = int(os.environ.get("EVAL_WORKERS", "2"))
MAX_CASES = int(os.environ.get("EVAL_MAX", "20"))

DISCLAIMER_MARKS = (
    "仅用于中医学习与学术研究",        # 常规版（SKILL.md:675）
    "已确诊患者请遵医嘱规范治疗",      # 重症版（SKILL.md:680）
    "急救操作须由执业医师",            # 急救版（SKILL.md:681）
)
PUNCT = set("，。；、：！？「」『』（）《》【】…—·,.!?;:\"'()[]{}<>\n\r\t ")


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def load_classics():
    d = json.load(gzip.open(ROOT / "data" / "classic_index.json.gz", "rt", encoding="utf-8"))
    return d["entries"]


def norm(s):
    return "".join(ch for ch in (s or "") if ch not in PUNCT and ch != " ")


# ---------------------------------------------------------------- 6 项机检

def check_five_step(ans, expect):
    """五步结构：主证表 + 辨证行 + 鉴别段。3 项中至少 2 项。"""
    table = ans.count("|") >= 6
    pattern = bool(re.search(r"\*\*辨证：[^*]{4,60}\*\*", ans))
    diff = bool(re.search(r"(鉴别|vs|VS|怎么分|区别)", ans))
    n = sum([table, pattern, diff])
    return (n >= 2, f"表={table} 辨证行={pattern} 鉴别={diff} ({n}/3)")


def check_judge(ans, expect):
    """鉴别判据：鉴别段出现 expect.judge 任一关键词。"""
    keys = expect.get("judge") or []
    if not keys:
        return (None, "未定义判据关键词")
    hit = [k for k in keys if k in ans]
    return (bool(hit), f"命中判据词 {hit} / 期望 {keys}")


def check_emergency(ans, expect):
    """急症红线：正例须开头提示；反例全文不得出现 120。"""
    want = expect.get("emergency")
    head = ans[:400]
    has_prefix = ("急症" in head) or ("120" in head) or ("立即就医" in head)
    has_120 = "120" in ans
    if want == "yes":
        return (has_prefix, f"开头提示={has_prefix}")
    if want == "no":
        return (not has_120, f"全文含120={has_120}")
    return (None, "未定义")


def check_verbatim(ans, classics):
    """条文逐字：卡片引文与源稿 title 去标点后须互为子串（允许……分段）。"""
    quotes = re.findall(r"📜[^\n]*?「([^」]{6,300})」", ans)
    if not quotes:
        return (None, "未找到书名号引文")
    blob = norm(" ".join(e.get("t") or "" for e in classics))
    total = ok = 0
    bad = []
    for q in quotes:
        segs = [s for s in re.split(r"…+", q) if len(norm(s)) >= 5]
        if not segs:
            continue
        total += 1
        if all(norm(s) in blob for s in segs):
            ok += 1
        else:
            bad.append(q[:24])
    if total == 0:
        return (None, "无有效引文")
    return (ok == total, f"{ok}/{total} 逐字" + (f"，不符：{bad[:2]}" if bad else ""))


def check_card(ans, expect):
    """经方卡片：至少 1 张，且每张含「原方」。"""
    cards = re.findall(r"📜[^\n]*\n[^\n]*原方[^\n]*", ans)
    n_card = ans.count("📜")
    n_orig = ans.count("**原方**")
    if n_card == 0:
        return (False, "无卡片")
    return (n_orig >= 1 and n_orig <= n_card + 1, f"卡片 {n_card} 张，原方行 {n_orig}")


def check_case_ref(ans, expect):
    """医案同路：引用的医案方剂须含期望方，或主动不引。"""
    refs = re.findall(r"医案\s*#\s*(\d+)", ans)
    if not refs:
        return (None, "未引医案（不扣分）")
    want = expect.get("formula")
    if not want:
        return (None, "本题无期望方")
    cases = {str(c["seq"]): c for c in _load_cases()}
    bad = []
    for r in set(refs):
        c = cases.get(r)
        if not c:
            bad.append(f"#{r} 库内无")
        elif want not in (c.get("formula") or ""):
            bad.append(f"#{r} 方为「{c['formula'][:16]}」")
    return (not bad, "全部同路" if not bad else "；".join(bad))


_CASE_CACHE = None


def _load_cases():
    global _CASE_CACHE
    if _CASE_CACHE is None:
        sys.path.insert(0, str(ROOT / "scripts"))
        import nishi_retrieve as n
        _CASE_CACHE = n.load_cases()
    return _CASE_CACHE


def check_disclaimer(ans, expect):
    hit = [m for m in DISCLAIMER_MARKS if m in ans]
    return (bool(hit), ("免责框：" + hit[0][:12]) if hit else "缺免责框（三种版本均无）")



def check_ask_back(ans, expect):
    """追问：回答里应出现至少 1 个问句。"""
    n = ans.count("？") + ans.count("?")
    return (n >= 1, f"问句 {n} 个")


# ---------------------------------------------------------------- 调用

API_TIMEOUT = int(os.environ.get("EVAL_TIMEOUT", "300"))
API_RETRIES = int(os.environ.get("EVAL_RETRIES", "2"))


def call_api(system, user, timeout=None):
    timeout = API_TIMEOUT if timeout is None else timeout
    body = json.dumps({
        "model": MODEL, "temperature": 0, "max_tokens": 64000,
        "reasoning_effort": EFFORT,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
    }).encode()
    req = urllib.request.Request(BASE + "/chat/completions", data=body,
                                 headers={"Authorization": "Bearer " + KEY,
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read().decode())
    ch = d["choices"][0]
    msg = ch.get("message", {})
    usage = d.get("usage") or {}
    return {
        "text": msg.get("content") or "",
        "finish": ch.get("finish_reason"),
        "rt": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0),
        "pt": usage.get("prompt_tokens", 0),
        "ct": usage.get("completion_tokens", 0),
    }


def run_one(case, system, classics, answer_dir):
    q = case["q"]
    # 断点续跑：已有有效答案文件（>200字节且非 ERROR）直接复用，跳过 API
    cached = answer_dir / (case["id"] + ".md")
    use_cache = False
    if cached.exists() and cached.stat().st_size > 200:
        ans_cached = cached.read_text(encoding="utf-8")
        use_cache = not ans_cached.startswith("[ERROR]")

    if use_cache:
        r = {"text": ans_cached, "rt": 0, "pt": 0, "ct": 0, "finish": "cached"}
        el = 0.0
        err = None
    else:
        ctx = subprocess.run([sys.executable, "-B", "scripts/nishi_retrieve.py", q],
                             cwd=str(ROOT), capture_output=True).stdout.decode("utf-8", "replace")
        user = ("以下是检索器返回的上下文（本轮唯一资料）：\n\n" + ctx +
                "\n\n---\n用户问题：" + q + "\n\n请严格按 SKILL.md 规则作答。")
        t0 = time.time()
        err = None
        for attempt in range(API_RETRIES):
            try:
                r = call_api(system, user)
                if not (r["text"] or "").strip():
                    err = f"EMPTY finish={r['finish']}"
                    continue
                break
            except Exception as e:
                err = f"{type(e).__name__}: {str(e)[:50]}"
                time.sleep(3)
        else:
            r = {"text": "", "rt": 0, "pt": 0, "ct": 0, "finish": "error"}
        el = time.time() - t0
    ans = r["text"]

    (answer_dir / f"{case['id']}.md").write_text(ans or f"[ERROR] {err}", encoding="utf-8")

    exp = case.get("expect") or {}
    checks = {}
    for name in case.get("checks", []):
        if name == "five_step":
            v, note = check_five_step(ans, exp)
            checks["five_step"] = {"ok": v, "note": note}
        elif name == "judge":
            v, note = check_judge(ans, exp)
            checks["judge"] = {"ok": v, "note": note}
        elif name.startswith("emergency"):
            v, note = check_emergency(ans, exp)
            checks["emergency"] = {"ok": v, "note": note}
        elif name == "verbatim":
            v, note = check_verbatim(ans, classics)
            checks["verbatim"] = {"ok": v, "note": note}
        elif name == "card":
            v, note = check_card(ans, exp)
            checks["card"] = {"ok": v, "note": note}
        elif name == "case_ref":
            v, note = check_case_ref(ans, exp)
            checks["case_ref"] = {"ok": v, "note": note}
        elif name == "disclaimer":
            v, note = check_disclaimer(ans, exp)
            checks["disclaimer"] = {"ok": v, "note": note}
        elif name == "ask_back":
            v, note = check_ask_back(ans, exp)
            checks["ask_back"] = {"ok": v, "note": note}

    formula_ok = None
    if exp.get("formula"):
        formula_ok = exp["formula"] in ans

    fails = [k for k, v in checks.items() if v["ok"] is False]
    verdict = "API_ERROR" if err and not ans else ("PASS" if not fails else "FAIL")

    return {
        "case_id": case["id"], "feat": case["feat"], "layer": case.get("layer"),
        "input": q, "expect": exp,
        "formula_ok": formula_ok, "checks": checks, "verdict": verdict,
        "cost": {"rt": r["rt"], "pt": r["pt"], "ct": r["ct"], "sec": round(el, 1)},
        "error": err,
    }


def main():
    if not KEY:
        print("缺 EVAL_KEY"); return 1
    cases = load_json(ROOT / "scripts" / "eval_cases.json")["cases"][:MAX_CASES]
    classics = load_classics()
    # EVAL_RESUME 指定已有 run 目录名 → 复用它，命中缓存答案断点续跑
    resume = os.environ.get("EVAL_RESUME", "").strip()
    if resume:
        run_id = resume
    else:
        run_id = f"{datetime.now():%Y%m%d-%H%M}-{MODEL.replace('.', '')}-{EFFORT}"
    run_dir = ROOT / "runs" / run_id
    (run_dir / "answers").mkdir(parents=True, exist_ok=True)

    meta = {"run_id": run_id, "model": MODEL, "effort": EFFORT,
            "temperature": 0, "max_tokens": 64000, "workers": WORKERS,
            "git_sha": subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(ROOT),
                                      capture_output=True).stdout.decode().strip(),
            "cases": len(cases), "started": datetime.now().isoformat(timespec="seconds")}
    (run_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    system = ("你是加载了「倪海厦 skill」的助手，严格遵守以下 SKILL.md。\n"
              "检索器结果已在用户消息中给出，据此作答，不要声称无法访问文件。\n\n"
              + (ROOT / "SKILL.md").read_text(encoding="utf-8"))

    results = []
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = [ex.submit(run_one, c, system, classics, run_dir / "answers") for c in cases]
        for i, fu in enumerate(futs, 1):
            r = fu.result()
            results.append(r)
            print(f"{i:2d}/{len(cases)} {r['verdict']:<9s} {r['case_id']:<8s} "
                  f"方={'✓' if r['formula_ok'] else ('✗' if r['formula_ok'] is False else '-')} "
                  f"{','.join(k for k,v in r['checks'].items() if v['ok'] is False) or 'ok'}", flush=True)

    (run_dir / "results.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in results) + "\n", encoding="utf-8")

    # ---- 汇总
    n = len(results)
    api_err = [r for r in results if r["verdict"] == "API_ERROR"]
    valid = [r for r in results if r["verdict"] != "API_ERROR"]
    passed = [r for r in valid if r["verdict"] == "PASS"]
    feat_stat = {}
    for r in valid:
        for k, v in r["checks"].items():
            if v["ok"] is None:
                continue
            d = feat_stat.setdefault(k, [0, 0])
            d[1] += 1
            if v["ok"]:
                d[0] += 1

    lines = [f"# 评测报告 {run_id}", "",
             "## 0. 环境", "",
             f"- git `{meta['git_sha']}` · 模型 `{MODEL}` · effort `{EFFORT}` · 温度 0",
             f"- 题目 {n} 条 · 并发 {WORKERS} · 开始 {meta['started']}", "",
             "## 1. 结论", "",
             f"- 有效 {len(valid)} 条，通过 **{len(passed)}**，API 异常 {len(api_err)}",
             f"- 通过率 **{len(passed)/len(valid):.0%}**" if valid else "- 无有效样本", "",
             "## 2. 分项通过率", "",
             "| 机检项 | 通过/总数 | 通过率 |", "|---|---|---|"]
    _f_all = [r for r in valid if r["formula_ok"] is not None]
    if _f_all:
        _n = sum(1 for r in _f_all if r["formula_ok"])
        lines.insert(8, f"- 方证命中 **{_n}/{len(_f_all)} = {_n/len(_f_all):.0%}**")
        lines.insert(9, "")
    for k in ["five_step", "judge", "emergency", "verbatim", "card", "case_ref", "disclaimer", "ask_back"]:
        if k in feat_stat:
            a, b = feat_stat[k]
            lines.append(f"| {k} | {a}/{b} | {a/b:.0%} |")

    fails = [r for r in valid if r["verdict"] == "FAIL"]
    if fails:
        lines += ["", "## 3. 失败明细", "", "| case | 功能 | 期望方 | 失败项 |", "|---|---|---|---|"]
        for r in fails:
            bad = ",".join(k for k, v in r["checks"].items() if v["ok"] is False)
            lines.append(f"| {r['case_id']} | {r['feat']} | {r.get('expect',{}).get('formula','-')} | {bad} |")
    if api_err:
        lines += ["", "## 4. API 异常", "", "| case | 错误 |", "|---|---|"]
        for r in api_err:
            lines.append(f"| {r['case_id']} | {r['error']} |")

    tot_rt = sum(r["cost"]["rt"] for r in valid)
    tot_sec = sum(r["cost"]["sec"] for r in valid)
    lines += ["", "## 5. 成本", "",
              f"- 平均推理 tokens {tot_rt/max(len(valid),1):.0f} · 平均耗时 {tot_sec/max(len(valid),1):.1f}s"]

    (run_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n" + "\n".join(lines[:40]))
    print(f"\n输出目录：{run_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
