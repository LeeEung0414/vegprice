@echo off
rem Chaeso price - first-time setup
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
where py >/dev/null 2>/dev/null && (py -3 setup.py & goto :eof)
where python >/dev/null 2>/dev/null && (python setup.py & goto :eof)
echo Python is not installed. Install it from https://www.python.org/downloads/ (check "Add python.exe to PATH"), then run setup.bat again.
start https://www.python.org/downloads/
pause
