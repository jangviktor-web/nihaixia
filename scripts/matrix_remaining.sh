#!/bin/bash
# 剩余 5 组矩阵的串行、可重入执行。
# 固定 EVAL_RESUME id：中断后重启会命中已有答案，只补未完成的题。
cd "C:/Users/jangviktor/.workbuddy/skills/nihaixia" || exit 1

export EVAL_KEY="sk-wb-1fa8458b3ed945da9474e458df92f84a"
export NO_PROXY="127.0.0.1,localhost"
export PYTHONIOENCODING=utf-8
export EVAL_WORKERS="1"
export EVAL_MAX="20"
# 多次报错的题快速跳过：单题超时 120s、只重试 1 次（原 300s×2 会让 max 档卡死）
export EVAL_TIMEOUT="120"
export EVAL_RETRIES="1"
PY="/c/Users/jangviktor/.workbuddy/binaries/python/envs/default/Scripts/python"

run_group() {
  MODEL="$1"
  EFFORT="$2"
  RID="matrix-$3-$EFFORT"
  CNT=$(ls "runs/$RID/answers/"*.md 2>/dev/null | wc -l)
  if [ "$CNT" -ge 20 ]; then
    echo "SKIP $MODEL/$EFFORT ($CNT/20 已完成)"
    return
  fi
  echo "RUN  $MODEL/$EFFORT (已有 $CNT/20) $(date '+%H:%M:%S')"
  mkdir -p "runs/$RID/answers"
  EVAL_MODEL="$MODEL" EVAL_EFFORT="$EFFORT" EVAL_RESUME="$RID" \
    "$PY" -B scripts/eval_runner.py > "runs/$RID/run.log" 2>&1
  echo "DONE $MODEL/$EFFORT $(ls runs/$RID/answers/*.md 2>/dev/null | wc -l)/20 $(date '+%H:%M:%S')"
}

echo "======== 剩余矩阵开始 $(date '+%Y-%m-%d %H:%M:%S') ========"
run_group glm-5.4 high glmmodel
run_group glm-5.4 max glmmodel
run_group space-bunny low bunny
run_group space-bunny high bunny
run_group space-bunny max bunny
echo "======== 剩余矩阵结束 $(date '+%Y-%m-%d %H:%M:%S') ========"
