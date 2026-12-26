@echo off
setlocal
cd /d "%~dp0"
set "PY_CMD="
py -3 -E -s -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1 && set "PY_CMD=py -3"
if not defined PY_CMD python -E -s -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1 && set "PY_CMD=python"
if not defined PY_CMD (
    echo This command requires Python 3.10 or newer.
    exit /b 90
)
%PY_CMD% -E -s -X utf8 -B %*
exit /b %ERRORLEVEL%
