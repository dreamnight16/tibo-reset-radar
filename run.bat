@echo off
REM Tibo 重置雷达 · Windows 启动脚本
cd /d "%~dp0"

where python >nul 2>nul
if %errorlevel%==0 (
  python -m app.main %*
  goto :end
)

where py >nul 2>nul
if %errorlevel%==0 (
  py -3 -m app.main %*
  goto :end
)

echo [错误] 未找到 Python，请先安装 Python 3.9+ 并加入 PATH。
pause

:end
if "%~1"=="" pause
