@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if exist ".venv\Scripts\python.exe" (
  set "PY=.venv\Scripts\python.exe"
) else (
  set "PY=python"
)
"%PY%" -c "import av, numpy, PIL, PyQt6.QtWidgets" >nul 2>nul
if errorlevel 1 (
  echo Missing packages. See README.md or run: python -m pip install -r requirements.txt
  pause
  exit /b 1
)
"%PY%" media2gmd.py %*
if errorlevel 1 (
  pause
  exit /b 1
)
