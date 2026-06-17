@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Stopping all bot instances...
taskkill /F /FI "WINDOWTITLE eq python*bot.py*" 2>nul
for /f "tokens=2" %%a in ('tasklist /FI "IMAGENAME eq python.exe" /FO LIST ^| findstr /I "PID:"') do (
  wmic process where "ProcessId=%%a" get CommandLine 2>nul | findstr /I "bot.py" >nul && taskkill /F /PID %%a 2>nul
)
if exist .bot.lock del /F .bot.lock
echo Done. You can now run start.bat
