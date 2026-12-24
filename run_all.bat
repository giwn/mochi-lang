@echo off
REM Run every example, then the error examples
for %%f in ("%~dp0examples\*.mochi") do (
    echo.
    echo ===== %%~nxf =====
    call "%~dp0mochi.bat" "%%~f"
)
echo.
echo ===== Error message examples =====
for %%f in ("%~dp0examples\errors\*.mochi") do (
    echo --- %%~nxf
    call "%~dp0mochi.bat" "%%~f"
)
echo.
pause
