@echo off
setlocal
if not defined SERVER_PORT set SERVER_PORT=8080
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":%SERVER_PORT% " ^| findstr LISTENING') do (
  taskkill /PID %%a /F >nul 2>&1
)
echo Stopped listeners on port %SERVER_PORT% (if any).
exit /b 0