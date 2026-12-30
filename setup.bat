@echo off
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
set "PY="
py -3.13 -c "import sys" >nul 2>&1 && set "PY=py -3.13"
if not defined PY py -3.12 -c "import sys" >nul 2>&1 && set "PY=py -3.12"
if not defined PY python -c "import sys; sys.exit(sys.version_info < (3, 12))" >nul 2>&1 && set "PY=python"
if not defined PY (
  echo Python 3.13 is not installed. Opening the download page...
  start "" https://www.python.org/downloads/
  pause
  exit /b 1
)
%PY% docs\pitch\prepare.py
set CODE=%ERRORLEVEL%
pause
exit /b %CODE%
