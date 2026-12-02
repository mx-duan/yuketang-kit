@echo off
chcp 65001 >nul 2>&1
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0.."
set "PYTHONPATH=%CD%"
where python >nul 2>&1
if errorlevel 1 goto nopython
python -m ytk export %*
goto done
:nopython
echo.
echo   Python not found. Install Python 3.9+ or use the portable build.
echo.
:done
pause
