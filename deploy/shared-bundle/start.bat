@echo off
setlocal EnableDelayedExpansion
rem Starts the Cortex DHS app from the pre-built images in this folder.
rem Safe to run again: data is kept, and images are only (re)loaded when the
rem bundle in images\ differs from what this user's Docker already has.
cd /d "%~dp0"

echo.
echo === Cortex DHS - start ===
echo.

docker info >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Docker is not running or you don't have access to it.
  echo   - Start Docker Desktop and wait until it says "Engine running".
  echo   - If it says another user is running Docker Desktop, that user must quit it first.
  echo   - "Access denied": ask an admin to add you to the docker-users group, or
  echo     run this script from a terminal opened with "Run as administrator".
  goto :fail
)

if not exist "images\cortex-dhs-images.tar" (
  echo [ERROR] images\cortex-dhs-images.tar is missing from this folder.
  goto :fail
)

rem Load images unless this Docker already has exactly the bundled ones.
set /p BUNDLE_IDS=<images\IMAGE_IDS.txt
set CURRENT_IDS=
for %%i in (cortex-dhs-prod-backend:latest cortex-dhs-prod-frontend:latest) do (
  set ID=missing
  for /f "delims=" %%v in ('docker image inspect %%i --format "{{.Id}}" 2^>nul') do set ID=%%v
  set CURRENT_IDS=!CURRENT_IDS! !ID!
)
set CURRENT_IDS=%CURRENT_IDS:~1%
if "%CURRENT_IDS%"=="%BUNDLE_IDS%" (
  echo Images already loaded.
) else (
  echo Loading images - this takes a minute...
  docker load -i "images\cortex-dhs-images.tar"
  if errorlevel 1 ( echo [ERROR] Loading images failed. & goto :fail )
  set RECREATE=--force-recreate
)
type images\VERSION.txt
echo.

echo Starting containers...
docker compose -f docker-compose.yml up -d %RECREATE%
if errorlevel 1 ( echo [ERROR] Starting containers failed. Is port 8080 or 8000 already in use? & goto :fail )

echo.
echo Waiting for the app to come up (first start also creates the database)...
set /a TRIES=0
:wait
set /a TRIES+=1
powershell -NoProfile -Command "try { $r = Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 http://localhost:8080/; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>&1
if not errorlevel 1 goto :ready
if %TRIES% GEQ 36 (
  echo [WARN] The app hasn't answered after 3 minutes. Check with status.bat.
  goto :end
)
timeout /t 5 /nobreak >nul
goto :wait

:ready
set HOST_IP=
for /f "delims=" %%a in ('powershell -NoProfile -Command "(Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway } | Select-Object -First 1).IPv4Address.IPAddress"') do set HOST_IP=%%a
echo.
echo ==========================================================
echo   Cortex DHS is running.
echo     On this VM:         http://localhost:8080
if defined HOST_IP echo     From other PCs:     http://%HOST_IP%:8080
echo     API docs (VM only): http://localhost:8000/docs
echo   Logins: admin@cortex.com / admin, doctor@cortex.com / doctor,
echo           nurse@cortex.com / nurse
echo ==========================================================
goto :end

:fail
echo.
pause
exit /b 1

:end
echo.
pause
