@echo off
rem Stops the Cortex DHS app. Data is kept; run start.bat to bring it back.
cd /d "%~dp0"
echo Stopping Cortex DHS...
docker compose -f docker-compose.yml stop
echo.
echo Stopped. The app is offline until someone runs start.bat again.
pause
