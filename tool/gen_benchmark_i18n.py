#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""为 README 四语生成对应语言的 benchmark 图。

用法：python -B tool/gen_benchmark_i18n.py
输出：docs/benchmark-versions_{zh,en,ja,ko}.svg
      docs/benchmark-test-record_{zh,en,ja,ko}.svg
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

# 各语言字体栈（GitHub 渲染按用户系统解析，必须给足回退）
FONT = {
    "zh": "system-ui,-apple-system,'Segoe UI','Microsoft YaHei',sans-serif",
    "en": "system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif",
    "ja": "system-ui,-apple-system,'Hiragino Sans','Yu Gothic','Noto Sans JP','Microsoft YaHei',sans-serif",
    "ko": "system-ui,-apple-system,'Malgun Gothic','Apple SD Gothic Neo','Noto Sans KR','Microsoft YaHei',sans-serif",
}
MONO = "ui-monospace,SFMono-Regular,Consolas,monospace"

# ---------------------------------------------------------------- 三版本演进图
V_TEXTS = {
"倪海厦 Skill 三版本演进": {
    "en": "Ni Haixia Skill: Three-Version Evolution",
    "ja": "倪海厦 Skill 三バージョンの進化",
    "ko": "倪海厦 Skill 세 버전의 진화"},
"从「看得懂」到「查得证」到「不出错」——每版附改动、实测与遗留，均可复跑": {
    "en": "From readable to verifiable to accurate — changes, measurements and open gaps for each version",
    "ja": "「読める」から「照合できる」、「間違えない」へ——各版の変更・実測・残課題を収録、すべて再現可能",
    "ko": "'읽힌다'에서 '대조된다', '틀리지 않는다'로 — 각 버전의 변경·실측·남은 과제 수록, 모두 재현 가능"},
"看得懂": {"en": "Readable", "ja": "読める", "ko": "읽힌다"},
"输出格式折中版": {"en": "Output format, balanced edition", "ja": "出力形式の折衷版", "ko": "출력 형식 절충판"},
"关键改动": {"en": "Key changes", "ja": "主な変更", "ko": "주요 변경"},
"· 口语开场 + 鉴别清单 + 断言收束": {
    "en": "· Colloquial opening + differentials + firm close",
    "ja": "· 口語の導入＋鑑別リスト＋断定的な締め",
    "ko": "· 구어 도입 + 감별 목록 + 단정적 마무리"},
"· 表格完整性铁律：行不合并": {
    "en": "· Table completeness rule: never merge rows",
    "ja": "· 表の完全性鉄則：行をまとめない",
    "ko": "· 표 완전성 철칙: 행을 합치지 않음"},
"· 辨证行统一模板 + 经方卡片": {
    "en": "· Unified syndrome line + classic formula cards",
    "ja": "· 弁証行の統一テンプレート＋経方カード",
    "ko": "· 변증 행 통일 템플릿 + 경방 카드"},
"· 篇幅抑制：禁罗列方名、禁补全": {
    "en": "· Length control: no formula-name dumps, no padding",
    "ja": "· 分量抑制：方名の羅列禁止・補完禁止",
    "ko": "· 분량 억제: 방명 나열 금지, 보완 금지"},
"实测依据": {"en": "Measured evidence", "ja": "実測の根拠", "ko": "실측 근거"},
"40+ 题双版本盲测": {"en": "40+ blind A/B questions", "ja": "40 問以上の二版盲検", "ko": "40문항 이상 이중 맹검"},
"折中版全胜": {"en": "balanced edition swept", "ja": "折衷版が全勝", "ko": "절충판 전승"},
"3 独立评审一致判定": {"en": "3 independent reviewers agreed", "ja": "3 名の独立評価が一致", "ko": "독립 평가 3인 일치"},
"「说明书腔」→「倪味足、重点好找」": {
    "en": "\"manual tone\" → \"Ni voice, clear points\"",
    "ja": "「説明書口調」→「倪師らしさ十分・要点が探しやすい」",
    "ko": "'설명서 말투' → '니스 어투, 요점 찾기 쉬움'"},
"解决：答案不好读": {"en": "Solved: hard-to-read answers", "ja": "解決：読みにくい回答", "ko": "해결: 읽기 어려운 답변"},
"遗留：出处未强制校验": {"en": "Open: provenance not enforced", "ja": "残課題：出典の強制検証なし", "ko": "남은 과제: 출처 강제 검증 없음"},
"查得证": {"en": "Verifiable", "ja": "照合できる", "ko": "대조된다"},
"出处纪律与可考据性": {"en": "Source discipline and verifiability", "ja": "出典規律と検証可能性", "ko": "출처 규율과 검증 가능성"},
"· 条文号只取宋本，不凭记忆补": {
    "en": "· Article numbers from Song edition only",
    "ja": "· 条文番号は宋本のみ、記憶で補わない",
    "ko": "· 조문 번호는 송본만, 기억으로 보충 금지"},
"· 溯源标记 〔讲稿·条号〕 可逐条核": {
    "en": "· Provenance tag 〔lecture·article〕, checkable",
    "ja": "· 出典タグ〔講稿・条番号〕で一条ずつ照合可能",
    "ko": "· 출처 태그〔강의·조번호〕로 한 조씩 대조 가능"},
"· 出处审计挑出无据方名": {
    "en": "· Citation audit flags unsourced formulas",
    "ja": "· 出典監査で根拠のない方名を抽出",
    "ko": "· 출처 감사로 근거 없는 방명 추출"},
"· 否定词/方位词进 priority 档": {
    "en": "· Negation/location terms enter the priority tier",
    "ja": "· 否定語・方角語を priority 層へ",
    "ko": "· 부정어/방위어를 priority 등급으로"},
"口语召回 holdout": {"en": "Colloquial recall (holdout)", "ja": "口語召回 holdout", "ko": "구어 회수 holdout"},
"考据陷阱判据": {"en": "Provenance-trap tests", "ja": "考証トラップ判定", "ko": "고증 함정 판정"},
"3 轮 agent：v3 全通过": {"en": "3 agent rounds: v3 all passed", "ja": "3 ラウンドの agent：v3 全通過", "ko": "agent 3라운드: v3 전부 통과"},
"讲课编号 0 残留、无伪造引语": {
    "en": "Zero lecture-number leakage, no fabricated quotes",
    "ja": "講義番号の残存 0、偽引用なし",
    "ko": "강의 번호 잔존 0, 위조 인용 없음"},
"解决：出处对不上": {"en": "Solved: unmatched citations", "ja": "解決：出典が合わない", "ko": "해결: 출처 불일치"},
"遗留：引文逐字率仅 55.6%": {"en": "Open: verbatim rate only 55.6%", "ja": "残課題：引用逐字率わずか 55.6%", "ko": "남은 과제: 인용 축자율 55.6%뿐"},
"不出错": {"en": "Accurate", "ja": "間違えない", "ko": "틀리지 않는다"},
"五类质量缺陷修复": {"en": "Five quality defects fixed", "ja": "五類の品質欠陥を修正", "ko": "다섯 가지 품질 결함 수정"},
"· 条文逐字硬规则 + 医案同路": {
    "en": "· Verbatim quotes + same-route case citation",
    "ja": "· 条文逐字の鉄則＋医案は同系統のみ",
    "ko": "· 조문 축자 철칙 + 의안 동일 경로"},
"· 剂量统一真源 + 检索块喂值": {
    "en": "· Single dosage source + doses in retrieval",
    "ja": "· 用量の単一真源＋検索ブロックに用量を供給",
    "ko": "· 용량 단일 진원 + 검색 블록에 용량 공급"},
"· 古语/口语判据映射入 priority": {
    "en": "· Classical/colloquial criteria to priority",
    "ja": "· 古語・口語の判定語を priority 層へマッピング",
    "ko": "· 고어/구어 판정어를 priority 등급으로 매핑"},
"· 急症按症状判 + 免责纳入九查": {
    "en": "· Emergency by symptom; disclaimer in nine checks",
    "ja": "· 急症は症状で判定＋免責を九査に追加",
    "ko": "· 급증은 증상으로 판정 + 면책을 9검에 추가"},
"实测依据（改前 → 改后）": {"en": "Measured (before → after)", "ja": "実測（改前 → 改後）", "ko": "실측 (개선 전 → 후)"},
"条文引文逐字": {"en": "Verbatim quotations", "ja": "条文引用の逐字", "ko": "조문 인용 축자"},
"医案误引": {"en": "Miscited cases", "ja": "医案の誤引用", "ko": "의안 오인용"},
"剂量偏差": {"en": "Dosage deviations", "ja": "用量のずれ", "ko": "용량 편차"},
"辨证过界": {"en": "Over-reaching diagnosis", "ja": "弁証のはみ出し", "ko": "변증 과잉"},
"端到端辨方 24/27 = 88.9%": {"en": "End-to-end formula ID 24/27 = 88.9%", "ja": "エンドツーエンド弁方 24/27 = 88.9%", "ko": "엔드투엔드 변방 24/27 = 88.9%"},
"多项机检 100%（方证 14/14）": {"en": "Multiple checks 100% (formula 14/14)", "ja": "複数の機械検査 100%（方証 14/14）", "ko": "다수 기계 검사 100% (방증 14/14)"},
"解决：引文改字、医案硬配、剂量飘": {
    "en": "Solved: altered quotes, forced cases, doses",
    "ja": "解決：引用の改変・医案の無理な照合・用量のぶれ",
    "ko": "해결: 인용 변개, 의안 억지 결합, 용량 표류"},
"遗留：长句召回、三组鉴别": {"en": "Open: long-sentence recall, 3 differential pairs", "ja": "残課題：長文召回・三組の鑑別", "ko": "남은 과제: 장문 회수, 세 쌍 감별"},
"全程保持的回归基线（三版均未退步）": {
    "en": "Regression baseline held throughout (no version regressed)",
    "ja": "全期間で維持した回帰ベースライン（三版とも後退なし）",
    "ko": "전 기간 유지된 회귀 베이스라인 (세 버전 모두 후퇴 없음)"},
"辨证检索": {"en": "Syndrome retrieval", "ja": "弁証検索", "ko": "변증 검색"},
"口语召回": {"en": "Colloquial recall", "ja": "口語召回", "ko": "구어 회수"},
"方剂五要素": {"en": "Formula 5 elements", "ja": "方剤の五要素", "ko": "방제 오요소"},
"五套脚本 + selftest 14 项，任何一次改动后必须全绿；本轮 35+ 提交逐一验证，未出现退步": {
    "en": "Five suites + 14 selftest checks must stay green after every change; verified across 35+ commits this round",
    "ja": "五つのスクリプト＋selftest 14 項目は変更のたびに全緑必須。今回 35 以上のコミットで逐一検証、後退なし",
    "ko": "다섯 스크립트 + selftest 14항목은 변경 시마다 전부 통과 필수. 이번 35개 이상 커밋에서 개별 검증, 후퇴 없음"},
"诚实边界": {"en": "Honest boundaries", "ja": "正直な境界", "ko": "정직한 경계"},
"· 端到端 88.9%：3 例未命中全部是检索召回问题，模型判断零错误": {
    "en": "· End-to-end 88.9%: all 3 misses are retrieval recall — zero model judgement errors",
    "ja": "· エンドツーエンド 88.9%：3 例の未命中はすべて検索召回、モデル判断の誤りはゼロ",
    "ko": "· 엔드투엔드 88.9%: 3건 미적중 모두 검색 회수 문제, 모델 판단 오류 0"},
"· 思考强度实测：glm low 档 100%（234 tokens）→ max 档 80%（6150 tokens），更多推理不等于更准": {
    "en": "· Reasoning effort: glm low 100% (234 tokens) → max 80% (6,150 tokens). More reasoning is not more accurate",
    "ja": "· 思考強度の実測：glm low 100%（234 tokens）→ max 80%（6150 tokens）。推論量増は精度増ではない",
    "ko": "· 사고 강도 실측: glm low 100%(234 tokens) → max 80%(6,150 tokens). 추론량 증가는 정확도 증가가 아님"},
"· 免责框稳定性：同一配置多次跑在 90%–100% 波动，是最不稳的结构项": {
    "en": "· Disclaimer stability: same config varies 90–100%, the least stable structural item",
    "ja": "· 免責枠の安定性：同一設定で 90〜100% 変動、最も不安定な構造項目",
    "ko": "· 면책 박스 안정성: 동일 설정에서 90~100% 변동, 가장 불안정한 구조 항목"},
"· 已知限制：白虎汤/猪苓汤/茵陈蒿三组鉴别的召回，属检索排序机制问题，未修": {
    "en": "· Known limit: recall for Baihu Tang / Zhuling Tang / Yinchenhao Tang pairs — a ranking-mechanism issue, not fixed",
    "ja": "· 既知の制限：白虎湯・猪苓湯・茵陳蒿の三組鑑別の召回は検索順位の機構問題、未修正",
    "ko": "· 알려진 한계: 백호탕·저령탕·인진호탕 세 쌍 감별의 회수는 검색 순위 메커니즘 문제, 미수정"},
"数据来源：v2.3.1 CHANGELOG 盲测记录 / v2.3.3 CHANGELOG 验证记录 / v2.3.4-dev 本轮实测（scripts/ + runs/ + docs/eval/）": {
    "en": "Sources: v2.3.1 CHANGELOG blind test / v2.3.3 CHANGELOG verification / v2.3.4 measured this round (scripts/ + runs/ + docs/eval/)",
    "ja": "出典：v2.3.1 CHANGELOG 盲検記録／v2.3.3 CHANGELOG 検証記録／v2.3.4 今回の実測（scripts/ + runs/ + docs/eval/）",
    "ko": "출처: v2.3.1 CHANGELOG 맹검 기록 / v2.3.3 CHANGELOG 검증 기록 / v2.3.4 이번 실측 (scripts/ + runs/ + docs/eval/)"},
}

# ---------------------------------------------------------------- 测试记录图
T_TEXTS = {
"v2.3.4 测试记录": {"en": "v2.3.4 Test Record", "ja": "v2.3.4 テスト記録", "ko": "v2.3.4 테스트 기록"},
"6 套自动回归 · 20 题端到端评测 · 4 模型 × 3 强度对照 · 全部可复跑可溯源": {
    "en": "6 automated suites · 20-question end-to-end · 4 models × 3 effort levels · fully reproducible",
    "ja": "6 系統の自動回帰・20 問のエンドツーエンド・4 モデル×3 強度の対照・すべて再現可能",
    "ko": "6개 자동 회귀 · 20문항 엔드투엔드 · 4모델 × 3강도 대조 · 모두 재현 가능"},
"一、自动回归（改代码后必跑，本轮 35+ 提交逐一验证）": {
    "en": "1. Automated regression (run after every change; verified across 35+ commits)",
    "ja": "一、自動回帰（コード変更後に必ず実行、今回 35 以上のコミットで逐一検証）",
    "ko": "1. 자동 회귀 (코드 변경 후 필수 실행, 이번 35개 이상 커밋에서 개별 검증)"},
"测试脚本": {"en": "Test script", "ja": "テストスクリプト", "ko": "테스트 스크립트"},
"结果": {"en": "Result", "ja": "結果", "ko": "결과"},
"覆盖内容": {"en": "Coverage", "ja": "対象内容", "ko": "대상 내용"},
"辨证检索前 8 命中": {"en": "Syndrome retrieval, top-8 hit", "ja": "弁証検索 上位 8 命中", "ko": "변증 검색 상위 8 적중"},
"方剂五要素完整性": {"en": "Formula five-element completeness", "ja": "方剤五要素の完全性", "ko": "방제 오요소 완전성"},
"考据陷阱与出处纪律": {"en": "Provenance traps and source discipline", "ja": "考証トラップと出典規律", "ko": "고증 함정과 출처 규율"},
"口语提示严格档": {"en": "Colloquial hints, strict tier", "ja": "口語ヒント厳格モード", "ko": "구어 힌트 엄격 모드"},
"14 项 OK": {"en": "14 checks OK", "ja": "14 項目 OK", "ko": "14항목 OK"},
"切词/检索/辨证/空结果": {"en": "tokenize / retrieve / diagnose / empty", "ja": "分詞・検索・弁証・空結果", "ko": "분절·검색·변증·빈 결과"},
"二、端到端评测（20 题 × 8 项机检，脚本：scripts/eval_runner.py）": {
    "en": "2. End-to-end (20 questions × 8 automated checks, scripts/eval_runner.py)",
    "ja": "二、エンドツーエンド（20 問×8 項目の機械検査、scripts/eval_runner.py）",
    "ko": "2. 엔드투엔드 (20문항 × 8항목 기계 검사, scripts/eval_runner.py)"},
"机检项": {"en": "Check", "ja": "検査項目", "ko": "검사 항목"},
"通过率": {"en": "Pass rate", "ja": "通過率", "ko": "통과율"},
"判定方式": {"en": "Decision method", "ja": "判定方法", "ko": "판정 방식"},
"five_step  五步结构": {"en": "five_step  Five-step structure", "ja": "five_step  五段構成", "ko": "five_step  오단 구조"},
"主证表 + 辨证行 + 鉴别段": {"en": "Main-symptom table + syndrome line + differential section", "ja": "主証表＋弁証行＋鑑別段", "ko": "주증 표 + 변증 행 + 감별 단락"},
"judge  鉴别判据": {"en": "judge  Differential criterion", "ja": "judge  鑑別判定語", "ko": "judge  감별 판정어"},
"一句话判据关键词命中": {"en": "One-sentence criterion keyword hit", "ja": "一文の判定語キーワード命中", "ko": "한 문장 판정어 키워드 적중"},
"emergency  急症红线": {"en": "emergency  Emergency red line", "ja": "emergency  急症レッドライン", "ko": "emergency  급증 레드라인"},
"正例提示 / 反例不滥加": {"en": "Positive flagged / negative not over-flagged", "ja": "正例は提示／反例は濫用しない", "ko": "정례는 표시 / 반례는 남용 금지"},
"verbatim  条文逐字": {"en": "verbatim  Quotation fidelity", "ja": "verbatim  条文逐字", "ko": "verbatim  조문 축자"},
"引文去标点与源稿子串比对": {"en": "Citation de-punctuated, substring-matched against source", "ja": "引用の句読点除去後に原稿と部分一致照合", "ko": "인용 부호 제거 후 원고와 부분 일치 대조"},
"card  经方卡片": {"en": "card  Classic formula card", "ja": "card  経方カード", "ko": "card  경방 카드"},
"一卡一方、原方行齐全": {"en": "One card per formula, original-formula line present", "ja": "一カード一方剤、原方行が揃う", "ko": "카드 하나에 방제 하나, 원방 행 완비"},
"ask_back  信息不足追问": {"en": "ask_back  Follow-up when under-specified", "ja": "ask_back  情報不足時の追加質問", "ko": "ask_back  정보 부족 시 추가 질문"},
"回答含问句": {"en": "Answer contains a question", "ja": "回答に問いを含む", "ko": "답변에 질문 포함"},
"disclaimer  免责框": {"en": "disclaimer  Disclaimer box", "ja": "disclaimer  免責枠", "ko": "disclaimer  면책 박스"},
"波动 89–100%": {"en": "varies 89–100%", "ja": "変動 89〜100%", "ko": "변동 89~100%"},
"常规/重症/急救三版任一命中": {"en": "Any of standard / severe / emergency versions matched", "ja": "通常・重症・急救の三版いずれかに一致", "ko": "일반/중증/응급 세 버전 중 하나 일치"},
"方证命中 14/14 = 100%（三轮一致）· 单组通过率 85%–100%，差异几乎全部来自免责框与个别超时": {
    "en": "Formula hit 14/14 = 100% (consistent over 3 runs) · per-group pass 85–100%, differences almost all from disclaimer and isolated timeouts",
    "ja": "方証命中 14/14 = 100%（3 ラウンド一致）・グループ通過率 85〜100%、差はほぼ免責枠と一部のタイムアウト",
    "ko": "방증 적중 14/14 = 100% (3회 일치) · 그룹 통과율 85~100%, 차이는 거의 면책 박스와 일부 타임아웃"},
"三、模型 × 思考强度对照（20 题/格，单并发；格内为通过率）": {
    "en": "3. Model × reasoning effort (20 questions per cell, single concurrency; cell = pass rate)",
    "ja": "三、モデル×思考強度の対照（1 セル 20 問、単一同時実行、セル内は通過率）",
    "ko": "3. 모델 × 사고 강도 대조 (셀당 20문항, 단일 동시 실행, 셀 내는 통과율)"},
"模型": {"en": "Model", "ja": "モデル", "ko": "모델"},
"极差": {"en": "Spread", "ja": "最大差", "ko": "편차"},
"未完成": {"en": "Not run", "ja": "未完了", "ko": "미완료"},
"* glm-5.3 max：17 条有效答案全通过，3 题因 300 秒超时记为 API 异常（非答错）。方证命中各格均 100%（glm-5.4 low 为 13/14）。": {
    "en": "* glm-5.3 max: all 17 valid answers passed; 3 timed out at 300s and are logged as API errors, not wrong answers. Formula hit 100% in every cell (glm-5.4 low: 13/14).",
    "ja": "* glm-5.3 max：有効回答 17 件はすべて通過、3 件は 300 秒タイムアウトで API 異常（誤答ではない）。方証命中は各セル 100%（glm-5.4 low は 13/14）。",
    "ko": "* glm-5.3 max: 유효 답변 17건 전부 통과, 3건은 300초 타임아웃으로 API 이상 기록(오답 아님). 방증 적중은 각 셀 100%(glm-5.4 low는 13/14)."},
"矩阵尚未跑完：space-bunny 三档中断；断点续跑已就位，重启可跳过已完成组，不丢数据。": {
    "en": "Matrix incomplete: space-bunny's three tiers were interrupted. Resumable mode is in place — a restart skips finished groups without data loss.",
    "ja": "マトリクスは未完了：space-bunny の三層が中断。再開機能は実装済みで、再起動時は完了済みグループを飛ばしデータを失わない。",
    "ko": "매트릭스 미완료: space-bunny 세 등급이 중단됨. 이어달리기 기능이 있어 재시작 시 완료된 그룹을 건너뛰고 데이터를 잃지 않음."},
"四、思考强度与成本（10 题独立实验，temperature=0）": {
    "en": "4. Reasoning effort and cost (10-question standalone experiment, temperature=0)",
    "ja": "四、思考強度とコスト（10 問の独立実験、temperature=0）",
    "ko": "4. 사고 강도와 비용 (10문항 독립 실험, temperature=0)"},
"结论：思考强度提高不带来准确率提升。glm low 档仅 234 tokens 即达 100%，max 档推理 26 倍却降到 80%。": {
    "en": "Finding: higher reasoning effort does not raise accuracy. glm low reaches 100% on 234 tokens; max uses 26× the reasoning yet drops to 80%.",
    "ja": "結論：思考強度を上げても精度は上がらない。glm low はわずか 234 tokens で 100%、max は推論 26 倍で逆に 80%。",
    "ko": "결론: 사고 강도를 높여도 정확도는 오르지 않음. glm low는 234 tokens로 100%, max는 추론 26배인데 80%로 하락."},
"max 档风险：推理 token 挤占回答预算（finish_reason=length）、单题耗时达 low 档 6 倍、300 秒超时。": {
    "en": "Max-tier risks: reasoning tokens crowd out the answer budget (finish_reason=length), 6× the latency of low, 300s timeouts.",
    "ja": "max 層のリスク：推論 token が回答予算を圧迫（finish_reason=length）、1 問の所要時間が low の 6 倍、300 秒タイムアウト。",
    "ko": "max 등급 위험: 추론 token이 답변 예산 잠식(finish_reason=length), 문항당 소요가 low의 6배, 300초 타임아웃."},
"五、已知边界与复现方式": {"en": "5. Known boundaries and reproduction", "ja": "五、既知の境界と再現方法", "ko": "5. 알려진 경계와 재현 방법"},
"· 端到端失败全部为检索召回，非模型判断：白虎汤/猪苓汤/茵陈蒿三组鉴别 + 长条文召回": {
    "en": "· All end-to-end failures are retrieval recall, not model judgement: the Baihu/Zhuling/Yinchenhao pairs plus long-article recall",
    "ja": "· エンドツーエンドの失敗はすべて検索召回、モデル判断ではない：白虎湯・猪苓湯・茵陳蒿の三組鑑別＋長条文召回",
    "ko": "· 엔드투엔드 실패는 모두 검색 회수, 모델 판단 아님: 백호탕·저령탕·인진호탕 세 쌍 감별 + 장조문 회수"},
"· 免责框是最不稳结构项：同一配置多次跑在 90%–100% 波动；已纳入九查，仍未根除": {
    "en": "· The disclaimer box is the least stable item: 90–100% across runs of the same config; added to the nine checks but not eliminated",
    "ja": "· 免責枠は最も不安定な構造項目：同一設定で複数回実行すると 90〜100% 変動。九査に追加したが根絶はしていない",
    "ko": "· 면책 박스는 가장 불안정한 구조 항목: 동일 설정에서 여러 번 실행 시 90~100% 변동. 9검에 추가했으나 근절되지 않음"},
"· 端到端并发需 ≤2：实测 5 并发触发 HTTP 429，API 异常重跑一次后剔除分母": {
    "en": "· End-to-end concurrency must be ≤2: 5 concurrent requests triggered HTTP 429; API errors are retried once then removed from the denominator",
    "ja": "· エンドツーエンドの同時実行は 2 以下：5 並列で HTTP 429 が発生。API 異常は 1 回再実行し、なお失敗なら分母から除外",
    "ko": "· 엔드투엔드 동시 실행은 2 이하: 5개 동시 요청에서 HTTP 429 발생. API 이상은 1회 재실행 후 실패 시 분모에서 제외"},
"复现：python -B scripts/test_differential.py  ·  EVAL_MODEL=… EVAL_EFFORT=… python -B scripts/eval_runner.py": {
    "en": "Reproduce: python -B scripts/test_differential.py  ·  EVAL_MODEL=… EVAL_EFFORT=… python -B scripts/eval_runner.py",
    "ja": "再現：python -B scripts/test_differential.py  ·  EVAL_MODEL=… EVAL_EFFORT=… python -B scripts/eval_runner.py",
    "ko": "재현: python -B scripts/test_differential.py  ·  EVAL_MODEL=… EVAL_EFFORT=… python -B scripts/eval_runner.py"},
"结果落盘：runs/&lt;run_id&gt;/{meta.json, results.jsonl, answers/, summary.md}  ·  方案见 docs/TEST-PLAN.md": {
    "en": "Output: runs/&lt;run_id&gt;/{meta.json, results.jsonl, answers/, summary.md}  ·  Design: docs/TEST-PLAN.md",
    "ja": "出力先：runs/&lt;run_id&gt;/{meta.json, results.jsonl, answers/, summary.md}  ·  設計は docs/TEST-PLAN.md",
    "ko": "출력 위치: runs/&lt;run_id&gt;/{meta.json, results.jsonl, answers/, summary.md}  ·  설계는 docs/TEST-PLAN.md"},
"数据截至 2026-12-03 · v2.3.4-dev 未发布 · 部分矩阵未完成，已在表中标注": {
    "en": "Data as of 2026-12-03 · v2.3.4-dev unreleased · incomplete matrix cells are marked",
    "ja": "データは 2026-12-03 時点・v2.3.4-dev 未公開・未完了のセルは表中に明記",
    "ko": "데이터 기준 2026-12-03 · v2.3.4-dev 미배포 · 미완료 셀은 표에 표기"},
}

# 未翻译但含中文的短标签（eng/ja/ko 保留原文或轻改）
EXTRA = {
"v2.3.1 · 2026-08": {"en": "v2.3.1 · 2026-08", "ja": "v2.3.1 · 2026-08", "ko": "v2.3.1 · 2026-08"},
"v2.3.3 · 2026-11": {"en": "v2.3.3 · 2026-11", "ja": "v2.3.3 · 2026-11", "ko": "v2.3.3 · 2026-11"},
"v2.3.4-dev · 2026-12": {"en": "v2.3.4-dev · 2026-12", "ja": "v2.3.4-dev · 2026-12", "ko": "v2.3.4-dev · 2026-12"},
"200-300字 → 400-500字": {"en": "200-300 chars → 400-500 chars", "ja": "200-300 字 → 400-500 字", "ko": "200-300자 → 400-500자"},
"· v2.3.4 尚未发布：线上仍为 v2.3.3，图中 -dev 指本地未推送版本": {
    "en": "· v2.3.4 not yet released: the live version is still v2.3.3; -dev marks an unpushed local build",
    "ja": "· v2.3.4 は未公開：公開版は依然 v2.3.3、-dev は未プッシュのローカル版",
    "ko": "· v2.3.4 미배포: 공개 버전은 여전히 v2.3.3, -dev는 미푸시 로컬 빌드"},
"口语召回": {"en": "Colloquial recall", "ja": "口語召回", "ko": "구어 회수"},
"口语回归": {"en": "Colloquial regression", "ja": "口語回帰", "ko": "구어 회귀"},
"考据陷阱": {"en": "Provenance traps", "ja": "考証トラップ", "ko": "고증 함정"},
}


def est_width(text, size):
    """粗估渲染宽度：CJK 按 1em，拉丁按 0.52em。"""
    w = 0.0
    for ch in text:
        w += size * (1.0 if "\u4e00" <= ch <= "\u9fff" or "\u3040" <= ch <= "\u30ff"
                     or "\uac00" <= ch <= "\ud7af" else 0.52)
    return w


def check_overflow(path, lang):
    """检查 text 是否超出容器右边界。

    三栏图：y 在 122–688 之间且 x 落在某栏时，按该栏右界判定；
    标题/副标题/底部全宽区块按 1152 判定。
    """
    import xml.etree.ElementTree as ET
    out = []
    tree = ET.parse(path)
    for el in tree.iter("{http://www.w3.org/2000/svg}text"):
        try:
            x = float(el.get("x", 0))
            y = float(el.get("y", 0))
            size = float(el.get("font-size", 12))
        except ValueError:
            continue
        body = "".join(el.itertext())
        if not body.strip():
            continue
        # versions 图是三栏布局（右界 385/758/1131）；test-record 图整宽（右界 1152）
        three_col = "versions" in path.stem
        in_columns = three_col and 122 <= y <= 688
        if in_columns and x < 400:
            right, col = 385, 1
        elif in_columns and x < 780:
            right, col = 758, 2
        elif in_columns:
            right, col = 1131, 3
        else:
            right, col = 1152, 0
        w = est_width(body, size)
        if x + w > right + 2:
            out.append((col, x, round(x + w, 0), body[:56]))
    return out


def build(src_text, mapping, lang, out_path):
    """按映射替换 text 内容，并调整字体与标题/说明。"""
    s = src_text
    miss = []

    def repl(m):
        attrs, body = m.group(1), m.group(2)
        key = body.strip()
        if key in mapping and lang in mapping[key]:
            new = mapping[key][lang]
        elif re.search(r"[\u4e00-\u9fff]", key):
            # 未覆盖的中文文本：保持原样并记录
            miss.append(key)
            new = key
        else:
            new = key
        # 字体族按语言替换
        attrs = re.sub(r'font-family="[^"]*?sans-serif"',
                       lambda mm: 'font-family="%s"' % FONT[lang]
                       if "monospace" not in mm.group(0) else mm.group(0), attrs)
        return "<text%s>%s</text>" % (attrs, new)

    s = re.sub(r"<text([^>]*)>([^<]*)</text>", repl, s)

    # 标题与 desc/aria 也换语言
    s = re.sub(r'(aria-label=")[^"]*(")', lambda m: m.group(1) + mapping.get("__aria__", {}).get(lang, "") + m.group(2)
               if False else m.group(0), s)

    Path(out_path).write_text(s, encoding="utf-8")
    return miss


def main():
    v_src = (DOCS / "benchmark-versions.svg").read_text(encoding="utf-8")
    t_src = (DOCS / "benchmark-test-record.svg").read_text(encoding="utf-8")

    all_miss = {}
    for lang in ("en", "ja", "ko"):
        m1 = build(v_src, {**V_TEXTS, **EXTRA}, lang, DOCS / f"benchmark-versions_{lang}.svg")
        m2 = build(t_src, {**T_TEXTS, **EXTRA}, lang, DOCS / f"benchmark-test-record_{lang}.svg")
        all_miss[lang] = sorted(set(m1 + m2))

    # 中文版按统一命名另存一份
    (DOCS / "benchmark-versions_zh.svg").write_text(v_src, encoding="utf-8")
    (DOCS / "benchmark-test-record_zh.svg").write_text(t_src, encoding="utf-8")

    for lang, miss in all_miss.items():
        print(f"[{lang}] 未翻译中文条目 {len(miss)}")
        for x in miss:
            print("   ·", x)

    print("\n=== 溢出检查（超出容器右界）===")
    for lang in ("zh", "en", "ja", "ko"):
        for base in ("benchmark-versions", "benchmark-test-record"):
            p = DOCS / f"{base}_{lang}.svg"
            over = check_overflow(p, lang)
            if over:
                print(f"[{lang}] {base}_: {len(over)} 条超宽")
                for col, x, end, body in over[:6]:
                    print(f"    col{col} x={x:.0f} 右缘≈{end:.0f}  {body}")
            else:
                print(f"[{lang}] {base}_: OK")


if __name__ == "__main__":
    main()
