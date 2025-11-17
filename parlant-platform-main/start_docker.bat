@echo off
echo ============================================
echo Starting Docker Desktop...
echo ============================================
echo.

REM Try to start Docker Desktop
echo Attempting to start Docker Desktop...
start "" "C:\Program Files\Docker\Docker\Docker Desktop.exe"

echo.
echo Waiting for Docker to start (this may take 2-3 minutes)...
echo.

:wait_loop
timeout /t 5 /nobreak >nul
docker ps >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo.
    echo ============================================
    echo [SUCCESS] Docker is running!
    echo ============================================
    goto :ready
)

echo Still waiting for Docker...
goto :wait_loop

:ready
echo.
echo You can now proceed with the setup.
pause
