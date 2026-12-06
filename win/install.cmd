@echo off
setlocal
cd /d "%~dp0"
if not exist ".runtime\Scripts\python.exe" (
    where py >nul 2>nul
    if errorlevel 1 (
        python -m venv .runtime
    ) else (
        py -3 -m venv .runtime
    )
    if errorlevel 1 goto :error
)
".runtime\Scripts\python.exe" -c "import sys; sys.exit(sys.version_info < (3,11))"
if errorlevel 1 (
    echo Python 3.11 or later is required.
    goto :error
)
".runtime\Scripts\python.exe" -m pip --disable-pip-version-check install --only-binary=:all: --upgrade "yt-dlp[default]" imageio-ffmpeg
if errorlevel 1 goto :error
".runtime\Scripts\python.exe" -I -B "..\native\register.py"
if errorlevel 1 goto :error
pause
exit /b 0
:error
echo Setup failed. Check the message above, then run install.cmd again.
pause
exit /b 1
