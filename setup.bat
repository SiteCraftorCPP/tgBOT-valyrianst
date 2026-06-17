@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo === First-time setup ===

if not exist ".venv\Scripts\python.exe" (
  echo [1/2] Creating .venv ...
  python -m venv .venv
  if errorlevel 1 (
    echo Failed. Install Python 3.10+ from python.org
    pause
    exit /b 1
  )
) else (
  echo [1/2] .venv already exists — skip
)

echo [2/2] Installing dependencies ...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo pip install failed.
  pause
  exit /b 1
)

echo.
echo Done. Run: start.bat
pause
