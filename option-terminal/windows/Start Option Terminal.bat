@echo off
cd /d "%~dp0"
set "FRONTEND_DIST=%~dp0frontend\dist"
set "PYTHONPATH=%~dp0backend"
set "IBKR_TRANSPORT=tws"
set "IBKR_HOST=127.0.0.1"
set "IBKR_PORT=7497"
set "IBKR_CLIENT_ID=19"
set "PORT=8751"

echo Starting Option Terminal...
echo Keep this window open. Close it to stop the terminal.
echo Do not click inside this window.
echo.

if not exist "%~dp0python\python.exe" (
  echo The bundled Python is missing. Unzip the whole Option Terminal folder and try again.
  pause
  exit /b 1
)

echo Closing any older Option Terminal that is still open...
for /f "tokens=5" %%P in ('netstat -ano -p tcp ^| findstr ":8751" ^| findstr "LISTENING"') do (
  taskkill /PID %%P /F >nul 2>&1
)
timeout /t 2 /nobreak >nul

netstat -ano -p tcp | findstr ":8751" | findstr "LISTENING" >nul
if not errorlevel 1 (
  echo The old Option Terminal could not be closed. Starting the new one on port 8765.
  set "PORT=8765"
)

echo Opening http://127.0.0.1:%PORT%
start "" cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:%PORT%"

"%~dp0python\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port %PORT%
echo.
echo Option Terminal stopped.
pause
