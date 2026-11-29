@echo off
setlocal
cd /d "%~dp0..\app"
if not exist data mkdir data
if not exist mvnw.cmd (
  echo Run from JV-009 project; mvnw.cmd not found
  exit /b 1
)
start "JV-009 Spring Boot" /b mvnw.cmd -q spring-boot:run
echo RetailFlow starting (http://127.0.0.1:8080/). Web UI: /login ^| Swagger: /swagger-ui/index.html
exit /b 0