@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment .venv ...
  python -m venv .venv
  if errorlevel 1 (
    echo Failed to create venv. Install Python 3.10+ and try again.
    pause
    exit /b 1
  )
)

echo Installing dependencies into .venv ...
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
if errorlevel 1 (
  echo pip install failed.
  pause
  exit /b 1
)

if exist .bot.lock (
  echo [!] Lock file found. If bot does not respond, run stop.bat first.
)

echo Starting diagnostic bot...
".venv\Scripts\python.exe" bot.py
if errorlevel 1 pause
