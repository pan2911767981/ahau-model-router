#!/usr/bin/env bash
# 安农校园网模型网关 · 本机转发器 —— 启动脚本（Linux）
# 用法：把 env.template.txt 复制为 .env 填好 3 个值后（WebVPN 串留空即可，会自动获取），运行  bash start.sh
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"
if [ -f "$DIR/src/run.cjs" ]; then RUN="$DIR/src/run.cjs"; else RUN="$(cd "$DIR/.." && pwd)/src/run.cjs"; fi
if [ ! -f "$RUN" ]; then echo "[错误] 找不到 src/run.cjs，请确认文件完整。"; exit 1; fi
command -v node >/dev/null 2>&1 || { echo "[错误] 找不到 node，请先安装 Node.js 18+：https://nodejs.org/"; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "[错误] 找不到 python3，请先安装 Python 3.9+（一般系统自带）。"; exit 1; }
if [ ! -f "$DIR/.env" ] && [ ! -f "$DIR/../.env" ]; then
  echo "第一次运行：请把 env.template.txt 复制为 .env，并把 3 个 REPLACE_ME_... 填成你自己的值（WebVPN 串留空即可）："
  echo "    cp env.template.txt .env"
  echo "    nano .env      # 或用任意文本编辑器"
  exit 1
fi
exec node "$RUN"
