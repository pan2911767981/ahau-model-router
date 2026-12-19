@echo off
chcp 936 >nul
setlocal EnableExtensions
title 检测本机模型路由器
set "DIR=%~dp0"
set "OUT=%TEMP%\local_router_check_%RANDOM%.txt"
set "PASS=0"
set "FAIL=0"
set "KEY="
set "BIND="
set "PORT=8790"

echo ==================================================
echo  本机模型路由器自检
echo ==================================================
echo.

if not exist "%DIR%.env" (
    echo [错误] 找不到 .env，请先双击“启动模型路由器.bat”完成第一次配置。
    goto :finish
)
where curl.exe >nul 2>&1
if errorlevel 1 (
    echo [错误] 找不到 curl.exe，请使用 Windows 10 1803 或更高版本。
    goto :finish
)

for /f "tokens=1,* delims==" %%A in ('findstr /B "HARVESTER_API_KEYS=" "%DIR%.env"') do set "KEY=%%B"
set "KEY=%KEY:"=%"
if "%KEY%"=="" (
    echo [错误] .env 里没有设置 HARVESTER_API_KEYS。
    goto :finish
)

for /f "tokens=1,* delims==" %%A in ('findstr /B "MODEL_ROUTER_PORT=" "%DIR%.env"') do set "PORT=%%B"
set "PORT=%PORT:"=%"
if "%PORT%"=="" set "PORT=8790"
set "BASE=http://127.0.0.1:%PORT%"
echo 检测目标: %BASE%
echo.

call :check_health
call :check_models
call :check_chat

echo.
echo --------------------------------------------------
echo  检测结果: 通过 %PASS% 项，失败 %FAIL% 项
if "%FAIL%"=="0" (
    echo  结论: 本机链路正常，可以配置客户端。
    echo  客户端接口地址: %BASE%/v1/chat/completions
) else if "%PASS%"=="0" (
    echo  结论: 本机路由器没有启动。请先双击“启动模型路由器.bat”。
) else (
    echo  结论: 本机路由器在线，但上游或配置有问题，请查看下面的提示。
)
echo --------------------------------------------------

:finish
echo.
if exist "%OUT%" del "%OUT%" >nul 2>&1
if /i not "%~1"=="nopause" pause
exit /b

:check_health
echo [1/3] 检查本机路由器: GET /health
set "CODE=000"
for /f "delims=" %%C in ('curl.exe -sS -4 --noproxy "*" --connect-timeout 4 -m 8 -o "%OUT%" -w "%%{http_code}" "%BASE%/health"') do set "CODE=%%C"
if "%CODE%"=="000" (
    echo   [失败] 无法连接 %BASE%
    echo          请确认已双击“启动模型路由器.bat”，并等待出现 [成功] 提示。
    set /a FAIL+=1
    exit /b
)
if not "%CODE%"=="200" (
    echo   [失败] HTTP %CODE%，期望 200
    set /a FAIL+=1
    exit /b
)
findstr /C:"model-router" "%OUT%" >nul 2>&1
if errorlevel 1 (
    echo   [失败] 返回内容不是 model-router。
    set /a FAIL+=1
    exit /b
)
echo   [通过] HTTP 200，本机路由器在线
set /a PASS+=1
exit /b

:check_models
echo [2/3] 检查本机访问口令: GET /v1/models
set "CODE=000"
for /f "delims=" %%C in ('curl.exe -sS -4 --noproxy "*" --connect-timeout 4 -m 15 -o "%OUT%" -w "%%{http_code}" -H "Authorization: Bearer %KEY%" "%BASE%/v1/models"') do set "CODE=%%C"
if "%CODE%"=="200" (
    findstr /C:"DeepSeek-V4.1-Flash" "%OUT%" >nul 2>&1
    if errorlevel 1 (
        echo   [失败] HTTP 200，但模型列表里没有 DeepSeek-V4.1-Flash
        set /a FAIL+=1
    ) else (
        echo   [通过] HTTP 200，本机口令校验成功
        set /a PASS+=1
    )
    exit /b
)
if "%CODE%"=="401" (
    echo   [失败] HTTP 401，.env 里的 HARVESTER_API_KEYS 与正在运行的路由器不一致（改 .env 后要重启路由器）。
    echo          请重新双击“启动模型路由器.bat”。
) else if "%CODE%"=="000" (
    echo   [失败] 连接在模型列表步骤断开。
) else (
    echo   [失败] HTTP %CODE%，期望 200。
)
set /a FAIL+=1
exit /b

:check_chat
echo [3/3] 检查学校账号和上游: POST /v1/chat/completions
set "CODE=000"
for /f "delims=" %%C in ('curl.exe -sS -4 --noproxy "*" --connect-timeout 5 -m 60 -o "%OUT%" -w "%%{http_code}" -X POST -H "Content-Type: application/json" -H "Authorization: Bearer %KEY%" --data-binary "@%DIR%chat_test.json" "%BASE%/v1/chat/completions"') do set "CODE=%%C"
if "%CODE%"=="200" (
    findstr /C:"choices" "%OUT%" >nul 2>&1
    if errorlevel 1 (
        echo   [失败] HTTP 200，但返回内容不是正常的对话响应。
        set /a FAIL+=1
    ) else (
        echo   [通过] HTTP 200，上游模型返回正常。
        set /a PASS+=1
    )
    exit /b
)
if "%CODE%"=="401" (
    echo   [失败] HTTP 401，本机口令不对，请检查 .env 与客户端是否一致。
) else if "%CODE%"=="502" (
    echo   [失败] HTTP 502，上游连接或学校入口异常。
    echo          请查看最小化“模型路由器”窗口里的日志。
) else if "%CODE%"=="503" (
    echo   [失败] HTTP 503，上游登录失败（学号/密码/API Key/VPN 串可能有误）。
    echo          请查看最小化“模型路由器”窗口里的日志。
) else if "%CODE%"=="000" (
    echo   [失败] 连接在对话接口步骤断开。
) else if "%CODE%"=="404" (
    echo   [失败] HTTP 404，检查地址端口或模型名。
) else (
    echo   [失败] HTTP %CODE%，期望 200。
)
set /a FAIL+=1
exit /b
