@echo off
REM Show the 3 stages: tokens, AST, output
call "%~dp0mochi.bat" "%~dp0examples\01_basics.mochi" --all
echo.
pause
