@echo off
REM Mochi runner. Usage:  mochi examples\demo.mochi [--tokens | --ast | --all]
REM Uses the portable Python in the python folder; falls back to an installed Python.
setlocal
set "HERE=%~dp0"
set "PY=%HERE%python\python.exe"
if exist "%PY%" goto run
set "PY=python"
where py >nul 2>nul
if not errorlevel 1 set "PY=py"
:run
"%PY%" -B "%HERE%mochi.py" %*
endlocal
