@echo off
chcp 936 >nul
setlocal EnableExtensions
set "DIR=%~dp0"
cd /d "%DIR%"
title 模型路由器

echo ==================================================
echo  本机模型路由器（用你自己的学校账号）
echo ==================================================
echo.

where node >nul 2>&1
if errorlevel 1 (
    echo [错误] 找不到 node 命令。请先安装 Node.js LTS：https://nodejs.org/
    echo        安装时保持默认选项（会自动加入 PATH），装完重新双击本脚本。
    echo.
    pause
    exit /b 2
)
where python >nul 2>&1
if errorlevel 1 (
    echo [错误] 找不到 python 命令。请先安装 Python 3：https://www.python.org/downloads/
    echo        安装时务必勾选 "Add python.exe to PATH"，装完重新双击本脚本。
    echo.
    pause
    exit /b 2
)
where curl.exe >nul 2>&1
if errorlevel 1 (
    echo [错误] 找不到系统自带 curl.exe，请使用 Windows 10 1803 或更高版本。
    echo.
    pause
    exit /b 2
)

if not exist ".env" (
    copy /Y "env.template.txt" ".env" >nul
    echo 第一次运行：已生成 .env 配置文件，并用记事本打开。
    echo 请把文件里的 3 个 REPLACE_ME_... 替换成你自己的信息（WebVPN 串留空即可，会自动获取），保存并关闭记事本。
    echo 然后再次双击本脚本。
    echo.
    start "" notepad "%DIR%.env"
    pause
    exit /b 0
)
findstr /C:"REPLACE_ME" ".env" >nul 2>&1
if not errorlevel 1 (
    echo [提示] .env 里还有 REPLACE_ME_... 占位符，请先填写完整并保存。
    echo.
    start "" notepad "%DIR%.env"
    pause
    exit /b 2
)

set "PORT=8790"
for /f "tokens=1,* delims==" %%A in ('findstr /B "MODEL_ROUTER_PORT=" ".env"') do set "PORT=%%B"
set "PORT=%PORT:"=%"
if "%PORT%"=="" set "PORT=8790"
set "BASE=http://127.0.0.1:%PORT%"

curl.exe -sS --noproxy "*" -m 2 "%BASE%/health" 2>nul | findstr /C:"model-router" >nul
if not errorlevel 1 (
    echo [提示] 本机模型路由器已经在运行：%BASE%
    echo.
    call "%DIR%检测本机路由器.bat" nopause
    echo.
    pause
    exit /b 0
)

echo 正在启动本机模型路由器（会打开一个最小的黑色日志窗口）...
start "模型路由器" /MIN node "%DIR%src\run.cjs"

echo.
echo 等待本机路由器就绪...
set "READY=0"
for /l %%i in (1,1,30) do (
    if not "%%i"=="1" timeout /t 2 /nobreak >nul
    curl.exe -sS --noproxy "*" -m 2 "%BASE%/health" 2>nul | findstr /C:"model-router" >nul
    if not errorlevel 1 (
        set "READY=1"
        goto :ready
    )
)
if "%READY%"=="0" (
    echo [失败] 30 秒内没有等到 %BASE%/health 就绪。
    echo 请打开最小化的“模型路由器”窗口查看报错。
    echo 常见原因：.env 里 3 个值没填对、端口被占用、Node.js 版本太旧。
    echo.
    pause
    exit /b 1
)

:ready
echo.
echo [成功] 本机模型路由器已启动: %BASE%
echo 客户端接口地址: %BASE%/v1/chat/completions
echo 模型: DeepSeek-V4.1-Flash
echo 本机 API Key: .env 中 HARVESTER_API_KEYS 的值（默认 local-only）
echo.
call "%DIR%检测本机路由器.bat" nopause
echo.
echo 提示：路由器跑在任务栏那个最小化窗口里；停止请双击“停止模型路由器.bat”。
echo.
pause
exit /b 0
