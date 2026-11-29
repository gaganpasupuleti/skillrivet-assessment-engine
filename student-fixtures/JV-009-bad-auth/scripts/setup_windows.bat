@echo off
setlocal
cd /d "%~dp0..\app"
if not exist mvnw.cmd (
  echo Maven wrapper missing
  exit /b 1
)
call mvnw.cmd -q -DskipTests package
if errorlevel 1 exit /b 1
echo JV-009 build OK. Start with scripts\start_windows.bat
exit /b 0