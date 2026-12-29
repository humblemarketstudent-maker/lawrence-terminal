@echo off
cd /d "%~dp0"
set "FRONTEND_DIST=%~dp0frontend\dist"
set "PYTHONPATH=%~dp0backend"
set "IBKR_TRANSPORT=tws"
set "IBKR_HOST=127.0.0.1"
set "IBKR_PORT=7497"
set "IBKR_CLIENT_ID=19"

echo Starting Option Terminal...
echo Keep this window open. Close it to stop the terminal.
echo.

if not exist "%~dp0python\python.exe" (
  echo The bundled Python is missing. Unzip the whole Option Terminal folder and try again.
  pause
  exit /b 1
)

start "" cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8751"

"%~dp0python\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8751
echo.
echo Option Terminal stopped.
pause
