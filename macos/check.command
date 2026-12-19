#!/usr/bin/env bash
# 本机模型路由器自检（macOS，双击运行或终端 bash 运行）：
#   [1/3] GET  /health
#   [2/3] GET  /v1/models
#   [3/3] POST /v1/chat/completions
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"
if [ -f "$DIR/.env" ]; then ROOT="$DIR"; elif [ -f "$DIR/../.env" ]; then ROOT="$(cd "$DIR/.." && pwd)"; else
  echo "[错误] 找不到 .env：请先把 env.template.txt 复制为 .env，并把 3 个 REPLACE_ME_... 填好（WebVPN 串留空即可）。"; exit 1
fi
ENV_FILE="$ROOT/.env"

KEY="$(grep -E '^HARVESTER_API_KEYS=' "$ENV_FILE" | tail -1 | sed -e 's/^[^=]*=//' -e 's/\r$//' -e 's/^"//' -e 's/"$//' -e "s/^'//" -e "s/'\$//")"
PORT="$(grep -E '^MODEL_ROUTER_PORT=' "$ENV_FILE" | tail -1 | sed -e 's/^[^=]*=//' -e 's/\r$//' -e 's/^"//' -e 's/"$//')"
[ -n "$KEY" ] || { echo "[错误] .env 里没有设置 HARVESTER_API_KEYS。"; exit 1; }
[ -n "$PORT" ] || PORT=8790
BASE="http://127.0.0.1:$PORT"
PASS=0; FAIL=0
TMP="$(mktemp)"; trap 'rm -f "$TMP"' EXIT

echo "=================================================="
echo " 本机模型路由器自检"
echo "=================================================="
echo "检测目标: $BASE"
echo

echo "[1/3] 检查本机路由器: GET /health"
CODE="$(curl -sS -4 --noproxy '*' --connect-timeout 4 -m 8 -o "$TMP" -w '%{http_code}' "$BASE/health" 2>/dev/null || true)"
if [ "$CODE" = "200" ]; then
  if grep -q 'model-router' "$TMP"; then echo "  [通过] HTTP 200，本机路由器在线"; PASS=$((PASS+1))
  else echo "  [失败] 返回内容不是 model-router。"; FAIL=$((FAIL+1)); fi
elif [ -z "$CODE" ] || [ "$CODE" = "000" ]; then
  echo "  [失败] 无法连接 $BASE —— 请先启动路由器（start.sh / start.command）。"; FAIL=$((FAIL+1))
else
  echo "  [失败] HTTP $CODE，期望 200。"; FAIL=$((FAIL+1))
fi
echo

echo "[2/3] 检查本机访问口令: GET /v1/models"
CODE="$(curl -sS -4 --noproxy '*' --connect-timeout 4 -m 15 -o "$TMP" -w '%{http_code}' -H "Authorization: Bearer $KEY" "$BASE/v1/models" 2>/dev/null || true)"
if [ "$CODE" = "200" ]; then
  if grep -q 'DeepSeek-V4.1-Flash' "$TMP"; then echo "  [通过] HTTP 200，本机口令校验成功"; PASS=$((PASS+1))
  else echo "  [失败] HTTP 200，但模型列表里没有 DeepSeek-V4.1-Flash"; FAIL=$((FAIL+1)); fi
elif [ "$CODE" = "401" ]; then
  echo "  [失败] HTTP 401：.env 里的 HARVESTER_API_KEYS 与正在运行的路由器不一致（改 .env 后要重启路由器）。"; FAIL=$((FAIL+1))
else
  echo "  [失败] HTTP ${CODE:-000}。"; FAIL=$((FAIL+1))
fi
echo

echo "[3/3] 检查学校账号和上游: POST /v1/chat/completions"
CODE="$(curl -sS -4 --noproxy '*' --connect-timeout 5 -m 90 -o "$TMP" -w '%{http_code}' -X POST \
  -H 'Content-Type: application/json' -H "Authorization: Bearer $KEY" \
  --data-binary @"$ROOT/chat_test.json" "$BASE/v1/chat/completions" 2>/dev/null || true)"
if [ "$CODE" = "200" ]; then
  echo "  [通过] HTTP 200，上游模型返回正常"; PASS=$((PASS+1))
else
  echo "  [失败] HTTP ${CODE:-000}"
  echo "        502 = 连不上学校网关（网络/DNS）；503 = 上游登录失败（学号/密码/API Key/WebVPN 串有误，或需要完成二次认证）"
  echo "        路由器窗口里会打印 [auth] 2FA required: open http://... 之类的提示"
  FAIL=$((FAIL+1))
fi
echo

echo "--------------------------------------------------"
echo " 检测结果: 通过 $PASS 项，失败 $FAIL 项"
if [ "$FAIL" = "0" ]; then
  echo " 结论: 本机链路正常，可以配置客户端。"
  echo " 客户端接口地址: $BASE/v1/chat/completions（Base URL 填 $BASE/v1）"
  echo " 模型: DeepSeek-V4.1-Flash    本机 API Key: .env 里的 HARVESTER_API_KEYS"
elif [ "$PASS" = "0" ]; then
  echo " 结论: 本机路由器没有启动。"
else
  echo " 结论: 本机路由器在线，但上游或配置有问题，请看上面的提示。"
fi
echo "--------------------------------------------------"
[ "$FAIL" = "0" ] && exit 0 || exit 1
