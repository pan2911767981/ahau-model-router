#!/bin/bash
# 安农校园网模型网关 · 本机转发器 —— 启动脚本（macOS，双击运行）
# 第一次双击若提示“无法打开，因为来自身份不明的开发者”：右键该文件 → 打开；
# 或终端执行：xattr -d com.apple.quarantine start.command
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR" || exit 1
if [ -f "$DIR/src/run.cjs" ]; then RUN="$DIR/src/run.cjs"; else RUN="$(cd "$DIR/.." && pwd)/src/run.cjs"; fi
if [ ! -f "$RUN" ]; then echo "[错误] 找不到 src/run.cjs，请确认文件完整。"; read -n 1 -s -r -p "按回车键关闭窗口..."; echo; exit 1; fi
if ! command -v node >/dev/null 2>&1; then
  echo "[错误] 找不到 node，请先安装 Node.js 18+：https://nodejs.org/ （或 brew install node）"
  read -n 1 -s -r -p "按回车键关闭窗口..."; echo; exit 1
fi
if ! command -v python3 >/dev/null 2>&1; then
  echo "[错误] 找不到 python3：请在终端执行 xcode-select --install，或安装 Python 3.9+：https://www.python.org/downloads/"
  read -n 1 -s -r -p "按回车键关闭窗口..."; echo; exit 1
fi
if [ ! -f "$DIR/.env" ] && [ ! -f "$DIR/../.env" ]; then
  echo "第一次运行：请把 env.template.txt 复制为 .env，并把 3 个 REPLACE_ME_... 填成你自己的值（WebVPN 串留空即可）："
  echo "    cp env.template.txt .env"
  echo "    open -e .env    # 用文本编辑打开"
  read -n 1 -s -r -p "按回车键关闭窗口..."; echo; exit 1
fi
node "$RUN"
rc=$?
if [ $rc -ne 0 ]; then
  echo
  echo "路由器已退出（代码 $rc）"
  read -n 1 -s -r -p "按回车键关闭窗口..."; echo
fi
