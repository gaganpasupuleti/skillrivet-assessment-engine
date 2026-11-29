@echo off
setlocal
cd /d "%~dp0..\app"
call mvnw.cmd -q test
exit /b %ERRORLEVEL%