@echo off
rem Chaeso price - hourly run (Task Scheduler calls this)
cd /d "%~dp0"
if not exist logs mkdir logs
set PYTHONIOENCODING=utf-8
where py >/dev/null 2>/dev/null && (py -3 vegprice.py %* >> logs\run.log 2>&1 & goto :eof)
python vegprice.py %* >> logs\run.log 2>&1
