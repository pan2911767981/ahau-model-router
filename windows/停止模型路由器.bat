@echo off
chcp 936 >nul
cd /d "%~dp0"
title 停止模型路由器
echo 正在停止本机模型路由器...
set "STOPPS=%~dp0src\stop.ps1"
if not exist "%STOPPS%" set "STOPPS=%~dp0stop.ps1"
powershell -NoProfile -ExecutionPolicy Bypass -File "%STOPPS%"
echo.
echo 已发送停止。state 目录里的登录缓存会保留，下次启动直接复用。
echo.
pause
exit /b 0
