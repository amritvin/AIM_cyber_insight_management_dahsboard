@echo off
set "SCRIPT_PATH=%~dp0start_silently.vbs"
set "STARTUP_FOLDER=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "LINK_NAME=AmritvinDashboard.lnk"

echo Creating startup shortcut...
echo Path: %SCRIPT_PATH%

powershell -Command "$s=(New-Object -COM WScript.Shell).CreateShortcut('%STARTUP_FOLDER%\%LINK_NAME%');$s.TargetPath='%SCRIPT_PATH%';$s.Save()"

echo Done! The dashboard will now start automatically when you log in.
pause
