@echo off
echo Creating startup shortcut for TradingView Blocker...

set SCRIPT_PATH=%~dp0start_blocker.vbs
set STARTUP_FOLDER=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
set SHORTCUT_PATH=%STARTUP_FOLDER%\TradingViewBlocker.lnk

powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%SHORTCUT_PATH%'); $s.TargetPath = '%SCRIPT_PATH%'; $s.WorkingDirectory = '%~dp0'; $s.Description = 'TradingView Blocker'; $s.Save()"

echo.
echo Shortcut created! TradingView Blocker will now start automatically with Windows.
echo.
pause
