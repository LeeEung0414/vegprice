@echo off
rem Rebuild and publish now, even if no new prices
cd /d "%~dp0"
call run.bat --force
powershell -NoProfile -Command "Get-Content -Encoding UTF8 logs\run.log -Tail 15"
pause
