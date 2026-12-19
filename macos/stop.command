#!/usr/bin/env bash
# 停止本机模型路由器（macOS，双击运行或终端 bash 运行）
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -f "$DIR/src/run.cjs" ]; then RUN="$DIR/src/run.cjs"; else RUN="$(cd "$DIR/.." && pwd)/src/run.cjs"; fi
if command -v pkill >/dev/null 2>&1 && pkill -f "node .*${RUN}" 2>/dev/null; then
  echo "已停止本机模型路由器。state/ 目录里的登录缓存会保留，下次启动直接复用。"
else
  echo "没有找到正在运行的本机模型路由器。"
fi
