@echo off
setlocal
set "ROOT=%~dp0"

if not exist "%ROOT%backend\.venv\Scripts\python.exe" (
    echo Python virtual environment not found. Put this file in the cloudvault folder.
    pause
    exit /b 1
)
if not exist "%ROOT%backend\.venv\Scripts\moto_server.exe" (
    echo Moto executable not found in backend\.venv\Scripts.
    pause
    exit /b 1
)
if not exist "%ROOT%package.json" (
    echo package.json not found. Put this file in the cloudvault folder.
    pause
    exit /b 1
)

call :launch 5000 "CloudVault - Moto" "%ROOT%backend" ".\.venv\Scripts\moto_server.exe -H 127.0.0.1 -p 5000" || goto failed
call :launch 8000 "CloudVault - FastAPI" "%ROOT%backend" ".\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000" || goto failed
call :launch 3000 "CloudVault - Next.js" "%ROOT%." "npm.cmd run dev" || goto failed

echo.
echo All three ports are listening. Check the server windows for any errors.
start "" "http://localhost:3000"
echo Keep the server windows open while using CloudVault.
pause
exit /b 0

:launch
powershell.exe -NoProfile -Command "if (Get-NetTCPConnection -LocalPort %~1 -State Listen -ErrorAction SilentlyContinue) { exit 0 } else { exit 1 }"
if not errorlevel 1 (
    echo Port %~1 already in use - skipping %~2. Verify it is the expected server.
    exit /b 0
)
echo Starting %~2 on port %~1...
start "%~2" /D "%~3" cmd.exe /k "%~4"
powershell.exe -NoProfile -Command "for ($i=0; $i -lt 60; $i++) { if (Get-NetTCPConnection -LocalPort %~1 -State Listen -ErrorAction SilentlyContinue) { exit 0 }; Start-Sleep -Seconds 1 }; exit 1"
if errorlevel 1 (
    echo Port %~1 did not start listening. Check the %~2 window.
    exit /b 1
)
exit /b 0

:failed
echo Startup stopped. Check the server window for the error.
pause
exit /b 1
