@echo off
setlocal
cd /d "%~dp0"
call run.cmd -m unittest discover -s tests
if errorlevel 90 goto preview
if errorlevel 1 goto fail
call run.cmd -m evoscope replay --out build
if errorlevel 1 goto fail
call run.cmd tools/verify.py build
if errorlevel 1 goto fail
if /i not "%~1"=="--no-open" start "" "build\index.html"
exit /b 0
:preview
echo Opening the supplied offline report.
if /i not "%~1"=="--no-open" start "" "results\index.html"
exit /b 90
:fail
if /i not "%~1"=="--no-open" pause
exit /b 1
