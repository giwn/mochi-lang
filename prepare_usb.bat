@echo off
REM One-time setup at home (needs internet): downloads the official
REM Windows embeddable Python (64-bit) from python.org into the python folder.
setlocal
set "HERE=%~dp0"
if exist "%HERE%python\python.exe" (
    echo Portable Python is already in the python folder.
    goto test
)
echo Downloading portable Python from python.org ...
powershell -NoProfile -Command "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol='Tls12'; $d=$env:HERE; $z=Join-Path $d 'python-embed.zip'; $ok=$false; foreach($v in '3.12.10','3.12.8'){ try { Invoke-WebRequest -UseBasicParsing ('https://www.python.org/ftp/python/'+$v+'/python-'+$v+'-embed-amd64.zip') -OutFile $z; $ok=$true; Write-Host ('  got Python '+$v); break } catch { Write-Host ('  Python '+$v+' not available, trying next') } }; if(-not $ok){ exit 1 }; Expand-Archive -Force $z (Join-Path $d 'python'); Remove-Item $z"
if errorlevel 1 (
    echo.
    echo Download failed. Follow the manual steps in README.md, section 7.
    pause
    exit /b 1
)
:test
echo.
call "%HERE%mochi.bat" "%HERE%examples\01_basics.mochi"
echo.
echo If the first line above is "Hello, Mochi", the USB is ready.
pause
