@echo off
cd /d "%~dp0"
py -3 -B -c "import sys, tkinter; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if %errorlevel%==0 (
  py -3 -B editor.py %*
) else (
  python -B editor.py %*
)
if errorlevel 1 pause
